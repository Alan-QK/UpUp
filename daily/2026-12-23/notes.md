# Day 79 笔记｜演示脚本与样例任务

## 1. 一句话定位

里程碑前一天不做新架构，做**可讲清楚**：两条样例 + 固定拍点 + 约三分钟口播，把 Week 16 护栏讲给人听。

## 2. 「能跑」和「能演示」差在哪？

| 能跑 | 能演示 |
|------|--------|
| 测试绿了 | 有固定开场钩子 |
| 功能都在 | 有时间轴提词卡 |
| 作者会用 | 别人照着卡也能讲 |
| 只有 happy | **必须有失败/护栏样例** |

前端对照：你上线前会准备「演示账号 + 演示路径」；Agent 同理，要准备 **Demo Script**，不是现场想词。

## 3. 今日两条样例（记住 id）

```text
happy_publish   完整闭环：研究→写作→审校→HITL 批准→发布（预算内）
guarded_abort   故意重复 search → loop_guard exact_repeat → 中止 + 旁白预算
```

讲给评审听时的顺序建议：**先成功再失败**。成功建立信任，失败证明工程意识。

## 4. 拍点（Beat）模型

```text
DemoBeat
  action        机器可断言的步骤名（intro/research/...）
  speaker_line  人口播的一句
  seconds       这一拍预算时长
  feature       crew | hitl | loop_guard | budget
```

特性标签让脚本可抽检：「happy 有没有讲到 HITL？」「guarded 有没有讲到循环护栏？」

## 5. 三分钟怎么切

```text
0:00  开场定位（拓扑一句话）
0:10  样例一 happy（约 2 分钟内）
~2:00 样例二 guarded（约 1 分钟）
结尾  金句：能演示护栏，才像工程
```

练习里两任务合计时长必须落在 **150–210 秒**——可测的「约三分钟」。

## 6. 和前几天怎么串

| Day | 能力 | 演示时怎么提一句 |
|-----|------|------------------|
| 75 | 三角色 + 黑板 | 「谁写 findings、谁起草、谁只审不改」 |
| 76 | HITL | 「medium/high 必须人点 approve 才 publish」 |
| 77 | loop_guard | 「相同 fingerprint 再搜一次直接中止」 |
| 78 | 预算 | 「steps→tokens→cost，先估价再入账」 |

## 7. 常见坑

1. **只 demo happy**：审的人以为没有护栏  
2. **口播太散**：没有 action 序列，测试和复述都对不齐  
3. **没有时长**：讲了 8 分钟还在介绍概念  
4. **把脚本写成博客**：演示要短句、可念、可暂停指屏幕  
5. **忘记明日**：Day 80 要把这些打磨进 `projects/research-crew`

## 8. 自测口令

```bash
cd daily/2026-12-23/exercise
python3 -m pytest -q
python3 main.py --demo --trace
python3 main.py --case happy_publish --cue
python3 main.py --script
python3 main.py --report
```

看到两条样例状态正确、合计时长落窗、报告含 Day 80，今天就算过关。

## 9. 明日预告

**Day 80｜里程碑：research-crew**：按验收清单打磨项目——拓扑 README、HITL、护栏、预算、可演示脚本一并收口。
