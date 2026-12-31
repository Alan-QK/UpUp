# Day 85｜周挑战：完善 OpenAPI / 可调试体验

> 日期：2026-12-31（周四）  
> Phase 5 / Week 17 · 学习日序号：**D85 / 120**  
> 建议时长：**90 分钟**（概念 20 + Coding 65 + 自检 5）

---

## 今日目标

学完今天，你能够：

1. 把「能跑的 Chat API」升级成「打开 `/docs` 就能调通」的契约文档
2. 用 FastAPI / Pydantic 补齐：描述、示例、标签分组、404 响应说明、servers
3. 用测试断言 OpenAPI 质量（而不只靠肉眼扫一眼 Swagger）
4. 用前端视角验收：陌生人只看 `/docs`，也能完成「首聊 → 续聊 → 回看 → 流式」

---

## 学习内容（20 分钟）

请阅读：

1. [`curriculum/phases/phase-05-engineering.md`](../../curriculum/phases/phase-05-engineering.md)（Week 17 · D85）
2. 今日笔记：[`notes.md`](./notes.md)
3. 回顾本周：Day 81–84（Hello → Chat → SSE → Session）

重点抓住三件事：

- **OpenAPI = 前后端合同**：比 README 更硬，比口头约定更稳
- **默认可运行 ≠ 可调试**：没 example / 没分组 / 没 404 说明时，Swagger「Try it out」会卡人
- **文档也要测**：对 `app.openapi()` 写断言，防回归把描述冲掉

---

## Coding 练习（65 分钟）

目录：[`exercise/`](./exercise/)

### 依赖

```bash
python3 -m pip install --user 'fastapi>=0.115' 'uvicorn[standard]>=0.32' 'httpx>=0.27' pytest
```

> 练习**不**调用真实 LLM；业务逻辑沿用 Day 84 的 Mock 续聊（已给齐）。今天只打磨 OpenAPI 体验。

### 任务

1. 完成 `exercise/openapi_meta.py`：应用描述（含调试步骤）、`OPENAPI_TAGS`、`SERVERS`
2. 完成 `exercise/models.py`：为字段补 `description` + `examples`（让 Try it out 预填合理值）
3. 完成 `exercise/app.py`：把元数据接到 `FastAPI(...)`；给路由加 `tags` / `summary` / `description` / `responses`
4. `session_store.py` / `chat_engine.py` / `sse.py` / `health.py` / `main.py` **已给齐**，阅读即可
5. 跑通测试：

```bash
cd daily/2026-12-31/exercise
python3 -m pytest -q
```

6. 手工试跑：

```bash
python3 main.py demo
python3 main.py openapi
python3 main.py routes
# 可选：真正起服务后打开文档页
python3 main.py serve
# 浏览器：http://127.0.0.1:8000/docs
```

### 验收标准

- [ ] `pytest` 全部通过（纯本地，无外网）
- [ ] OpenAPI `info.description` 含「续聊」调试步骤（中文关键词即可）
- [ ] `tags` 至少覆盖 `meta` / `chat` / `sessions` 三类
- [ ] `ChatRequest.message` 有 description，且 schema 带 example
- [ ] `GET /sessions/{session_id}` 在 OpenAPI 中声明 `404` 响应
- [ ] `/chat`、`/chat/stream`、`/sessions/{session_id}` 均有 summary
- [ ] `servers` 含本地 `http://127.0.0.1:8000`
- [ ] 版本号为 `0.5.0`；业务续聊回归仍绿

---

## 参考实现

先自己做。卡住超过 25 分钟再看：[`solution/`](./solution/)

---

## 自检清单

- [ ] 我能解释：为什么要把 example 写进 schema，而不是只写在笔记里
- [ ] 我知道 `tags` 如何影响 `/docs` 的侧边分组
- [ ] 我能向前端同事 1 分钟讲清：首聊不传 `session_id`，续聊必传
- [ ] 我已知下周 Day 86：超时与取消（可靠性）

---

## 本周回顾（Week 17 · API 服务化）

| Day | 主题 |
|-----|------|
| 81 | FastAPI 入门 |
| 82 | Chat 接口设计 |
| 83 | SSE 流式响应 |
| 84 | 会话 ID 与存储 |
| 85 | 周挑战：完善 OpenAPI（今天） |

---

## 通知摘要（便于推送）

**Day 85｜周挑战：完善 OpenAPI / 可调试体验**  
给 Chat API 补齐描述、示例、标签与 404 说明，让 `/docs` 打开就能调通首聊→续聊→回看→流式。  
路径：`daily/2026-12-31/`
