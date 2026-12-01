# Day 74 笔记｜共享黑板 / 消息总线

## 1. 一句话定位

**共享黑板（Blackboard）**：多角色读写同一份「事实区」；**消息总线（Message Bus）**：按主题发布事件，发布者不关心谁在听。两者常一起用：总线通知「有新东西」，黑板存「东西本身」。

## 2. 三种通信形态对照

| | 流水线（Day 72） | 主管-工人（Day 73） | 黑板 / 总线（今天） |
|--|------------------|---------------------|---------------------|
| 数据怎么走 | A 把 Brief 交给 B | 任务进、结果出 | 多角色读写共享区 |
| 耦合 | 强（上下游合约） | 中（路由表） | 弱（约定 key / topic） |
| 适合 | 固定工序 | 异构分流 | 多贡献者、可并行、需回放 |
| 风险 | 空交接 | 分错工人 | 键冲突 / 脏读 / 无归属 |

```text
          publish(topic)
Agent A ───────────────► MessageBus ──► Agent B / C（订阅者）
   │                         │
   │ put(key, value)         │（事件只通知，不存大对象）
   ▼                         ▼
         Blackboard（facts + audit）
```

## 3. 为什么需要黑板？

点对点交接（Day 72）很清晰，但一旦角色变多：

- Researcher 产出要给 Writer **和** Reviewer
- Reviewer 改意见后 Writer 还要再读
- 主管想随时看「目前板上有什么」

若继续用「函数返回值一路传」，参数列表会爆炸。黑板把「中间产物」沉到共享层：

- `goal` / `findings` / `draft` / `review` 都是命名槽位
- 谁写的、何时写的，靠 **归属 + 审计** 可回放

前端类比：

| Agent 概念 | 前端直觉 |
|------------|----------|
| Blackboard | 全局 store / 共享 context |
| put / get | setState / selector |
| audit log | Redux DevTools action 历史 |
| MessageBus | EventEmitter / mitt / 消息队列 |
| topic 订阅 | 按事件名监听，不必 import 对方组件 |

## 4. 总线 ≠ 黑板

常见混淆：把所有东西都塞进事件 payload。

| | 黑板 | 总线 |
|--|------|------|
| 存什么 | 事实、产物、状态快照 | 「发生了什么」的通知 |
| 寿命 | 任务期间可持续读 | 事件瞬时；history 仅供回放 |
| 体积 | 可以稍大（要点列表） | 宜小（key 名、状态码） |
| 读法 | 按 key 主动拉 | 订阅后被动推 |

好习惯：

1. **大内容进黑板**（`findings`、`draft`）
2. **总线只发信号**（`research.done`，payload 写 `keys=["findings"]`）
3. 订阅者收到信号后再 `board.get("findings")`

## 5. 写入必须带归属

没有归属的共享状态 = 无法追责的全局变量。

最小约定：

```text
put(key, value, owner="researcher")
→ 当前值更新
→ audit 追加一条 {key, owner, action=put|overwrite, ...}
```

规则建议：

1. **首次写入**记 `put`；**覆盖**记 `overwrite`（方便测「谁改了草稿」）
2. 读可以不记，或只在调试模式记（今天练习读不写 audit，保持简单）
3. 禁止匿名写入（`owner` 必填且非空）

## 6. 今日协作剧本（无 LLM）

固定三角色，经黑板协作：

```text
1. post_goal     → board["goal"] = …；bus.publish("goal.posted")
2. researcher    → 读 goal，写 findings；publish("research.done")
3. writer        → 读 findings，写 draft；publish("write.done")
4. reviewer      → 读 draft，写 review；publish("review.done")
5. done          → 汇总 CollaborationResult + trace
```

约束（刻意为之）：

- Writer **不得**调用 Researcher 函数；只能读黑板
- Reviewer **不得**改 draft；只能写 `review` 槽
- 顺序仍串行（明天 Day 75 再谈更完整三角色编排）；今天重点是**通信介质**，不是调度算法

## 7. Trace：协作黑匣子

成功路径建议：

```text
[orchestrator] post     → goal=…
[researcher]   research → findings=…
[writer]       write    → draft=…
[reviewer]     review   → verdict=…
[orchestrator] done     → ok
```

调试时先问：是槽位空了，还是事件没发到？没有 audit / bus history，你分不清。

## 8. 何时不要用黑板

| 场景 | 更好选择 |
|------|----------|
| 两步固定交接且产物单一 | Day 72 结构化 Brief |
| 每次只打一个专职工人 | Day 73 Supervisor |
| 强一致事务、要回滚整条链 | 显式工作流引擎 / 状态机（Day 69） |
| 密钥、用户隐私 | **绝不**进共享黑板明文 |

黑板是协作工具，不是「什么都往里扔」的垃圾桶。

## 9. 与前后日的关系

```text
Day 72：结构化点对点交接
Day 73：主管路由到单工人
Day 74：多角色共享状态 + 事件总线   ← 今天
Day 75：周挑战 · 三角色综合（研究+写作+审校）
```

## 10. 常见坑

| 坑 | 修好 |
|----|------|
| 事件 payload 塞整篇草稿 | 草稿进黑板，事件只带 key |
| 无归属覆盖 | put 强制 owner + overwrite 审计 |
| Agent 互相 import 调用 | 只依赖 board/bus；编排器串顺序 |
| 把黑板当长期记忆 | 任务级共享 ≠ Day 63 跨会话向量记忆 |

## 11. 今日一句话

> 黑板存事实，总线发信号；写入带归属、事件可回放——多角色协作先把通信介质做对。

## 12. 明日预告

Day 75：周挑战 · 三角色协作——把流水线、路由与黑板串成可演示的研究+写作+审校小队。

---

## 我的记录（请自己填写）

1.  
2.  
3.  
