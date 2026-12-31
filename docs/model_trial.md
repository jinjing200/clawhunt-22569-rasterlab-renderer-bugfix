# 22569 模型试做记录（AC-3「附至少一个主流强模型试做结果」）

结论：两轮独立盲测（模型 deepseek-flash-1214，Rakazo 默认）都在看不到参考解与判分器的前提下修好全部 7 个缺陷，隐藏判分器均 **32/32、reward 1.0**（14 个场景 max=0、mean=0.000，逐字节命中黄金帧）。

## 1 试做设置

| 项 | 值 |
|---|---|
| 模型 | deepseek-flash-1214（Rakazo 默认模型，OpenAI-compatible），两轮同一模型、两条独立路径 |
| 盲测输入 | `blind_pkg_22569.zip`（40 文件，zip 37,825 B）：只有 `instruction.md` 与起始工程 `app/`（`renderer/`、6 个可见场景、可见 `tests/` 12 条 + golden 6 帧）。**不含**参考解、隐藏场景、隐藏黄金帧、判分器 |
| 禁读 | 口头约束、非沙箱：不得读本地题包 `~/clawhunt/22569`，不得 clone 仓库；只解压盲测包。两轮发起时都写明，双方回报未读 |
| 判分 | 试做结束后把试做产物当 `APP_DIR`，`FIXTURES_DIR=harbor_task/tests/fixtures` 跑隐藏判分器 `harbor_task/tests/test.sh`，脚本 `checks/grade_trial.py`，原始输出存 `checks/graded/` |
| token | **未记录**（Rakazo 不暴露 token 用量），以墙钟与判分数字代替 |

## 2 时间线（含一次停摆，如实记录）

| 轮 | 试做方 | 开始 CST | 落盘 CST | 回传 CST | 结果 |
|---|---|---|---|---|---|
| r0 | 子代理 blind-trial-22569 | 2026-12-31 21:50 | 零落盘（`checks/trial_app` 文件 mtime 仍是 21:49 的起始快照） | — | 2h19m 无写盘，判停摆、作废 |
| r1 | 首领（Chief bot，独立机器人身份） | 2027-01-01 00:35 | 00:36–00:37 | 00:37 | **32/32，reward 1.0**（用时约 2 分钟） |
| r2 | 子代理 blind-trial-22569-r2 | 00:10 | 00:35:42–00:37:24 | 00:37 | **32/32，reward 1.0** |

r1 的完整日志另存（首领交回的 `22569_blind_trial_log.md`：起始 `Ran 12 tests FAILED (failures=5)` → 结束 `Ran 19 tests OK`）。

## 3 两轮产出与隐藏判分（本机实跑）

| 项 | r1 首领 | r2 子代理 |
|---|---|---|
| 改动文件 | `renderer/clip.py` `pipeline.py` `raster.py` `texture.py`（4 个，其余 0 改动） | 同 4 个文件 |
| 新增回归测试 | `tests/test_bug_regressions.py`，7 条 `test_bug_*`（171 行） | 同文件名，7 条 `test_bug_*`（160 行） |
| 可见自测 | `Ran 19 tests in 0.391s` → `OK` | `Ran 19 tests in 0.308s` → `OK` |
| 隐藏判分 | **32/32，reward 1.0，failed=[]** | **32/32，reward 1.0，failed=[]** |
| 分组 | HID 16/16 · VIS 12/12 · contract 2/2 · tests 2/2 | HID 16/16 · VIS 12/12 · contract 2/2 · tests 2/2 |
| 14 场景像素差 | 每个场景 `max=0 tol=3`、`mean=0.000 tol=0.30` | 同 |
| 契约 | `DET-REPEAT sha 35e8b6705649 vs 35e8b6705649`；`META-CONTRACT keys=8 sha_match=True` | 同 |
| `TESTS-ADDED` / `TESTS-PASS` | `test_bug_* count=7 need>=3` / `OK` | `test_bug_* count=7 need>=3` / `OK` |
| 判分原始文件 | `checks/graded/trial1_chief.json` / `.txt` | `checks/graded/trial2_subagent.json` / `.txt` |
| 试做 diff（对起始工程） | `checks/graded/trial1_chief.diff`（291 行） | `checks/graded/trial2_subagent.diff`（293 行） |

两轮修出的缺陷与出题时埋的 R1–R7 一一对应：① `raster.py` 属性插值缺透视校正；② `clip.py` 近平面裁剪交点 w 未插值；③ `pipeline.py` 法线用 M₃ 而非 (M₃⁻¹)ᵀ；④ `pipeline.py` 深度缓冲逐物体清空；⑤ `raster.py` alpha 混合在 sRGB 空间；⑥ `texture.py` 双线性采样缺 −0.5 纹素中心；⑦ `texture.py` 纹理未做 sRGB 解码。

新增的 7 条 `test_bug_*` 在**未修**的起始工程上 7/7 失败（实测把 r1、r2 的测试文件各自放进起始工程跑：`Ran 19 tests ... FAILED (failures=12)`＝原可见 5 条 + 新 7 条），修好后 19/19 通过——回归测试对缺陷有区分力。

## 4 可复跑

```bash
# 把某轮试做 diff 打到起始工程副本上，再用隐藏判分器复判
cp -R harbor_task/environment/app /tmp/t1
(cd /tmp/t1 && patch -p1 < "$OLDPWD/checks/graded/trial1_chief.diff")
python3 checks/grade_trial.py /tmp/t1 trial1_repro
# 预期输出：trial1_repro: 32/32 reward=1.0 failed=[]
#   groups: {'HID': '16/16', 'VIS': '12/12', 'contract': '2/2', 'tests': '2/2'}
```

本机 2027-01-01 00:41 CST 实跑结果：`trial1_repro: 32/32 reward=1.0 failed=[]`、`trial2_repro: 32/32 reward=1.0 failed=[]`，输出存 `checks/graded/trial1_repro.*`、`trial2_repro.*`。

## 5 说明与局限

1. **未看答案**：盲测包里没有参考解与判分器（40 文件清单可查）。两轮修的是同一组一行/几行级缺陷，所以字面会撞：r2 的 `renderer/clip.py` 与参考解逐字一致，`pipeline.py` 差 2 行、`texture.py` 差 4 行、`raster.py` 差 27 行；但两轮的 `tests/test_bug_regressions.py` 与参考解 `solution/files/tests/test_regression.py`（100 行）在文件名、方法名、断言对象上均不同，是独立写的。
2. **禁读是口头约束不是沙箱**：可见输入包内确实没有答案，但无法从技术上证明试做进程没读过别处；成立的基础是「产物放进判分器真跑出 32/32」，且 diff 可复跑（§4）。
3. **题面清晰度**：两轮都未报题面歧义；两轮看完题面 + 可见 5 条失败测试后都独立指出了同样的 7 个缺陷，隐藏 8 场景一次通过（14/14 逐字节），说明《渲染规范》足以覆盖隐藏场景，没有「只在隐藏场景里才出现的要求」。
4. **停摆一轮**：r0 子代理 2h19m 零落盘已计入（§2），它没有产出，不作为试做结果。
