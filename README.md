# n8n + Discord Bot (Webhook 방식)

## 준비
1) `.env.example`을 복사해 `.env` 만들기
2) Discord 봇 생성 후 토큰/채널ID를 `.env`에 입력
3) n8n에서 Webhook 워크플로 만들기 (아래 참고)

## 실행
```powershell
docker compose up -d --build
docker compose logs -f discord-bot
```

n8n 접속:

* [http://127.0.0.1:18080](http://127.0.0.1:18080)  (또는 .env의 N8N_HOST_PORT)

---

## n8n 워크플로 구성(수동)

### 1) Webhook 노드

* Node: Webhook
* Method: POST
* Path: `discord-cursor`
* Respond: "Using Respond to Webhook" (권장)

### 2) Code 노드 (시크릿 검증)

Webhook 다음에 Code 노드 추가, 아래 코드 사용:

```js
const secret = $env.WEBHOOK_SHARED_SECRET || '';
const headers = $json.headers || {};
const got = headers['x-webhook-secret'] || headers['X-Webhook-Secret'] || '';
if (!secret || got !== secret) {
  throw new Error('Unauthorized (bad webhook secret)');
}
return $input.all();
```

### 3) Execute Command / SSH 노드

* 테스트 명령 예:

  * `whoami && hostname`
* (MacBook에서 Cursor CLI 실행으로 확장 가능)

### 4) Respond to Webhook 노드

응답을 JSON으로 반환:

```json
{
  "ok": true,
  "stdout": "={{$node['SSH'].json['stdout']}}",
  "stderr": "={{$node['SSH'].json['stderr']}}",
  "exitCode": "={{$node['SSH'].json['exitCode']}}"
}
```

> SSH 노드가 아니라 Execute Command 노드를 쓰면 해당 노드명에 맞게 필드를 바꾸세요.

---

## Discord에서 사용

해당 채널에 아래처럼 입력:

* `!cursor 테스트`
* `!cursor 이 파일 리팩토링해줘 ...`
