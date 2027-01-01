# Day 86 笔记｜超时与取消

## 1. 今天学什么？

Week 17 把 Agent 变成了「能聊、能流、能续、能查文档」的 API。  
Week 18 开始问更工程的问题：**请求挂住怎么办？用户半路关掉怎么办？**

| 概念 | 谁触发 | 你要保护什么 |
|------|--------|--------------|
| **上游超时** | LLM / 工具太慢，超过你设的 deadline | 服务线程、连接、下游配额 |
| **客户端取消** | 用户点停止 / 关页 / `AbortController` | 别继续烧 token、别空推 SSE |

两者都叫「别无限等」，但处置不同：超时通常回明确错误码；取消常常是**安静停下来**。

## 2. 前端心智对照

你最熟的取消模型：

```ts
const ctrl = new AbortController();
fetch("/chat", { signal: ctrl.signal });
// 用户点「停止」
ctrl.abort();
```

后端视角发生了什么？

1. TCP/HTTP 连接被客户端断开（或中止读）
2. 框架侧可观察到「客户端走了」（Starlette/FastAPI：`request.is_disconnected()`）
3. 你的生成循环应该**停止继续工作**，而不是傻等到模型说完

超时在前端也可能有：

```ts
await fetch("/chat", { signal: AbortSignal.timeout(10_000) });
```

注意：这只保证**浏览器不等了**；如果服务端没自己的 deadline，后端可能仍在调 LLM。  
**正确做法：两端都要有超时**——客户端体验超时 + 服务端硬超时。

## 3. 状态码怎么选？（先记这一张表）

| 情况 | 建议 | 为什么 |
|------|------|--------|
| 调上游 LLM / 工具超时 | **504** Gateway Timeout | 「我这边的上游没按时回来」 |
| 请求体不合法 | 422 | 校验失败（已有） |
| 会话不存在 | 404 | 已有 |
| 客户端取消 | 通常**不再强行写完整 JSON**；流式则停止继续 `yield` | 对方已经不听了 |

> 有人用 408 Request Timeout，语义偏「服务器等客户端传完 body 超时」。Agent API 更常见的是对**上游**超时用 504。

## 4. 今天的限时原语（同步版，可单测）

真实生产多用：

- `asyncio.wait_for(coro, timeout=...)`
- `httpx.Timeout(connect=..., read=...)`

但为了让「高级前端、Python 还在加练」的你先建立**可测直觉**，今天用同步函数：

```text
call_with_timeout(work, work_seconds, timeout_seconds, is_cancelled, sleep, tick)
```

它按小步 `tick` 睡觉来模拟「上游正在算」：

1. 每步先看有没有取消 → `RequestCancelledError`
2. 累计时间触达 timeout → `UpstreamTimeoutError`，且**不调用** `work`
3. 累计时间跑完 work_seconds → 才调用 `work()` 拿到结果

测试里把 `sleep` 换成「空函数」或「快进」，就不必真的等两秒。

## 5. 超时失败，会话写不写？

规则（今天强制）：

> **上游超时 / 限时内取消 → 不要 append user/assistant。**

原因：

- 用户看到的是失败，历史里却多了一轮「没成功的对话」，前端续聊会乱
- 流式若已先写完历史再推 delta，中途取消会留下完整 assistant——这是协议取舍；今天的策略是：**先限时生成，成功后再写历史；流式只对「推送阶段」做取消停止**

简化心智：

```text
限时生成（可超时/可取消）
   ├─ 失败 → 504 / 停，不写 store
   └─ 成功 → 写 store →（可选）按 delta 推送，推送中可停止
```

## 6. SSE 中途取消

推流循环伪代码：

```python
for event in events:
    if await request.is_disconnected():
        break  # 别再 yield，也别当 500
    yield format_sse(event)
```

前端表现：页面 loading 停住；已到的 delta 可保留。  
后端表现：循环退出。日志里记一笔 `client_cancelled` 便于对账成本。

## 7. 和「重试」的边界（预告 Day 87）

- **超时**：这一枪失败了，要不要自动再打一枪？→ 看幂等与是否安全  
- **取消**：用户不要了，**不要重试**

今天只做超时与取消；重试/幂等留给 Day 87。

## 8. 今日一句话

> 能聊只是功能；能在超时和取消时干净停下来，才是服务。

## 9. 明日预告

Day 87：重试与幂等——`request_id` 如何避免「用户连点两次下了两单」。

---

## 延伸（可选）

- `httpx.Timeout` 的 connect / read / write / pool 四段分别管什么  
- Nginx `499 Client Closed Request`  
- 流式场景下「取消后是否还要结算半截 usage」
