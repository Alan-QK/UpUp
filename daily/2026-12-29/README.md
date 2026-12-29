# Day 83｜SSE 流式接口

> 日期：2026-12-29（周二）  
> Phase 5 / Week 17 · 学习日序号：**D83 / 120**  
> 建议时长：**80 分钟**（概念 25 + Coding 50 + 自检 5）

---

## 今日目标

学完今天，你能够：

1. 说清 **SSE（Server-Sent Events）** 与一次性 JSON 响应的差别（前端怎么「一块一块」收）
2. 实现 `POST /chat/stream`：同一套 `ChatRequest`，用 `text/event-stream` 推送 `delta` + `done`
3. 用 Mock 引擎把完整 `reply` 切成增量块，并在结束事件里带回 `usage`
4. 保持昨日 `POST /chat` 不动——**流式是传输形态，不是另一套业务契约**

---

## 学习内容（25 分钟）

请阅读：

1. [`curriculum/phases/phase-05-engineering.md`](../../curriculum/phases/phase-05-engineering.md)（Week 17 · D83）
2. 今日笔记：[`notes.md`](./notes.md)
3. 回顾昨日：[`daily/2026-12-28/`](../2026-12-28/)（`POST /chat` 契约）

重点抓住三件事：

- **同一请求体**：流式路由仍用 `ChatRequest`（空串照样 422）
- **事件协议**：`delta`（文本增量）→ `done`（完整 reply + usage）
- **前端心智**：`fetch` + `ReadableStream` / `EventSource` 逐行读 `data:`

---

## Coding 练习（50 分钟）

目录：[`exercise/`](./exercise/)

### 依赖

```bash
python3 -m pip install --user 'fastapi>=0.115' 'uvicorn[standard]>=0.32' 'httpx>=0.27' pytest
```

> 练习**不**调用真实 LLM；流式内容由 Mock 确定性切分，方便单测。

### 任务

1. Day 82 的 `models` / `generate_reply` / `/` `/health` `/chat` **已给齐**，阅读即可
2. 完成 `exercise/chat_engine.py`：`iter_reply_deltas`、`build_stream_events`
3. 完成 `exercise/sse.py`：`format_sse`
4. 完成 `exercise/app.py`：注册 `POST /chat/stream`（`StreamingResponse`）
5. `main.py` **已给齐**，阅读即可
6. 跑通测试：

```bash
cd daily/2026-12-29/exercise
python3 -m pytest -q
```

7. 手工试跑：

```bash
python3 main.py demo
python3 main.py routes
# 可选：真正起服务后用 curl 看流
python3 main.py serve
# curl -N -X POST http://127.0.0.1:8000/chat/stream \
#   -H 'Content-Type: application/json' \
#   -d '{"message":"hello stream"}'
```

### 验收标准

- [ ] `pytest` 全部通过（纯本地，无外网）
- [ ] `POST /chat` 回归仍为 200 + JSON
- [ ] `POST /chat/stream` 返回 `text/event-stream`
- [ ] SSE 中多条 `type=delta`，拼接后等于完整 `reply`（与非流式一致）
- [ ] 最后一条为 `type=done`，含 `reply` / `model` / `session_id` / `usage`
- [ ] 空 `message` → 422（流式路由同样）
- [ ] OpenAPI paths 含 `/chat/stream`

---

## 参考实现

先自己做。卡住超过 20 分钟再看：[`solution/`](./solution/)

---

## 自检清单

- [ ] 我能画出一条 SSE 响应里 `delta` → `done` 的顺序
- [ ] 我知道为何流式仍用 `POST` + JSON body（而不是只能 GET 的经典 EventSource）
- [ ] 我能解释：`StreamingResponse` 与直接 `return ChatResponse` 的差别
- [ ] 我已知明天 Day 84：会话存储与 `session_id` 续聊

---

## 本周预告（Week 17 · API 服务化）

| Day | 主题 |
|-----|------|
| 81 | FastAPI 入门 |
| 82 | Chat 接口设计 |
| 83 | SSE 流式响应（今天） |
| 84 | 会话 ID 与存储 |
| 85 | 周挑战：完善 OpenAPI |

---

## 通知摘要（便于推送）

**Day 83｜SSE 流式接口**  
在 `POST /chat` 之上实现 `POST /chat/stream`：SSE 推送 `delta` + `done`（Mock 切分 + usage）。  
路径：`daily/2026-12-29/`
