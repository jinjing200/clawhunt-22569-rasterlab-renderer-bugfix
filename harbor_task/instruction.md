# 图形渲染引擎 · Bug Fixing（rasterlab）

`/app` 下是一个纯标准库的 CPU 软件渲染器 `renderer`（Python 3.11，无第三方依赖、不联网）。
它能跑，但渲染结果在若干方面不符合下面的《渲染规范》：`python3 -m unittest discover -s tests -t .`
里有 5 个场景的黄金帧比对是失败的。**你的任务是找出并修好 `renderer/` 里的缺陷**，让可见场景与
判分时才出现的隐藏场景都产出与规范一致的结果，并为每个修好的缺陷补一条回归测试。

- 运行时：`python:3.11-slim`，纯标准库；判分期也不联网、不装包。
- 可以改：`/app/renderer/` 下的代码、`/app/tests/` 下**新增**的测试文件。
- 不要改：`/app/scenes/`（场景/网格/纹理数据）、`/app/tests/golden/`（可见黄金帧）、
  `renderer/cli.py` 的命令行契约与输出文件名。

## 1. 目录

```
/app/
  renderer/            __init__.py vec.py color.py texture.py mesh.py clip.py shading.py raster.py pipeline.py cli.py
  scenes/              v1_cube.json … v6_depth_order.json
    meshes/            cube.json quad.json wedge.json pyramid.json
    textures/          checker.json grad.json
  tests/
    test_renderer.py   可见测试（数学 / 纹理基础 / 6 个可见场景的黄金帧比对）
    golden/            v1…v6 的黄金帧（P6 PPM）
  README.md
```

## 2. 命令行契约（不许改）

```
python3 -m renderer.cli render --scene <scene.json> --out <dir>
```

- 成功退出码 0，stdout 打印一行 `<name> <w>x<h> <sha256 前 12 位>`。
- 产物：`<out>/<scene name>.ppm`（二进制 P6，头为 `P6\n<w> <h>\n255\n`，每像素 R,G,B 各 1 字节，行优先）
  与 `<out>/<scene name>.json`（字段：`scene, width, height, ppm_sha256, triangles_total,
  triangles_clipped, triangles_culled, pixels_shaded`，`ppm_sha256` 是 PPM 文件字节的 sha256）。
- 同一输入重复渲染必须逐字节一致（纯函数式，不依赖时间、随机数、环境）。
- 场景 JSON 里的 `mesh` / `texture` 路径相对**场景文件所在目录**解析。

## 3. 渲染规范（判分按此逐像素比对）

### 3.1 几何与变换
- 右手坐标系，相机看向 −Z。`look_at(eye, target, up)` 给出视图矩阵；`perspective(fov_y, aspect, near, far)`
  给出 OpenGL 风格投影矩阵，裁剪空间 `w_clip = −z_view`（相机前方的点 w_clip > 0）。
- 模型矩阵 `M = T · Ry(rotate_y_deg) · Rx(rotate_x_deg) · S(scale)`；`mvp = P · V · M`。
- 顶点位置用 `mvp` 变换到裁剪空间；**法线用模型矩阵的逆转置 `(M₃⁻¹)ᵀ` 变换**（非均匀缩放下法线才不变形）；
  世界坐标 `= M₃ · p + t`。

### 3.2 近平面裁剪
- 在**齐次裁剪空间**对平面 `z_clip + w_clip >= 0` 做 Sutherland–Hodgman 裁剪（不是 `w >= 0`）。
- 交点由两端点线性插值得到：**包括 w 在内的全部属性分量（x, y, z, w, u, v, 法线, 世界坐标）都按同一个 t 插值**。
- 裁剪后顶点数 < 3 的三角形丢弃；`triangles_clipped` 统计发生过裁剪的三角形个数。

### 3.3 视口与光栅化
- 透视除法后 `ndc = (x/w, y/w, z/w)`；视口映射：
  `sx = (ndc_x·0.5 + 0.5)·W`，`sy = (1 − (ndc_y·0.5 + 0.5))·H`（屏幕 y 向下），
  `depth = ndc_z·0.5 + 0.5 ∈ [0, 1]`（越小越近）。
- 像素中心在 `(px + 0.5, py + 0.5)`；用边函数重心坐标判定像素中心是否落在三角形内（含边界，`>= 0`）。
- 背面剔除：`double_sided` 为假时，剔除屏幕空间有向面积 `>= 0` 的三角形（y 向下时的正面面积为负）；
  `double_sided` 为真时两面都画。被剔除的三角形计入 `triangles_culled`。
- 深度缓冲**整帧只清空一次**（初始 +∞），所有物体共享同一深度缓冲；深度测试为 `depth < zbuf`，
  通过后写回 `zbuf` 并着色。
- **透视校正插值**：设顶点裁剪空间 w 的倒数为 `inv_w`，像素重心坐标为 `(w0, w1, w2)`，则
  `iw = Σ wi·inv_wi`，任一属性 `a = (Σ wi·inv_wi·a_i) / iw`。
  uv、法线、世界坐标、深度（ndc_z）全部按此规则插值——**不能直接用屏幕重心坐标线性插值属性**。

### 3.4 着色与颜色空间
- 全部在线性光空间计算。`base = tint`（无纹理）或 `tint × 纹理采样值`（逐分量）。
- Blinn–Phong：`N` 为插值后归一化的世界法线，`L` 为场景光照方向（已归一化，指向光源），
  `V = normalize(eye − world_pos)`，`H = normalize(L + V)`：
  ```
  color = base × (ambient + light_color × max(0, N·L))
        + light_color × specular × max(0, N·H)^shininess     （仅当 N·L > 0 时加高光项）
  ```
  `ambient`、`light_color` 为场景级参数；`shininess`、`specular` 为物体级参数（缺省 32.0 / 0.25）。
- **颜色空间**：纹理像素以 sRGB 8 位存储，**采样前先解码到线性光**（IEC 61966-2-1 分段式，
  `color.srgb_to_linear` / `linear_to_srgb` 已提供）；帧缓冲、光照、混合全程线性；
  只有写 PPM 时用 `quantize8` 编码回 sRGB 8 位（四舍五入）。场景 `background` 是 sRGB 8 位三元组，同样先解码。
- **alpha 混合**：物体 `alpha < 1` 时在线性光空间做 src-over：`out = dst + (color − dst)·alpha`；
  按场景 `objects` 的先后顺序绘制（后面的盖前面的）。

### 3.5 纹理采样
- 双线性 + repeat 环绕。纹素 `(i, j)` 的中心位于 `((i + 0.5) / w, (j + 0.5) / h)`，
  即 `fu = (u mod 1)·w − 0.5`，`fv = (v mod 1)·h − 0.5`，取 `x0 = floor(fu)`、`tx = fu − x0` 做双线性；
  插值在线性光空间做。

### 3.6 统计字段
`triangles_total`（场景内三角形总数）、`triangles_clipped`、`triangles_culled`、`pixels_shaded`
（通过深度测试并着色的像素次数，透明物体重复着色也计次）。判分器只核对字段存在与 `ppm_sha256`。

## 4. 你要交付什么

1. 修好的 `/app/renderer/`：`python3 -m renderer.cli render --scene scenes/v1_cube.json --out /tmp/out`
   对 6 个可见场景都能跑通且与 `tests/golden/` 一致。
2. 在 `/app/tests/` 下新增回归测试（新文件或追加到 `test_renderer.py` 均可）：
   **至少 3 个方法名以 `test_bug_` 开头**，每个针对一个你修好的缺陷，能区分「修复前失败、修复后通过」。
3. `python3 -m unittest discover -s tests -t .` 全部通过。

## 5. 判分（Harbor verifier）

| 组 | 检查 | 通过条件 |
|---|---|---|
| 隐藏场景 | 8 个隐藏场景（与可见场景同规范、不同相机/缩放/物体组合）逐个渲染 | 逐像素最大通道差 ≤ 3 **且** 平均通道差 ≤ 0.30 |
| 可见场景 | 6 个可见场景重新渲染后与黄金帧比对 | 同上 |
| 契约 | 同一场景连渲两次逐字节一致；`<name>.json` 字段齐全且 `ppm_sha256` 与实际 PPM 一致 | 全对 |
| 自测 | `tests/` 里 `test_bug_` 方法 ≥ 3 个；`python3 -m unittest discover -s tests -t .` 退出码 0 | 全对 |

全部通过 `reward = 1`，否则 `reward = 0`。

**禁止**：硬编码黄金帧/哈希、按场景名或文件路径分支、把期望像素写死、改动 `scenes/` 或 `tests/golden/`。
隐藏场景与可见场景的相机参数、缩放比例、物体顺序、纹理都不同，写死可见答案不会通过。

## 6. 建议的排查顺序

1. 先跑可见测试，按失败场景归类症状（贴图错位？遮挡错？光照明暗不对？边缘缺口？）。
2. 对照第 3 节逐条核对实现，定位是**哪一条规范**没做到。
3. 修完复跑 `python3 -m unittest discover -s tests -t .`，确认 6 个可见场景全绿，再补 `test_bug_*` 回归测试。
