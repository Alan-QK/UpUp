# Day 85 笔记｜周挑战：完善 OpenAPI / 可调试体验

## 1. 今天学什么？

本周把 Agent API 从 Hello 推到了会话续聊。周五（今天按日历是周四推送）的周挑战不是加新路由，而是把**文档体验**拉到「可联调」：

| 本周能力 | 没文档时的痛点 |
|----------|----------------|
| `POST /chat` | 不知道要不要传 `session_id` |
| `POST /chat/stream` | 不知道 SSE 事件长什么样 |
| `GET /sessions/{id}` | 不知道未知 id 是 404 还是空数组 |
| `/docs` 默认页 | 能点 Try it out，但预填值空/怪，调不通续聊 |

目标：陌生人只打开 `http://127.0.0.1:8000/docs`，也能跑通一条完整故事线。

## 2. 前端心智对照

你以前对接后端，通常靠：

1. 后端口头说 / 群里贴一段 curl  
2. 手写 TypeScript `interface`  
3. 或 Swagger / Apifox 导出

FastAPI 的优势：类型注解 → **自动 OpenAPI** → `/docs`（Swagger UI）与 `/redoc`。

但「自动生成」只保证**结构正确**，不保证**人能看懂**：

| 自动有的 | 需要你补的 |
|----------|------------|
| path / method / 字段名 | description（人话） |
| 基础 JSON Schema | examples（可点可跑） |
| 422 校验错误（大致） | 业务 404 / 409 说明 |
| 默认 info.title | tags 分组、servers、调试步骤 |

这和前端写 Storybook：组件能渲染 ≠ 交互说明写清楚。

## 3. OpenAPI 里你今天要碰的几块

```text
openapi
  info
    title / version / description   ← 应用级说明书
  servers[]                         ← Try it out 打哪台机器
  tags[]                            ← 侧边栏分组
  paths
    /chat
      post
        tags / summary / description
        requestBody.schema (+ examples)
        responses
          200 / 422 / ...
```

FastAPI 映射关系（记这张表就够）：

| 你写的 | 进 OpenAPI 的位置 |
|--------|-------------------|
| `FastAPI(title=, version=, description=, openapi_tags=, servers=)` | `info` + `tags` + `servers` |
| `Field(description=, examples=)` | 属性 schema |
| `@app.post(..., tags=, summary=, description=, responses=)` | path operation |

## 4. 推荐的「文档页调试剧本」

写进 `info.description`（Markdown 即可），让打开 `/docs` 的人按步骤点：

1. **健康检查**：`GET /health`  
2. **首聊**：`POST /chat`，body 只带 `message`（不传 `session_id`）  
3. **复制**响应里的 `session_id`  
4. **续聊**：再 `POST /chat`，带上该 id  
5. **回看**：`GET /sessions/{session_id}`  
6. **流式**：`POST /chat/stream`（注意响应是 SSE 文本，不是单一 JSON）

> 前端类比：这就是 README 里的「Quick start」，但是嵌在合同文档里，跟接口同版本发布。

## 5. examples 怎么写才有用？

坏 example：

```json
{ "message": "string" }
```

好 example（贴合本课 Mock）：

```json
{ "message": "hello", "model": "mock-gpt" }
```

续聊 example 可以在 description 里说明「把上一步的 session_id 粘进来」；字段级 `examples` 先保证**首聊能一键发送**。

Pydantic v2 常见写法：

```python
message: str = Field(
    ...,
    min_length=1,
    description="用户本轮输入；空串会被校验拒绝（422）",
    examples=["hello"],
)
```

## 6. tags：别让所有接口堆成一坨

建议三组：

| tag | 放什么 |
|-----|--------|
| `meta` | `/`、`/health` |
| `chat` | `/chat`、`/chat/stream` |
| `sessions` | `/sessions/{session_id}` |

`openapi_tags` 里再给每个 tag 一句 description，侧边栏就有「目录感」。

## 7. responses：把 404 说清楚

`GET /sessions/{session_id}` 对未知 id 返回 **404**（Day 84 约定）。若 OpenAPI 只写了 200，前端同学会猜「是不是空 messages」。

```python
@app.get(
    "/sessions/{session_id}",
    response_model=SessionHistory,
    tags=["sessions"],
    summary="回看会话历史",
    responses={404: {"description": "session not found"}},
)
```

## 8. 为什么要用测试锁住文档质量？

文档是会腐的：改了字段忘了改说明、重构时把 `description=` 删了。

对 `app.openapi()` 断言几件硬事实即可：

- description 含「续聊」等关键词  
- tags 名称齐全  
- `/sessions/{session_id}` 有 `404`  
- `ChatRequest` 字段带 example  
- `servers` 含本地地址  

这比「记得看一眼 /docs」可靠。

## 9. 流式接口在 Swagger 里的天花板

诚实说：Swagger UI 对 `text/event-stream` 体验一般（它更擅长 JSON）。

仍然值得：

- 给 `/chat/stream` 写清 summary / description（事件协议：`delta` → `done`）  
- 在应用 description 里提醒：完整 SSE 联调可用 curl 或前端 `EventSource`/fetch stream  

周挑战的「可调试」主战场是 **JSON 路径**（`/chat` + `/sessions`）；流式以文档说明为主。

## 10. 今日一句话

> 接口能跑只是及格；合同写到「打开 /docs 就能续聊」，才算交付。

## 11. 明日预告

Day 86：超时与取消——服务开始考虑「请求挂住怎么办」。

---

## 延伸（可选）

- Redoc vs Swagger UI：给谁看文档  
- 从 OpenAPI 生成 TypeScript 类型（`openapi-typescript`）  
- `operationId` 对代码生成的影响
