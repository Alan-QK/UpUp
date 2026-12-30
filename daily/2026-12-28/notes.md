# Day 82 笔记｜Chat 接口设计

## 1. 今天学什么？

把「能聊天的 Agent」暴露成 **HTTP 契约**：前端（或别的服务）`POST /chat`，拿到结构化 JSON。

| 昨天（D81） | 今天（D82） | 明天（D83） |
|-------------|-------------|-------------|
| Hello + Health | 非流式 `POST /chat` | SSE `POST /chat/stream` |

原则：**先定接口形状，再换真实模型**。今天全程 Mock，单测稳定、零费用。

## 2. 推荐契约（最小够用）

### 请求 `ChatRequest`

| 字段 | 类型 | 说明 |
|------|------|------|
| `message` | `str` | 用户本轮输入；禁止空串 |
| `session_id` | `str \| null` | 可选；明天/后天才真正接会话存储 |
| `model` | `str` | 默认 `mock-gpt`；以后换成真实模型名 |

前端类比：这就是你 `fetch` 的 `body` JSON Schema。

### 响应 `ChatResponse`

| 字段 | 类型 | 说明 |
|------|------|------|
| `reply` | `str` | 助手回复文本 |
| `model` | `str` | 实际使用的模型标识 |
| `session_id` | `str \| null` | 原样回传（便于前端本地缓存） |
| `usage` | object | token 用量估算（可观测雏形） |

`usage` 建议固定三字段：`prompt_tokens` / `completion_tokens` / `total_tokens`。

## 3. 为什么用 Pydantic？

```text
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
```

效果一石三鸟：

1. **运行时校验** → 空串直接 422，不用手写一堆 `if`
2. **OpenAPI 文档** → `/docs` 自动出 schema，联调省事
3. **编辑器提示** → 和 TypeScript interface 同一类收益

前端迁移心智：`zod` / `yup` 校验请求体 ≈ FastAPI + Pydantic。

## 4. 状态码怎么分？

| 码 | 何时 | 谁处理 |
|----|------|--------|
| 200 | 业务成功 | 前端展示 `reply` |
| 422 | 字段校验失败（缺字段、空串、类型错） | 前端改请求；少写业务分支 |
| 4xx 业务错 | 如会话不存在（后天） | 明确错误体 |
| 500 | 未捕获异常 | 修后端；前端统一兜底 |

今天重点体会：**校验失败别塞进 200 + `{ok:false}`**，除非你们团队有意统一 envelope。

## 5. Mock 引擎长什么样？

确定性即可，例如：

```text
reply = f"echo: {message}"
prompt_tokens ≈ 按空白分词数
completion_tokens ≈ reply 分词数
total = prompt + completion
```

真接 LLM 时，只替换 `generate_reply` 内部；**路由与模型形状尽量不动**。

## 6. 和前端怎么对？

```ts
// 伪代码
const res = await fetch('/chat', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ message, session_id, model: 'mock-gpt' }),
});
if (res.status === 422) { /* 表单提示 */ }
const data = await res.json(); // { reply, model, session_id, usage }
```

流式明天再做：同一套字段，换传输（SSE），别急着推翻契约。

## 7. 今日一句话

> Chat API 的第一天：把「说什么 / 回什么 / 花了多少 token」写成稳定 JSON 契约。

## 8. 明日预告

Day 83：SSE 流式 `/chat/stream`——一块一块把 `reply` 推给前端。

---

## 延伸（可选）

- FastAPI：Request Body / Response Model  
- Pydantic v2：`Field`、`model_config`  
- 回忆 Phase 1：真实 Key 仍只进环境变量；服务进程同样如此
