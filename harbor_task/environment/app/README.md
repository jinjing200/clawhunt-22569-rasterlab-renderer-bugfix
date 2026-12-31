# rasterlab

纯标准库的 CPU 软件渲染器：场景 JSON → 线性光帧缓冲 → 8 位 sRGB PPM。

```
python3 -m renderer.cli render --scene scenes/v1_cube.json --out /tmp/out
python3 -m unittest discover -s tests -t .
```

- `renderer/vec.py`      向量与 4x4 矩阵（行主序）、透视 / look_at / 法线矩阵
- `renderer/mesh.py`     网格与纹理加载
- `renderer/texture.py`  纹理（sRGB 8 位像素）+ 双线性采样
- `renderer/color.py`    sRGB ↔ 线性 传输函数、8 位量化
- `renderer/clip.py`     齐次裁剪空间近平面裁剪
- `renderer/shading.py`  Blinn-Phong 着色
- `renderer/raster.py`   光栅化（边函数、插值、深度测试、混合）
- `renderer/pipeline.py` 场景 → 帧缓冲 → PPM + 统计 JSON
- `renderer/cli.py`      命令行入口

渲染规范见任务说明 `instruction.md`（判分按规范逐像素比对）。
