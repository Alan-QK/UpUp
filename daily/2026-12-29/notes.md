# Day 83 笔记｜SSE 流式接口

## 1. 今天学什么？

把昨天的「一整包 JSON 回复」改成 **边生成边推送**——这就是 ChatGPT 那种打字机效果的后端基础。

| 昨天（D82） | 今天（D83） | 明天（D84） |
|-------------|-------------|-------------|
| 非流式 `POST /chat` | SSE `POST /chat/stream` | `session_id` 续聊存储 |

原则：**业务契约尽量不变，只换传输形态**。请求体仍是 `ChatRequest`；完整语义仍是 `reply + usage`。

## 2. SSE 是什么？（前端对照）

**SSE = Server-Sent Events**：服务器用长连接持续写文本行，浏览器/前端按行解析。

一行事件的最小形状：

```text
data: {"type":"delta","text":"hello"}

```

注意：`data:` 后面是 JSON；事件之间用 **空行** 分隔（`\n\n`）。

| 能力 | 非流式 JSON | SSE |
|------|-------------|-----|
| 何时看到首字 | 等整包结束 | 第一块 delta 即可渲染 |
| Content-Type | `application/json` | `text/event-stream` |
| 前端读法 | `await res.json()` | 读流 / 按行 parse |
| 适合 | 短答案、工具结果汇总 | 长文本生成、进度提示 |

前端类比：

- 非流式 ≈ `await fetch(...).then(r => r.json())`
- 流式 ≈ `ReadableStream` 逐 chunk，或（仅 GET 时）`EventSource`

> 经典 `EventSource` **只支持 GET**。我们做 Chat 需要 body，所以用 **`POST` + 自己读流**——这是业界常见做法。

## 3. 今日事件协议（请锁死）

只约定两种 `type`：

### `delta` —— 文本增量（可多条）

```json
{"type": "delta", "text": "echo:"}
```

### `done` —— 结束（恰好一条，放最后）

```json
{
  "type": "done",
  "reply": "echo: hello",
  "model": "mock-gpt",
  "session_id": null,
  "usage": {
    "prompt_tokens": 1,
    "completion_tokens": 2,
    "total_tokens": 3
  }
}
```

前端可以边收 `delta` 拼 UI；收到 `done` 再落盘 usage / 关 loading。

## 4. Mock 怎么「流」？

真实 LLM 会不断吐 token；今天用确定性切分模拟：

1. 先算出完整 `reply`（规则与 D82 相同：`echo: {message}`）
2. `iter_reply_deltas(reply)` 切成若干块
3. 每块发一条 `delta`；最后发 `done`（含完整 reply + usage）

切分规则（便于单测）：

- 若 `reply` **含空格**：按空白拆词；第一块原样，后续块前面补一个空格  
  - `"echo: hello world"` → `["echo:", " hello", " world"]`
- 否则（中文无空格等）：**按单字符**切  
  - `"你好"` → `["你", "好"]`（若 reply 是 `echo:你好` 则逐字）

> ponytail: 真模型别自己瞎切最终字符串；应消费上游的 stream chunks。今天是教学假流。

## 5. FastAPI 怎么写？

核心是 `StreamingResponse`：

```python
from fastapi.responses import StreamingResponse

@app.post("/chat/stream")
def chat_stream(body: ChatRequest) -> StreamingResponse:
    def gen():
        for event in build_stream_events(body):
            yield format_sse(event)  # "data: {...}\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")
```

要点：

1. **入参仍是 `ChatRequest`** → 空串在进生成器前就 422
2. **生成器 `yield` 字符串** → 框架边写边 flush（TestClient 会缓冲整段，单测仍可 parse）
3. **`media_type="text/event-stream"`** → 告诉客户端这是 SSE

`format_sse` 建议统一：

```python
def format_sse(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
```

## 6. curl 怎么看流？

```bash
curl -N -X POST http://127.0.0.1:8000/chat/stream \
  -H 'Content-Type: application/json' \
  -d '{"message":"hello stream","session_id":"s1"}'
```

`-N` 关闭缓冲，才能看见一块块出来。

## 7. 和 `/chat` 的关系

```text
同一 ChatRequest
    ├─ POST /chat        → 一次 ChatResponse JSON
    └─ POST /chat/stream → 多次 delta + 一次 done（语义等价）
```

以后接真 LLM：非流式调 `generate`，流式调 `stream`；**路由层协议尽量稳定**。

## 8. 今日一句话

> 流式不是新业务，是同一句回复换了一种「边说边传」的运输方式。

## 9. 明日预告

Day 84：会话存储——让 `session_id` 真正能跨请求续聊。

---

## 延伸（可选）

- MDN：Server-Sent Events
- FastAPI：`StreamingResponse`
- 前端：`fetch` + `getReader()` 解析 SSE 行
