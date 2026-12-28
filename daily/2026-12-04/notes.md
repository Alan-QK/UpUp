# Day 77 笔记｜循环与冲突检测

## 1. 一句话定位

多智能体一跑起来，最贵的故障不是「答错」，而是**空转**：同一工具狂调、两角色乒乓拉扯、黑板互相覆盖——今天给运行时加内容敏感护栏。

## 2. 和 Day 47 有何不同？

| | Day 47（max_steps） | Day 77（循环/冲突检测） |
|--|---------------------|-------------------------|
| 停的依据 | 步数到顶 | 发现病态模式 |
| 敏感度 | 内容无关 | 看工具指纹 / 写冲突 |
| 典型场景 | 防无限循环硬顶 | 防重复调用与互相打架 |
| 产品直觉 | 超时熔断 | 异常模式熔断 |

两层要并存：先靠模式检测早停，再靠步数/预算托底。

## 3. 四类防护（今日实现）

```text
exact_repeat   连续相同 fingerprint 达到 N
frequency      滑动窗口内相同 fingerprint 达到 M
ping_pong      actor_action 严格 A-B-A-B…
write_conflict 异 agent 对同一 key 写不同 value
```

**fingerprint** = `tool|规范化参数`（不含 agent）  
**actor_action** = `agent:tool`（乒乓用）

前端对照：exact_repeat ≈ 防抖；frequency ≈ 限流；ping_pong ≈ 两组件事件互相触发；write_conflict ≈ 并发写同一 store key。

## 4. 推荐拦截优先级

```text
tool_call 到来
  → exact_repeat?
  → frequency?
  → ping_pong?（可关）
  → 通过则入 history

write 到来
  → write_conflict?
  → 通过则更新 blackboard
```

任一触发：`guard_trip` → `abort`，**后续步骤不执行**，违规步不落库。

## 5. 为何指纹不含 agent？

Researcher 搜了 `q=hot`，Writer 再搜同一句，对系统来说仍是重复劳动。  
循环看「做了什么」，乒乓才看「谁在做」。

## 6. 写冲突的宽松规则

| 情况 | 结果 |
|------|------|
| key 不存在 | 写入 |
| 同 agent 覆盖 | 允许（自己迭代） |
| 异 agent、同 value | 幂等，允许 |
| 异 agent、异 value | **冲突，中止** |

对应 Day 74 黑板：大内容进 board，但要有所有权意识。

## 7. 常见坑

1. **只靠 max_steps**：100 步内可以重复搜 50 次还烧钱  
2. **参数字典顺序不稳**：指纹要先 sort key  
3. **违规仍写入 history**：下一次判断会漂  
4. **把同值幂等当冲突**：协作方对账会误杀  
5. **无 trace**：你只看见 aborted，不知道是哪条规则

## 8. 自测口令

```bash
cd daily/2026-12-04/exercise
python3 -m pytest -q
python3 main.py --demo --trace
python3 main.py --case exact_repeat --trace
python3 main.py --case ping_pong --no-ping-pong --trace
python3 main.py --report
```

看到 happy 全绿、四类违规各自 abort，今天就算过关。

## 9. 明日预告

**Day 78｜多智能体成本控制**：全局 step / token 预算，防止协作放大账单。
