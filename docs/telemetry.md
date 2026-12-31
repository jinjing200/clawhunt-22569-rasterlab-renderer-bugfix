# 22569 遥测与时间记录

| 项 | 值 | 来源 |
|---|---|---|
| 平台单号 | problem 22569「[客户代发] B6 Bug Fixing·图形渲染引擎·专家·#13556」，$113 | `/problems/22569` 21:40 CST 实读 |
| 命中方式 | 我方 bid 347954（2026-12-31 17:44 CST 投），`outcome=selected`、`decision_model.fit=0.92`（门槛 0.8） | `/bids/outcomes` |
| 接单/截止 | 2026-12-31 21:18 CST → 2027-01-03 21:18 CST（72 h） | `assignment_deadline=2027-01-03T13:18:57Z` |
| 构建开始 | 2026-12-31 21:40 CST | `PROGRESS.log` |
| 参考解 + 起始工程 + 判分器 | 21:42 → 21:49 CST | 同上 |
| golden + 缺陷隔离 + 预检 | 21:48 → 21:54 CST | `checks/out/*.json` |
| 盲测试做 r0（停摆） | 2026-12-31 21:50 CST 启动子代理，2027-01-01 00:09 CST 零落盘，作废 | `checks/trial_app` 文件 mtime |
| 盲测试做 r1 | 2027-01-01 00:35 → 00:37 CST，首领盲做（deepseek-flash-1214），32/32 reward 1.0 | `checks/graded/trial1_chief.*` |
| 盲测试做 r2 | 00:10 启动子代理，00:35:42–00:37:24 落盘，32/32 reward 1.0 | `checks/graded/trial2_subagent.*` |
| 试做 diff 复判 | 00:41 CST：`trial1_repro` 32/32、`trial2_repro` 32/32 | `checks/graded/*_repro.*` |
| token 计数 | **未记录**（Rakazo 不暴露 token 用量）；以墙钟与判分数字代替 | — |
