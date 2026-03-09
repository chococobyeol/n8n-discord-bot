const fs = require("fs");
const path = require("path");
const express = require("express");
const dotenv = require("dotenv");
const {
  Client,
  GatewayIntentBits,
  ChannelType,
} = require("discord.js");
const {
  joinVoiceChannel,
  createAudioPlayer,
  createAudioResource,
  AudioPlayerStatus,
  VoiceConnectionStatus,
  entersState,
  StreamType,
  generateDependencyReport,
} = require("@discordjs/voice");

dotenv.config();

const TOKEN = (process.env.DISCORD_BOT_TOKEN || "").trim();
const PORT = Number(process.env.VOICE_SERVICE_PORT || "3000");

if (!TOKEN) {
  throw new Error("Missing DISCORD_BOT_TOKEN");
}

const app = express();
app.use(express.json({ limit: "10mb" }));

const client = new Client({
  intents: [GatewayIntentBits.Guilds, GatewayIntentBits.GuildVoiceStates],
});

const player = createAudioPlayer();

let active = {
  guildId: null,
  channelId: null,
  connection: null,
};

function clearActive() {
  active.guildId = null;
  active.channelId = null;
  active.connection = null;
}

async function disconnectCurrent() {
  if (active.connection) {
    try {
      active.connection.destroy();
    } catch (e) {
      console.error("[voice] destroy error:", e);
    }
  }
  clearActive();
}

function formatWhere() {
  if (!active.connection || !active.guildId || !active.channelId) {
    return {
      connected: false,
      guildId: null,
      guildName: null,
      channelId: null,
      channelName: null,
    };
  }

  const guild = client.guilds.cache.get(active.guildId);
  const channel = guild ? guild.channels.cache.get(active.channelId) : null;

  return {
    connected: true,
    guildId: active.guildId,
    guildName: guild ? guild.name : null,
    channelId: active.channelId,
    channelName: channel ? channel.name : null,
  };
}

async function connectVoice(guildId, channelId) {
  const guild = client.guilds.cache.get(guildId);
  if (!guild) throw new Error(`Guild not found: ${guildId}`);

  const channel = guild.channels.cache.get(channelId);
  if (!channel) throw new Error(`Channel not found: ${channelId}`);

  if (channel.type !== ChannelType.GuildVoice && channel.type !== ChannelType.GuildStageVoice) {
    throw new Error(`Channel is not a voice/stage channel: ${channelId}`);
  }

  await disconnectCurrent();

  const connection = joinVoiceChannel({
    guildId: guild.id,
    channelId: channel.id,
    adapterCreator: guild.voiceAdapterCreator,
    selfDeaf: false,
    selfMute: false,
    debug: true,
  });

  connection.on("debug", (msg) => {
    console.log(`[voice][debug] ${msg}`);
  });

  connection.on("stateChange", (oldState, newState) => {
    console.log(`[voice] stateChange: ${oldState.status} -> ${newState.status}`);
  });

  connection.on("error", (err) => {
    console.error("[voice] connection error:", err);
  });

  try {
    await entersState(connection, VoiceConnectionStatus.Ready, 30000);
  } catch (err) {
    try {
      connection.destroy();
    } catch (_) {}
    throw new Error(`Voice connection failed: ${err.message || err}`);
  }

  connection.subscribe(player);

  active.guildId = guild.id;
  active.channelId = channel.id;
  active.connection = connection;

  return {
    guildId: guild.id,
    guildName: guild.name,
    channelId: channel.id,
    channelName: channel.name,
  };
}

player.on("error", (error) => {
  console.error("[voice] player error:", error);
});

player.on(AudioPlayerStatus.Playing, () => {
  console.log("[voice] player: playing");
});

player.on(AudioPlayerStatus.Idle, () => {
  console.log("[voice] player: idle");
});

app.get("/health", (req, res) => {
  res.json({
    ok: true,
    loggedIn: client.isReady(),
    user: client.user ? client.user.tag : null,
    ...formatWhere(),
  });
});

app.get("/where", (req, res) => {
  res.json({
    ok: true,
    ...formatWhere(),
  });
});

app.post("/join", async (req, res) => {
  try {
    const guildId = String(req.body.guildId || "").trim();
    const channelId = String(req.body.channelId || "").trim();

    if (!guildId || !channelId) {
      return res.status(400).json({
        ok: false,
        message: "guildId and channelId are required",
      });
    }

    const info = await connectVoice(guildId, channelId);

    return res.json({
      ok: true,
      message: "joined",
      ...info,
    });
  } catch (err) {
    console.error("[voice] /join error:", err);
    return res.status(500).json({
      ok: false,
      message: err.message || String(err),
    });
  }
});

app.post("/leave", async (req, res) => {
  try {
    await disconnectCurrent();
    return res.json({
      ok: true,
      message: "left",
    });
  } catch (err) {
    console.error("[voice] /leave error:", err);
    return res.status(500).json({
      ok: false,
      message: err.message || String(err),
    });
  }
});

app.post("/play", async (req, res) => {
  try {
    if (!active.connection || !active.guildId || !active.channelId) {
      return res.status(400).json({
        ok: false,
        message: "not connected to voice",
      });
    }

    const wavPath = String(req.body.wavPath || "").trim();
    if (!wavPath) {
      return res.status(400).json({
        ok: false,
        message: "wavPath is required",
      });
    }

    const resolved = path.resolve(wavPath);
    if (!fs.existsSync(resolved)) {
      return res.status(404).json({
        ok: false,
        message: `file not found: ${resolved}`,
      });
    }

    const resource = createAudioResource(resolved, {
      inputType: StreamType.Arbitrary,
      inlineVolume: false,
    });

    player.play(resource);

    return res.json({
      ok: true,
      message: "playing",
      wavPath: resolved,
      ...formatWhere(),
    });
  } catch (err) {
    console.error("[voice] /play error:", err);
    return res.status(500).json({
      ok: false,
      message: err.message || String(err),
    });
  }
});

client.once("clientReady", () => {
  console.log(`[voice] ready: ${client.user.tag}`);
  console.log("[voice] dependency report:\n" + generateDependencyReport());

  app.listen(PORT, () => {
    console.log(`[voice] http server listening on 0.0.0.0:${PORT}`);
  });
});

client.login(TOKEN);