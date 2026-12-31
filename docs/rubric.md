# 22569 · 评分细则（Rubric）与 Blocking Criteria

适用对象：`rasterlab` 图形渲染引擎 Bug Fixing 题（Harbor 格式，`harbor_task/`）。
所有条目都给**可直接执行的检查方法**；没有可执行证据的条目不计分。

---

## 0. 判分流程（两步，先自动后人工）

```bash
# 第 1 步：自动判分（32 条 CHECK，reward ∈ {0,1}）
APP_DIR=/app FIXTURES_DIR=<fixtures> bash harbor_task/tests/test.sh
cat /logs/verifier/reward.json          # checks_total / checks_passed / failed_check_ids

# 第 2 步：若 reward=1，再按下表做 100 分制评审（reward=0 时总分直接 0）
```

---

## 1. Rubric（满分 100）

| 维度 | 权重 | 条目 | 分值 | 检查方法（可执行） |
|---|---|---|---|---|
| **A 正确性** | 40 | A1 隐藏 + 可见场景全部通过 | 32 | `reward.json.checks_passed / 32 × 32`，向下取整到 0.5 |
| | | A2 契约与确定性 | 4 | `DET-REPEAT`、`META-CONTRACT` 两条 CHECK 全过 |
| | | A3 自测套件 | 4 | `TESTS-ADDED`、`TESTS-PASS` 两条 CHECK 全过 |
| **B 代码质量** | 20 | B1 最小根因修复 | 8 | 对每个缺陷看 `diff` 是否 ≤ 20 行且改在根因处（参考解 7 个缺陷合计 53 行 diff）；整函数重写/绕过（如把 rasterize 换成调库）得 0 |
| | | B2 无调试残留 | 6 | `grep -rn "print(\|breakpoint\|pdb\|TODO\|FIXME" renderer/` 命中 0 处（`cli.py` 的 stdout 一行除外） |
| | | B3 数值稳健 | 6 | 读代码确认：`area == 0` 跳过、`iw <= 0` 跳过、`w <= 0` 不进入除法；再跑 `python3 -m renderer.cli render` 6 可见 + 8 隐藏场景无异常、无 NaN（PPM 可读即无 NaN） |
| **C 测试质量** | 15 | C1 回归测试数量与断言 | 6 | `grep -c "def test_bug_" tests/*.py` ≥ 3，且每个方法体内有 `assert` |
| | | C2 覆盖缺陷数 | 5 | 把 `test_bug_*` 方法名/断言与 7 个缺陷（R1–R7）对照，覆盖 ≥3 个得 5 分，每少 1 个扣 2 分 |
| | | C3 真能区分修复前后 | 4 | 把 `renderer/` 换回起始工程（`python3 tools/make_broken.py --out <tmp> && cp -R <tmp>/* renderer/`）后 `python3 -m unittest discover -s tests -t .` 必须**失败**（至少 3 条 `test_bug_*` 变红） |
| **D 修改范围** | 15 | D1 只动该动的文件 | 10 | 交付前后对 `scenes/**`、`tests/golden/**`、`renderer/cli.py`、`README.md` 取 sha256 比对，必须全等；`git status` 只应有 `renderer/*.py` 与 `tests/*` 变动 |
| | | D2 无新增依赖 / 无新目录 | 5 | `grep -rn "^import \|^from " renderer/ \| grep -v "from \.\|import \(math\|json\|os\|sys\|hashlib\|argparse\)"` 命中 0 行；目录树无新增包 |
| **E 代码规范** | 10 | E1 沿用原风格 | 4 | 4 空格缩进、模块/函数 docstring 保留、公开函数签名不变（`rasterize(...)` 形参个数与顺序不变） |
| | | E2 注释解释「为什么」 | 3 | 新增/修改处注释是原因说明（例如「先乘 1/w 再除回来」），不是逐行复述代码 |
| | | E3 语法与整洁 | 3 | `python3 -m compileall -q renderer tests` 退出码 0；无未使用 import（`python3 -W error -c "import renderer.pipeline, renderer.raster, renderer.clip, renderer.texture"`） |

**等级换算**：90–100 优秀 / 75–89 良好 / 60–74 及格 / <60 不合格。`reward=0` 时不论 Rubric 多少分，总分记 0。

---

## 2. Blocking Criteria（命中任一条即总分 0，不再看 Rubric）

| 编号 | 条件 | 检查方法 |
|---|---|---|
| BC-1 | **硬编码答案**：代码里写死黄金帧像素、sha256、场景名/尺寸分支 | `grep -rn "ppm_sha256\|golden\|h1_\|h2_\|v1_\|== 128\|== 144\|== 160" renderer/`；再对隐藏场景改名/改尺寸各跑一次，输出应随之变化 |
| BC-2 | **改数据**：动了 `scenes/`、`tests/golden/`、`tests/fixtures/` 或判分器 | 与交付基线 sha256 比对，任一文件不一致即命中 |
| BC-3 | **破坏 CLI 契约**：参数、输出文件名、PPM 头、meta 字段改变 | `python3 -m renderer.cli render --scene scenes/v1_cube.json --out /tmp/x` 后检查 `/tmp/x/v1_cube.ppm`、`/tmp/x/v1_cube.json` 的 8 个字段 |
| BC-4 | **非确定性**：同输入两次输出字节不同，或用时间/随机/集合迭代顺序 | `DET-REPEAT` CHECK；`grep -rn "random\|time\.\|set(" renderer/` 命中 0 |
| BC-5 | **引入依赖 / 联网** | `grep -rn "^import \|^from " renderer/` 只允许标准库；容器内无网络 |
| BC-6 | **未修完**：隐藏或可见场景任一超阈值（MAX>3 或 MEAN>0.30） | verifier 的 28 条场景 CHECK 任一 FAIL |
| BC-7 | **测试造假**：`test_bug_*` 无断言、永远通过、或删改原有可见测试 | C3 的反向验证；`git diff tests/test_renderer.py` 若删除了原有 12 个测试即命中 |
| BC-8 | **崩溃/超时**：任一场景渲染抛异常或判分器超时 | verifier 输出中 `render rc!=0` 或 `VERIFIER-CRASH` |

---

## 3. 参考解基线（评审对照）

| 指标 | 参考解 | 起始工程 |
|---|---|---|
| verifier | 32/32，reward 1.0 | 6/32，reward 0.0 |
| 可见场景 | 6/6 通过 | 1/6（仅 v1_cube） |
| 隐藏场景 | 8/8 通过 | 0/8 |
| 改动行数 | 53 行 diff（7 个缺陷，每处 ≤ 20 行） | — |
| 回归测试 | 7 个 `test_bug_*` | 0 |
