# Day 77 参考实现

对照 `loop_guard.py`。先自己做 exercise，再看这里。

关键点：

1. 指纹不含 agent：不同角色重复同一工具+参数仍算循环
2. exact_repeat 优先于 frequency；违规步不写入 history / blackboard
3. ping_pong 看 `actor_action`（agent:tool），可配置关闭
4. write_conflict：异 agent + 异 value 才冲突；同值幂等放行
