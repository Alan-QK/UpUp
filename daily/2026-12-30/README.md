# Day 84｜会话存储与 session_id 续聊

> 日期：2026-12-30（周三）  
> Phase 5 / Week 17 · 学习日序号：**D84 / 120**  
> 建议时长：**85 分钟**（概念 25 + Coding 55 + 自检 5）

---

## 今日目标

学完今天，你能够：

1. 说清 `session_id` 在 Chat API 里的真实职责：把多轮消息绑到同一会话
2. 实现进程内 `InMemorySessionStore`：解析/创建会话、读写消息、统计 user 轮次
3. 让 `POST /chat` 与 `POST /chat/stream` **共用同一存储**，无 `session_id` 时自动签发
4. 提供 `GET /sessions/{session_id}` 回看历史（前端会话面板的最小后端）

---

## 学习内容（25 分钟）

请阅读：

1. [`curriculum/phases/phase-05-engineering.md`](../../curriculum/phases/phase-05-engineering.md)（Week 17 · D84）
2. 今日笔记：[`notes.md`](./notes.md)
3. 回顾昨日：[`daily/2026-12-29/`](../2026-12-29/)（SSE 事件协议保持不变）

重点抓住三件事：

- **会话 ≠ 单次请求**：同 `session_id` 应能看见上一轮 user/assistant
- **存储可替换**：今天内存字典；明天可换成文件/Redis，路由契约尽量不动
- **流式也要写历史**：在生成完整 reply 时落库一次，不要每个 delta 写一次

---

## Coding 练习（55 分钟）

目录：[`exercise/`](./exercise/)

### 依赖

```bash
python3 -m pip install --user 'fastapi>=0.115' 'uvicorn[standard]>=0.32' 'httpx>=0.27' pytest
```

> 练习**不**调用真实 LLM；续聊语义用 `turn=N | echo: ...` 的确定性 Mock 表达。

### 任务

1. 完成 `exercise/session_store.py`：`resolve_session_id` / `get_messages` / `append` / `user_turn_count` / `has_session`
2. 完成 `exercise/chat_engine.py`：`generate_reply(request, store)` 读写会话；流式辅助函数已给齐
3. 完成 `exercise/app.py`：把 store 挂到 `app.state`；`/chat`、`/chat/stream`、`GET /sessions/{session_id}`
4. `models.py` / `sse.py` / `health.py` / `main.py` **已给齐**，阅读即可
5. 跑通测试：

```bash
cd daily/2026-12-30/exercise
python3 -m pytest -q
```

6. 手工试跑：

```bash
python3 main.py demo
python3 main.py routes
# 可选：
python3 main.py serve
# curl -s -X POST http://127.0.0.1:8000/chat -H 'Content-Type: application/json' \
#   -d '{"message":"hi"}'
# curl -s http://127.0.0.1:8000/sessions/<上一步返回的 session_id>
```

### 验收标准

- [ ] `pytest` 全部通过（纯本地，无外网）
- [ ] 不传 `session_id`：响应里仍有新签发的 id；第二轮带上该 id 后 `turn` 递增
- [ ] 同 `session_id` 两次 `/chat`：历史含 2 user + 2 assistant
- [ ] `/chat/stream` 的 `done.session_id` 与非流式规则一致，且会写入同一 store
- [ ] 未知 `session_id` 的 `GET /sessions/...` → 404
- [ ] 空 `message` → 422（`/chat` 与 `/chat/stream`）
- [ ] OpenAPI paths 含 `/sessions/{session_id}`

---

## 参考实现

先自己做。卡住超过 20 分钟再看：[`solution/`](./solution/)

---

## 自检清单

- [ ] 我能画出：请求进门 → resolve session → append user → 生成 reply → append assistant → 返回
- [ ] 我知道为何流式路径应「先完整生成再切 delta」，而不是边流边反复 append
- [ ] 我能解释内存存储的上限（进程重启丢失）以及下一步可换成什么
- [ ] 我已知明天 Day 85：周挑战——完善 OpenAPI / 可调试体验

---

## 本周预告（Week 17 · API 服务化）

| Day | 主题 |
|-----|------|
| 81 | FastAPI 入门 |
| 82 | Chat 接口设计 |
| 83 | SSE 流式响应 |
| 84 | 会话 ID 与存储（今天） |
| 85 | 周挑战：完善 OpenAPI |

---

## 通知摘要（便于推送）

**Day 84｜会话存储与 session_id 续聊**  
实现内存会话库：自动签发 `session_id`、多轮 `turn=N | echo`、`GET /sessions/{id}` 回看历史（`/chat` 与 `/chat/stream` 共用）。  
路径：`daily/2026-12-30/`
