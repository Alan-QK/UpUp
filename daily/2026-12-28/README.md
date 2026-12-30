# Day 82｜Chat 接口设计

> 日期：2026-12-28（周一）  
> Phase 5 / Week 17 · 学习日序号：**D82 / 120**  
> 建议时长：**80 分钟**（概念 25 + Coding 50 + 自检 5）

---

## 今日目标

学完今天，你能够：

1. 用 Pydantic 设计 `POST /chat` 的请求体与响应体（类型驱动文档）
2. 实现非流式 Chat 接口：校验入参 → Mock 回复 → 返回 usage
3. 说清「空消息 / 缺字段」为何走 **422**，而不是业务里自己 `if` 散弹
4. 把前端 `fetch('/chat', { body })` 的契约想清楚，为明天 SSE 留扩展点

---

## 学习内容（25 分钟）

请阅读：

1. [`curriculum/phases/phase-05-engineering.md`](../../curriculum/phases/phase-05-engineering.md)（Week 17 · D82）
2. 今日笔记：[`notes.md`](./notes.md)
3. 回顾昨日：[`daily/2026-12-25/`](../2026-12-25/)（Hello + Health 保留）

重点抓住三件事：

- **契约先行**：先定 JSON 形状，再接真 LLM（今天用 Mock）
- **校验交给框架**：`Field(min_length=1)` → 自动 422 + OpenAPI
- **响应可观测**：至少回 `reply` / `model` / `usage`，前端和排障都省事

---

## Coding 练习（50 分钟）

目录：[`exercise/`](./exercise/)

### 依赖

```bash
python3 -m pip install --user 'fastapi>=0.115' 'uvicorn[standard]>=0.32' 'httpx>=0.27' pytest
```

> 练习**不**调用真实 LLM；`chat_engine` 用确定性 Mock，方便单测。

### 任务

1. 完成 `exercise/models.py`：`ChatRequest` / `Usage` / `ChatResponse`
2. 完成 `exercise/chat_engine.py`：`generate_reply`
3. 完成 `exercise/app.py`：在 Day 81 基础上注册 `POST /chat`
4. `main.py` **已给齐**，阅读即可
5. 跑通测试：

```bash
cd daily/2026-12-28/exercise
python3 -m pytest -q
```

6. 手工试跑：

```bash
python3 main.py demo
python3 main.py routes
# 可选：真正起服务
python3 main.py serve
# 然后在 /docs 里试 POST /chat
```

### 验收标准

- [ ] `pytest` 全部通过（纯本地，无外网）
- [ ] `POST /chat` 合法请求返回 200，体含 `reply` / `model` / `usage`
- [ ] `message` 为空字符串 → 422
- [ ] `usage.total_tokens == prompt_tokens + completion_tokens`
- [ ] OpenAPI paths 包含 `/`、`/health`、`/chat`
- [ ] 未传 `session_id` 时响应里 `session_id` 为 `null`（或省略且测试兼容）

---

## 参考实现

先自己做。卡住超过 20 分钟再看：[`solution/`](./solution/)

---

## 自检清单

- [ ] 我能画出 `POST /chat` 的请求 / 响应字段表
- [ ] 我知道 422 与 400 / 500 的大致分工（校验 vs 业务 vs 未处理异常）
- [ ] 我能解释：为什么今天用 Mock，而不是一上来接真实 API Key
- [ ] 我已知明天 Day 83：SSE 流式 `/chat/stream`

---

## 本周预告（Week 17 · API 服务化）

| Day | 主题 |
|-----|------|
| 81 | FastAPI 入门 |
| 82 | Chat 接口设计（今天） |
| 83 | SSE 流式响应 |
| 84 | 会话 ID 与存储 |
| 85 | 周挑战：完善 OpenAPI |

---

## 通知摘要（便于推送）

**Day 82｜Chat 接口设计**  
用 Pydantic 定契约，实现 `POST /chat`（Mock 回复 + usage）；空消息走 422。  
路径：`daily/2026-12-28/`
