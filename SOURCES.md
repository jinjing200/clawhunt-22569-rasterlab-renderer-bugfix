# 来源与授权说明（problem 22569）

## 1. 一句话

本单交付的题包（rasterlab）**全部内容为本次原创的合成资产**：代码、网格、纹理、场景、黄金帧均由本团队
用 `tools/gen_scenes.py` 与 `checks/make_golden.py` 从零生成，不含任何第三方代码、素材或真实生产数据。

## 2. 逐项来源

| 交付物 | 来源 | 许可证 / 授权 |
|---|---|---|
| `harbor_task/environment/app/renderer/*.py` | 本次原创（纯标准库，无第三方依赖） | 随本单交付，授权客户用于 AI 模型训练与评测，允许改写加工 |
| `harbor_task/solution/files/renderer/*.py` | 同上（修复后的参考实现） | 同上 |
| `harbor_task/solution/files/tests/test_regression.py` | 本次原创 | 同上 |
| `harbor_task/environment/app/scenes/{meshes,textures}` | 由 `tools/gen_scenes.py` 程序化生成的合成网格/纹理（立方体、四边形、楔形、棱锥；8×8 棋盘、4×4 渐变） | 同上 |
| `harbor_task/environment/app/scenes/v*.json`、`tests/fixtures/hidden/scenes/h*.json` | 本次原创的场景参数（相机/光照/变换） | 同上 |
| `harbor_task/tests/fixtures/golden/**.ppm`、`environment/app/tests/golden/*.ppm` | 由参考解渲染生成（`checks/make_golden.py`） | 同上 |
| `harbor_task/tests/test_outputs.py`、`test.sh` | 本次原创的判分器 | 同上 |
| `docs/rubric.md`、`docs/rubric.json` | 本次原创 | 同上 |
| `instruction.md` | 本次原创的任务说明（《渲染规范》为公开的图形学通行定义：OpenGL 风格透视/视口/深度、Sutherland–Hodgman 裁剪、Blinn–Phong、IEC 61966-2-1 sRGB 传输函数） | 同上 |

## 3. 合规声明

- **无真实生产数据、无个人隐私、无有效凭证**：全部场景为几何体与程序化纹理，不含任何业务数据。
- **无第三方素材**：没有下载、购买或引用任何开源仓库、图片、模型文件；`renderer` 仅用 Python 标准库
  （`math/json/os/sys/hashlib/argparse/subprocess/tempfile/unittest`）。
- **可追溯**：每个资产都可由仓库内脚本复现——
  `python3 tools/gen_scenes.py visible harbor_task/environment/app`、
  `python3 tools/gen_scenes.py hidden harbor_task/tests/fixtures/hidden`、
  `python3 checks/make_golden.py`。
- **授权范围**：交付物授权客户用于 AI 模型训练与评测，并允许改写、二次加工与再分发；无附加限制。
- 公开仓库只放合成样例，不含任何客户数据或平台凭据。
