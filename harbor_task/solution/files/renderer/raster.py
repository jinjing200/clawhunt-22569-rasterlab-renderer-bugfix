"""光栅化：边函数重心坐标 + 透视校正插值 + 深度测试 + Blinn-Phong 着色 + 线性空间混合。

屏幕顶点是 12 元组：
  (sx, sy, z_ndc, inv_w,  u, v,  nx, ny, nz,  wx, wy, wz)
z_ndc 已映射到 [0, 1]，越小越近。
"""
import math

from . import vec
from .shading import shade


def edge(ax, ay, bx, by, px, py):
    return (bx - ax) * (py - ay) - (by - ay) * (px - ax)


def rasterize(fb, zbuf, width, height, v0, v1, v2, mat, light, eye):
    x0, y0 = v0[0], v0[1]
    x1, y1 = v1[0], v1[1]
    x2, y2 = v2[0], v2[1]
    area = edge(x0, y0, x1, y1, x2, y2)
    if area == 0.0:
        return 0
    minx = max(0, int(math.floor(min(x0, x1, x2))))
    maxx = min(width - 1, int(math.ceil(max(x0, x1, x2))))
    miny = max(0, int(math.floor(min(y0, y1, y2))))
    maxy = min(height - 1, int(math.ceil(max(y0, y1, y2))))
    if minx > maxx or miny > maxy:
        return 0
    p0, p1, p2 = v0[3], v1[3], v2[3]          # 顶点 1/w
    tex = mat["texture"]
    tint = mat["tint"]
    alpha = mat["alpha"]
    shaded = 0
    for py in range(miny, maxy + 1):
        cy = py + 0.5
        for px in range(minx, maxx + 1):
            cx = px + 0.5
            w0 = edge(x1, y1, x2, y2, cx, cy) / area
            if w0 < 0.0:
                continue
            w1 = edge(x2, y2, x0, y0, cx, cy) / area
            if w1 < 0.0:
                continue
            w2 = edge(x0, y0, x1, y1, cx, cy) / area
            if w2 < 0.0:
                continue
            # 透视校正：所有属性先乘 1/w 插值，再除以插值后的 1/w
            iw = w0 * p0 + w1 * p1 + w2 * p2
            if iw <= 0.0:
                continue
            z = (w0 * p0 * v0[2] + w1 * p1 * v1[2] + w2 * p2 * v2[2]) / iw
            idx = py * width + px
            if z >= zbuf[idx]:
                continue
            zbuf[idx] = z
            u = (w0 * p0 * v0[4] + w1 * p1 * v1[4] + w2 * p2 * v2[4]) / iw
            v = (w0 * p0 * v0[5] + w1 * p1 * v1[5] + w2 * p2 * v2[5]) / iw
            nx = (w0 * p0 * v0[6] + w1 * p1 * v1[6] + w2 * p2 * v2[6]) / iw
            ny = (w0 * p0 * v0[7] + w1 * p1 * v1[7] + w2 * p2 * v2[7]) / iw
            nz = (w0 * p0 * v0[8] + w1 * p1 * v1[8] + w2 * p2 * v2[8]) / iw
            wx = (w0 * p0 * v0[9] + w1 * p1 * v1[9] + w2 * p2 * v2[9]) / iw
            wy = (w0 * p0 * v0[10] + w1 * p1 * v1[10] + w2 * p2 * v2[10]) / iw
            wz = (w0 * p0 * v0[11] + w1 * p1 * v1[11] + w2 * p2 * v2[11]) / iw
            if tex is not None:
                t = tex.sample(u, v)
                base = (t[0] * tint[0], t[1] * tint[1], t[2] * tint[2])
            else:
                base = tint
            col = shade(base, (nx, ny, nz), (wx, wy, wz), eye, light,
                        mat["shininess"], mat["specular"])
            if alpha >= 1.0:
                fb[idx] = col
            else:
                old = fb[idx]
                fb[idx] = (old[0] + (col[0] - old[0]) * alpha,
                           old[1] + (col[1] - old[1]) * alpha,
                           old[2] + (col[2] - old[2]) * alpha)
            shaded += 1
    return shaded
