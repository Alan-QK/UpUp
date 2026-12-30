# Day 78 笔记｜多智能体成本控制

## 1. 一句话定位

多智能体最容易踩的坑不是「答得差」，而是**账单指数感**：角色一多，每步都像「就一次 LLM」，加起来却是 N×M×token。今天给运行时加**全局预算账本**。

## 2. 三层刹车怎么分工？

| 层 | 代表 | 防什么 |
|----|------|--------|
| 步数硬顶 | Day 47 `max_steps` | 无限循环空转 |
| 模式早停 | Day 77 循环/冲突 | 重复调用、乒乓、写打架 |
| 费用托底 | **Day 78 预算** | 协作放大把 token/钱烧光 |

产品直觉：步数像超时、模式像异常熔断、预算像账户余额。

## 3. 放大效应（心算）

```text
单 Agent：  8 步 × 800 token ≈ 6.4k
三角色流水线：每人 8 步 × 800 ≈ 19.2k   （×3）
再加反思轮 / 审校打回：再 ×1.5～2
```

前端对照：你不会让每个微前端各自无限打埋点；同理，Agent 集群要有**总配额**，不能只信「我这边还行」。

## 4. 今日账本模型

```text
BudgetConfig
  max_steps / max_tokens / max_cost_usd
  input_per_1k / output_per_1k   # 估价用

事件
  LlmCharge(agent, input_tokens, output_tokens)  # 占 1 step + tokens + $
  ToolCharge(agent, tool)                        # 占 1 step，token/费用为 0

流程（每一步）
  estimate → 若会超限：budget_trip → abort（不入账）
           → 否则 charge 入账 → 继续
```

**检查优先级（固定）**：`steps` → `tokens` → `cost`。  
同一估价若多项都会爆，只报**最先**触达的那条，方便测试与复盘。

## 5. 为何「先估价再入账」？

如果先写入再判断，账本会被污染：

- `steps_used` 多算一步
- 报表里「超限那一步」看起来像已经花出去了
- 重试/恢复时基数错误

正确姿势与支付系统一样：**authorize → capture**；拒绝则余额不变。

## 6. per-agent 汇总干什么用？

全局池决定「能不能继续」；按 agent 切片回答「谁在烧钱」：

```text
researcher: tokens=2400 steps=3
writer:     tokens=1800 steps=2
reviewer:   tokens=900  steps=1
```

联调时先砍最贵角色的上下文，而不是盲目降所有人的 temperature。

## 7. 常见坑

1. **只限单 Agent**：Supervisor 省着花，三个工人各自满配  
2. **只数 step 不数 token**：一步里塞超长上下文照样破产  
3. **浮点费用裸比**：今日练习用「美元 × 1e6 再取整」的微美元，避免 `0.1+0.2`  
4. **超限仍入账**：测试会立刻抓到  
5. **无 trace**：只看见 `budget_exceeded`，不知道是 steps 还是 cost

## 8. 自测口令

```bash
cd daily/2026-12-21/exercise
python3 -m pytest -q
python3 main.py --demo --trace
python3 main.py --case cost_limit --trace
python3 main.py --report
```

看到 happy 全绿、三类超限各自 abort 且账本干净，今天就算过关。

## 9. 明日预告

**Day 79｜演示脚本与样例任务**：把 HITL / 循环护栏 / 预算控制串成可讲 3 分钟的 demo。
