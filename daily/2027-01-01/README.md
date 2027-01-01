# Day 86｜超时与取消

> 日期：2027-01-01（周五）  
> Phase 5 / Week 18 · 学习日序号：**D86 / 120**  
> 建议时长：**85 分钟**（概念 25 + Coding 55 + 自检 5）

---

## 今日目标

学完今天，你能够：

1. 说清「上游超时」和「客户端取消」是两件不同的事，对应不同的处理方式
2. 手写一个可测的限时调用原语：`call_with_timeout`（可注入 sleep / cancel）
3. 让 Chat API 在上游超时时报 **504**，且**不污染**会话历史
4. 在 SSE 流式推送过程中响应取消（前端 AbortController 的后端视角）

---

## 学习内容（25 分钟）

请阅读：

1. [`curriculum/phases/phase-05-engineering.md`](../../curriculum/phases/phase-05-engineering.md)（Week 18 · D86）
2. 今日笔记：[`notes.md`](./notes.md)
3. 回顾：[`daily/2026-12-31/`](../2026-12-31/)（OpenAPI 周挑战收尾；本周进入可靠性）

重点抓住三件事：

- **超时保护服务**：LLM / 工具调用不能无限挂着  
- **取消保护用户与成本**：用户关掉页面后，别继续烧 token  
- **先可测再上异步**：今天用「可注入 sleep 的同步限时」建立直觉；真实项目再换成 `asyncio.wait_for` / `httpx.Timeout`

---

## Coding 练习（55 分钟）

目录：[`exercise/`](./exercise/)

### 依赖

```bash
python3 -m pip install --user 'fastapi>=0.115' 'uvicorn[standard]>=0.32' 'httpx>=0.27' pytest
```

> 练习**不**调用真实 LLM。用 `forced_delay_seconds` 模拟上游变慢；用 `is_cancelled` 钩子模拟 Abort。

### 任务

1. 完成 `exercise/reliability.py`：`TimeoutSettings` / `call_with_timeout` / 两个异常类
2. 完成 `exercise/chat_engine.py`：生成回复时套限时；流式 delta 之间检查取消
3. 完成 `exercise/app.py`：把设置挂到 `app.state`；上游超时 → **504**；流式遇取消则停止推送
4. `models.py` / `session_store.py` / `sse.py` / `health.py` / `openapi_meta.py` / `main.py` **已给齐**
5. 跑通测试：

```bash
cd daily/2027-01-01/exercise
python3 -m pytest -q
```

6. 手工试跑：

```bash
python3 main.py demo
python3 main.py timeout   # 强制慢上游 → 504
python3 main.py routes
# 可选：
python3 main.py serve
```

### 验收标准

- [ ] `pytest` 全部通过（纯本地，无外网）
- [ ] `work_seconds` 大于 `timeout_seconds` 时抛 `UpstreamTimeoutError`，且**不**调用 `work`
- [ ] 限时等待中 `is_cancelled()` 为真 → `RequestCancelledError`，且**不**调用 `work`
- [ ] `POST /chat` 上游超时 → HTTP **504**，detail 含 `timeout`
- [ ] 超时失败的请求**不会**在 session store 里留下 user/assistant
- [ ] 正常请求（无强制延迟）仍返回 `turn=N | echo: ...`，续聊语义保持
- [ ] 流式路径在 delta 之间检测到取消后停止继续 yield

---

## 参考实现

先自己做。卡住超过 20 分钟再看：[`solution/`](./solution/)

---

## 自检清单

- [ ] 我能用前端话解释：`AbortController.abort()` 对应后端什么信号
- [ ] 我知道为什么超时要用 504（上游超时），而不是随便用 500
- [ ] 我能说出：取消发生在「写历史之前」和「流式推送之中」分别意味着什么
- [ ] 我已知明天 Day 87：重试与幂等（`request_id`）

---

## 本周预告（Week 18 · 可靠性）

| Day | 主题 |
|-----|------|
| 86 | 超时与取消（今天） |
| 87 | 重试与幂等 |
| 88 | 限流与配额 |
| 89 | 配置分层（dev/prod） |
| 90 | 周挑战：故障注入演练 |

---

## 通知摘要（便于推送）

**Day 86｜超时与取消**  
为 Chat API 加上可测的上游超时（504）与流式取消；超时失败不写会话历史。  
路径：`daily/2027-01-01/`
