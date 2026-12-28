# Day 76 笔记｜HITL 审批节点

## 1. 一句话定位

多智能体把稿子写完、机器审校过了，**对外发布前再卡一道人**：批准才上线，拒绝/改稿/超时都不得发布。

## 2. 和 Day 59 有何不同？

| | Day 59（工具确认） | Day 76（发布门） |
|--|-------------------|------------------|
| 卡住的位置 | 危险 **tool call** 之前 | 内容 **publish** 之前 |
| 防的是什么 | 退款/删号等副作用 | 对外口径错误、误发公告 |
| 典型决策 | approve / reject / timeout | + `request_changes` |
| 产品直觉 | 危险按钮二次确认 | 发布流水线审批单 |

两层可以并存：工具层 HITL + 发布层 HITL。

## 3. 推荐流水线

```text
intake
  → auto_review（机器门禁）
      ├─ fail → aborted（不打扰人）
      └─ pass
           → needs_hitl?
                ├─ no（低风险自动发布）→ published
                └─ yes → pending_hitl → 人审
                     ├─ approve → published
                     ├─ reject → rejected
                     ├─ request_changes → needs_changes
                     └─ timeout → timed_out
```

前端对照：`pending_hitl` ≈ 审批 Modal / 工单；`trace` ≈ 审批时间线。

## 4. 风险策略（今日默认）

- **low**：内部笔记等，可 `auto_publish_low=True` 跳过人审
- **medium / high**：必须 HITL
- **high** 额外启发式：标题应带「发布/公告/通知…」信号（演示用，生产换成策略引擎）

策略要可配置：`PublishPolicy.require_hitl` / `auto_publish_low`。

## 5. 为什么自动审校失败不进 HITL？

人的注意力是稀缺资源。缺 `## 来源`、正文过短这类**机器能判**的问题，应直接 `aborted`，别把垃圾审批单推给值班同学。

## 6. 可注入 Approver

```text
生产：UI / 企微审批 / 工单系统
单测：ScriptedApprover（队列弹决策，空 → timeout）
```

和 Day 59 的 `ScriptedConfirmHook` 同构——**可测性优先于真实 UI**。

## 7. 常见坑

1. **把 HITL 写成 `input()`**：单测无法跑；要用钩子注入  
2. **拒绝后仍写入 published_body**：等于没门禁  
3. **低风险也强制人审且无策略开关**：值班会被噪声淹没  
4. **无 trace**：出了事无法证明「谁何时批的」  
5. **混淆 auto_review 与 HITL**：前者机器，后者人类

## 8. 自测口令

```bash
cd daily/2026-12-03/exercise
python3 -m pytest -q
python3 main.py --demo --trace
python3 main.py --branch reject --trace
python3 main.py --report
```

看到 low 自动发布、medium 批准、high 拒绝、残缺稿 aborted，今天就算过关。

## 9. 明日预告

**Day 77｜冲突与循环检测**：防多智能体重复工具调用、互相打架与无效循环。
