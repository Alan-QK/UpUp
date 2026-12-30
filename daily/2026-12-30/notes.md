# Day 84 笔记｜会话存储与 session_id 续聊

## 1. 今天学什么？

前两天把「单次问答」做成了 JSON 与 SSE。今天补上产品真正需要的能力：**同一会话里连续聊**。

| 昨天（D83） | 今天（D84） | 明天（D85） |
|-------------|-------------|-------------|
| SSE `delta`/`done` | `session_id` + 内存历史 | 完善 OpenAPI / 可调试 |

没有会话存储时，`session_id` 只是请求里传来传去的装饰字段；有了存储，它才变成「钥匙」。

## 2. 前端心智对照

前端聊天页通常这样想：

```text
本地 state.sessionId
  ├─ 第一次发消息：不带 id（或 null）
  ├─ 收到响应：把 resp.session_id 存起来
  └─ 之后每条消息都带上这个 id
```

后端必须保证：

1. **缺 id → 签发新 id**（不要静默丢进「匿名黑洞」）
2. **同 id → 能读到历史**
3. **流式 / 非流式 → 同一套历史语义**

这和前端 `conversationId` / `threadId` 是同一件事。

## 3. 最小存储抽象

今天只做进程内字典（教学友好、单测零依赖）：

```text
session_id → [ {role, content}, {role, content}, ... ]
```

建议方法：

| 方法 | 作用 |
|------|------|
| `resolve_session_id(id\|None)` | `None`/空串 → 新 uuid；否则沿用并确保桶存在 |
| `get_messages(id)` | 返回副本（别把内部 list 直接交给调用方乱改） |
| `append(id, role, content)` | 追加一条消息 |
| `user_turn_count(id)` | 统计 `role=="user"` 条数（用来做 Mock turn） |
| `has_session(id)` | 是否出现过（给 GET 404 用） |

> ponytail: 生产会换成 Redis / DB / 文件；接口形状先稳住，替换存储比改路由便宜。

## 4. 一次请求的标准流水线

```text
ChatRequest
  → sid = store.resolve_session_id(session_id)
  → turn = store.user_turn_count(sid) + 1
  → store.append(sid, "user", message)
  → reply = f"turn={turn} | echo: {message}"   # 今天的 Mock
  → store.append(sid, "assistant", reply)
  → ChatResponse(session_id=sid, reply=..., usage=...)
```

要点：

- **先算 turn 再 append user**（否则计数会把自己算进去）
- **assistant 也要写入**（否则「回看历史」缺半边）
- **响应里的 session_id 永远是 resolve 后的值**（即使请求没传）

## 5. 流式怎么写历史？

错误做法：每个 `delta` 都 `append` 一次 → 历史被切碎。

正确做法（与 D83 一致）：

1. 先走与非流式相同的 `generate_reply(request, store)`（**只落库一次**）
2. 再对 `resp.reply` 做 `iter_reply_deltas`
3. `done.session_id` 用 `resp.session_id`

```text
同一 store
  ├─ POST /chat        → generate_reply → JSON
  └─ POST /chat/stream → generate_reply → deltas + done
```

## 6. 回看接口

```http
GET /sessions/{session_id}
```

成功：

```json
{
  "session_id": "abc",
  "messages": [
    {"role": "user", "content": "hi"},
    {"role": "assistant", "content": "turn=1 | echo: hi"}
  ]
}
```

未知 id → **404**（不要假装空会话；空会话应通过「首次聊天」创建）。

## 7. FastAPI 里 store 挂哪？

```python
def create_app(store: InMemorySessionStore | None = None) -> FastAPI:
    session_store = store or InMemorySessionStore()
    app = FastAPI(...)
    app.state.session_store = session_store

    @app.post("/chat")
    def chat(body: ChatRequest, request: Request) -> ChatResponse:
        return generate_reply(body, request.app.state.session_store)
```

测试时可注入同一个 store 实例，断言跨请求续聊。

## 8. 内存方案的天花板（诚实写进笔记）

| 现象 | 原因 |
|------|------|
| 重启服务历史没了 | 数据在进程堆里 |
| 多 worker 互看不到 | 每个进程一份字典 |
| 无限聊会涨内存 | 没有裁剪/TTL |

后续（本阶段后半）：文件落盘、Redis、以及 Phase 4 里学过的摘要/滑动窗口，都会在「会话层」重新登场。

## 9. 今日一句话

> `session_id` 不是字段装饰，是打开历史抽屉的钥匙；钥匙和抽屉要一起交付。

## 10. 明日预告

Day 85 周挑战：把 OpenAPI /docs 打磨到「打开就能调通续聊与流式」的体验。

---

## 延伸（可选）

- FastAPI：`app.state` 与依赖注入
- 前端：把 `session_id` 放 URL query vs localStorage 的取舍
- 对比：无状态 JWT 会话 vs 服务端会话存储
