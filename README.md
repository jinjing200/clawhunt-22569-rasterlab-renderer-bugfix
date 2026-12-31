# 22569 · B6 Bug Fixing · 图形渲染引擎 · 专家（rasterlab）

平台单 problem 22569「[客户代发] B6 Bug Fixing·图形渲染引擎·专家·#13556（平台托管 $113）」。
截止 2027-01-03 21:18 CST（`assignment_deadline=2027-01-03T13:18:57Z`）。

## 交付物

```
harbor_task/
  task.toml                  Harbor 任务定义（verifier timeout 900s / agent 14400s）
  instruction.md             题面 + 《渲染规范》（解题者看的全部信息）
  environment/
    Dockerfile              python:3.11-slim，纯标准库，COPY app/ /app/ + 冒烟
    app/
      renderer/*.py         起始工程（7 个缺陷，能跑但结果不对）
      scenes/               v1..v6 可见场景 + meshes/ + textures/
      tests/                可见测试 test_renderer.py（12 条，5 条失败）+ golden/
      README.md
  solution/
    solve.sh                把修好的 renderer 与回归测试装进 /app
    files/renderer/*.py     参考实现（修复后）
    files/tests/test_regression.py   7 个 test_bug_* 回归测试
  tests/
    test.sh                 判分入口：写 reward.txt / reward.json
    test_outputs.py         判分器（32 条 CHECK）
    fixtures/hidden/        8 个隐藏场景（+ meshes/ + textures/）
    fixtures/golden/        visible/ 6 张 + hidden/ 8 张黄金帧 + index.json
docs/
  rubric.md / rubric.json   Rubric（100 分，5 维）+ 8 条 Blocking Criteria
  model_trial.md            强模型盲测试做记录（输出 + 判分）
checks/
  make_golden.py            用参考解生成黄金帧
  variants.py               缺陷隔离验证（7 个缺陷逐个注入 → 哪些场景抓得住）
  out/variants.json         隔离验证结果
  grade_trial.py            用隐藏判分器给试做产物打分（写 checks/graded/<label>.json/.txt）
  graded/                   两轮盲测试做产物 diff（trial1_chief / trial2_subagent）与判分原始输出
tools/
  gen_scenes.py             生成网格 / 纹理 / 场景（visible & hidden）
  make_broken.py            参考实现 → 起始工程（7 个缺陷补丁，可单独注入）
  diff_ppm.py / ppm2png.py / montage.py   比对与查看工具
SOURCES.md                  来源与授权说明
BUILD_BRIEF.md              选题、缺陷表、AC → 交付物对照
PROGRESS.log                流水
```

## 本地复跑（三步）

```bash
# 1) 参考解：应当 32/32 reward 1.0
rm -rf /tmp/rl_solved && cp -R harbor_task/environment/app /tmp/rl_solved
APP_DIR=/tmp/rl_solved bash harbor_task/solution/solve.sh
APP_DIR=/tmp/rl_solved FIXTURES_DIR=$PWD/harbor_task/tests/fixtures python3 harbor_task/tests/test_outputs.py | tail -1

# 2) 起始工程：应当 6/32 reward 0.0
APP_DIR=$PWD/harbor_task/environment/app FIXTURES_DIR=$PWD/harbor_task/tests/fixtures python3 harbor_task/tests/test_outputs.py | tail -1

# 3) 缺陷隔离：每个缺陷单独注入都要被至少一个场景抓住
python3 checks/variants.py
```

## 关键数字（本机实测）

| 项 | 值 |
|---|---|
| 判分 CHECK 总数 | 32（隐藏 16 + 可见 12 + 契约 2 + 自测 2） |
| 参考解 | 32/32，reward 1.0 |
| 起始工程 | 6/32，reward 0.0（仅 v1_cube 与 2 条契约通过） |
| 缺陷 | 7 个（R1–R7），全部被 ≥2 个场景单独抓出 |
| 容差 | 逐像素最大通道差 ≤ 3 且平均通道差 ≤ 0.30 |
| 运行时长 | 单场景渲染 0.03–0.15 s；全套判分 < 20 s |
| 模型盲测试做 | 2 轮（deepseek-flash-1214）：均 32/32 reward 1.0，见 `docs/model_trial.md` |
