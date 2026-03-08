# Queue 방식 설정 가이드

## 완료된 작업 (MCP로 생성됨)

1. **워크플로 mac-job-poll** (ID: `4aolRIrLnx4Deeuj`)
   - Webhook `POST /mac-job-poll` → check-secret → Data Table Get (status=queued, limit 1) → pick-job → Data Table Update (status=running) → Respond to Webhook
   - **활성화 필요**: n8n에서 열어서 Save → Activate

2. **워크플로 mac-result** (ID: `bLPjGKZTpdRhkrXe`)
   - Webhook `POST /mac-result` → parse-result → Data Table Update (jobId 기준, status=done, result/error) → Respond `{ ok: true }`
   - **활성화 필요**: Save → Activate

---

## 수동으로 할 작업

### 0. Data 테이블 생성 (필수)

n8n 좌측 **Data** → **Tables** → **Create**

- **이름**: `cursor_jobs`
- **필드**:

| name      | type   |
| --------- | ------ |
| jobId     | text   |
| status    | text   |
| prompt    | text   |
| result    | text   |
| error     | text   |
| createdAt | number |
| updatedAt | number |

status 값: `queued` | `running` | `done` | `error`

---

### 4. 기존 discord-cursor 워크플로 수동 수정 (가장 중요)

**목표**: 즉시 실행 구조 제거 → **queue insert** 구조로 변경.

**최종 구조**:
```
Webhook → Code (check-secret / parse) → Data Table Insert → Respond to Webhook
```

**참고**: Code가 `jobId` 없이 반환하는 경우(Unauthorized, ignored, empty prompt)에는 Insert를 타지 않도록 하려면, Code 다음에 **IF** 노드를 두고 `{{ $json.jobId }}` 가 있을 때만 Insert → Respond, 없으면 Code 출력을 그대로 Respond로 보내면 됨.

---

#### Code 노드 (기존 Code in JavaScript 전체 교체)

```js
const secret = $env.WEBHOOK_SHARED_SECRET || '';

const headers = $json.headers || {};
const got =
  headers['x-webhook-secret'] ||
  headers['X-Webhook-Secret'] ||
  '';

if (!secret || got !== secret) {
  return [{
    json: {
      ok: false,
      stdout: '',
      stderr: 'Unauthorized',
      exitCode: 401
    }
  }];
}

const body = $json.body || {};
const text = (body.content || '').trim();

if (!text.startsWith('!cursor')) {
  return [{
    json: {
      ok: true,
      stdout: 'ignored',
      stderr: '',
      exitCode: 0
    }
  }];
}

const prompt = text.slice('!cursor'.length).trim();

if (!prompt) {
  return [{
    json: {
      ok: false,
      stdout: '',
      stderr: 'Empty prompt',
      exitCode: 400
    }
  }];
}

return [{
  json: {
    jobId: 'job-' + Date.now(),
    status: 'queued',
    prompt,
    result: '',
    error: '',
    createdAt: Date.now(),
    updatedAt: Date.now(),
    stdout: 'queued',
    stderr: '',
    exitCode: 0
  }
}];
```

---

#### Data Table Insert 노드

- **Table**: `cursor_jobs`
- **넣을 값** (Columns 매핑):

| 필드      | 표현식/값        |
| --------- | ---------------- |
| jobId     | `{{ $json.jobId }}` |
| status    | `{{ $json.status }}` |
| prompt    | `{{ $json.prompt }}` |
| result    | `{{ $json.result }}` |
| error     | `{{ $json.error }}` |
| createdAt | `{{ $json.createdAt }}` |
| updatedAt | `{{ $json.updatedAt }}` |

---

#### Respond to Webhook 노드

- **Respond with**: JSON
- **Response Body** (최소한 아래처럼):

```json
{
  "ok": true,
  "stdout": "queued",
  "stderr": "",
  "exitCode": 0
}
```

표현식으로 넣을 경우: `={{ { "ok": true, "stdout": "queued", "stderr": "", "exitCode": 0 } }}`

---

#### 연결 순서

1. **Webhook** → **Code**
2. **Code** → **Data Table Insert** (또는 IF 사용 시: Code → IF → true일 때 Insert)
3. **Data Table Insert** → **Respond to Webhook**

저장 후 **Activate**.

---

## 활성화 체크

- **mac-job-poll**: Activate 후 Mac bridge에서 `POST /webhook/mac-job-poll` 호출 가능.
- **mac-result**: Activate 후 Mac bridge에서 `POST /webhook/mac-result`로 결과 전달 가능.
- **discord-cursor**: 위 수동 수정 후 Activate하면 `!cursor hello` 시 `cursor_jobs`에 행이 삽입됨.

이후 흐름: Discord → discord-bot → n8n (queue insert) → mac-job-poll → Mac에서 Cursor 실행 → mac-result → row done.
