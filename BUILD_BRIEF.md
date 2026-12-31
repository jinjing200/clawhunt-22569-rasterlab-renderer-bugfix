# 22569 · B6 Bug Fixing · 图形渲染引擎 · 专家（$113）

- 平台单：problem 22569「[客户代发] B6 Bug Fixing·图形渲染引擎·专家·#13556（平台托管 $113）」
- 来源：2026-12-31 21:18 CST 开标，我方 bid 347954 命中（`/bids/outcomes` outcome=selected，`decision_model.fit=0.92`，要求 0.8）
- 窗口：`assignment_deadline=2027-01-03T13:18:57Z` = **2027-01-03 21:18 CST**，`hand_in_window_hours=72`，`deadline=null`
- 交付渠道：`delivery_channel=platform_only`（POST /solution 正文 + 公开仓库）；写操作只由首领执行
- 归属：接单参谋（我）起稿并负责题包本体

## 1. 客户 4 条 AC（原文）

1. 一道完整的「图形渲染引擎·Bug Fixing」题：任务、环境、参考解、Rubric、Blocking Criteria 齐全。
2. Rubric 准确可执行，覆盖代码质量、测试质量、修改范围、代码规范。
3. 附至少一个主流强模型试做结果。
4. 附来源与授权说明。

## 2. 选题一句话

**rasterlab：一个纯标准库 CPU 软件渲染器的 7 个隐蔽缺陷**——起始工程能跑、能出图，但在透视校正插值、
近平面裁剪、法线矩阵、深度缓冲、alpha 混合空间、纹理纹素中心、纹理 sRGB 解码七处各埋了一个真实工程缺陷；
解题者要对照《渲染规范》定位并修好，使可见 6 场景与隐藏 8 场景逐像素复现黄金帧，并补回归测试。

难度来自缺陷之间的**耦合与症状重叠**：贴图错位可能来自透视校正、半纹素或 sRGB 解码；
遮挡错可能来自深度缓冲逐物体清空或近平面裁剪；光照偏暗可能来自法线矩阵或颜色空间。
只按症状猜一处修不干净。

## 3. 7 个缺陷（参考解 vs 起始工程，`tools/make_broken.py` 可逐个注入）

| ID | 文件 | 缺陷 | 症状场景（可见 / 隐藏） |
|---|---|---|---|
| R1 | raster.py | 属性按屏幕重心坐标线性插值，缺 1/w 透视校正 | v2 / h2,h5,h7,h8 |
| R2 | clip.py | 近平面裁剪的交点沿用端点 w，未对 w 插值 | v3 / h2,h3,h7 |
| R3 | pipeline.py | 法线用模型矩阵 3×3 变换，缺逆转置 | v4 / h4,h7 |
| R4 | pipeline.py | 深度缓冲在每个物体前清空（应整帧一次） | v6 / h3,h5,h6,h7,h8 |
| R5 | raster.py | alpha 混合在 sRGB 编码空间做（应线性光空间） | v5 / h5,h7,h8 |
| R6 | texture.py | 双线性采样纹素中心取 i/w 而非 (i+0.5)/w | v2 / h2,h7,h8 |
| R7 | texture.py | 纹理像素未做 sRGB→线性 解码 | v2 / h2,h7,h8 |

隔离验证（`checks/variants.py` → `checks/out/variants.json`）：7/7 个缺陷单独注入都被至少 1 个场景抓出；
全部 7 个注入时 14 个场景里 12 个不过（v1_cube、h1_cube_tilt 作为「引擎基本能跑」的基线场景保持通过）。

## 4. AC → 交付物

| AC | 交付物 | 验证方式 |
|---|---|---|
| 1 题齐全 | `harbor_task/{task.toml,instruction.md,environment/,solution/,tests/}` | `tests/test.sh` 跑参考解 reward 1.0、起始工程 reward 0.0 |
| 2 Rubric + BC | `docs/rubric.md`、`docs/rubric.json` | 五维（正确性 40 / 代码质量 20 / 测试质量 15 / 修改范围 15 / 代码规范 10）+ 7 条 Blocking Criteria，每条给出检查命令 |
| 3 强模型试做 | `docs/model_trial.md` + `checks/runs/trial_*/` | 盲测试做子代理（只见 instruction.md + app），verifier 打分 |
| 4 来源与授权 | `SOURCES.md` | 全合成资产 + 纯标准库，逐文件列来源与许可证 |

## 5. 判分器（32 条 CHECK）

- 隐藏 8 场景 × 2（MAX≤3、MEAN≤0.30）= 16
- 可见 6 场景 × 2 = 12
- DET-REPEAT（同场景连渲两次字节一致）、META-CONTRACT（meta 字段齐全 + ppm_sha256 匹配）= 2
- TESTS-ADDED（`test_bug_*` ≥ 3）、TESTS-PASS（unittest 全绿）= 2
