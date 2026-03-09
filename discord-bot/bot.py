import traceback
import discord

from config import DISCORD_BOT_TOKEN
from handlers.message_handler import handle_message


intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.voice_states = True

client = discord.Client(intents=intents)


@client.event
async def on_ready():
    print(f"[discord-bot] ready: {client.user}", flush=True)


@client.event
async def on_message(message: discord.Message):
    try:
        await handle_message(client, message)
    except Exception as e:
        print("[discord-bot] on_message exception:", repr(e), flush=True)
        traceback.print_exc()


client.run(DISCORD_BOT_TOKEN)