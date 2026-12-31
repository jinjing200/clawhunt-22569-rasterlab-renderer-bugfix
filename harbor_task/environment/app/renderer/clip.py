"""裁剪：在齐次裁剪空间对近平面（z_clip + w_clip >= 0）做 Sutherland-Hodgman 裁剪。

顶点是 12 元组：
  (x, y, z, w,  u, v,  nx, ny, nz,  wx, wy, wz)
后 8 项（uv / 世界法线 / 世界坐标）是随顶点线性插值的属性。
"""


def _lerp_vertex(a, b, t):
    out = list(a[i] + (b[i] - a[i]) * t for i in range(len(a)))
    out[3] = a[3]
    return tuple(out)


def clip_near(poly):
    """poly: 裁剪空间顶点列表（三角形或多边形）。返回裁剪后的多边形（可能为空）。"""
    out = []
    n = len(poly)
    if n == 0:
        return out
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        da = a[2] + a[3]
        db = b[2] + b[3]
        ina = da >= 0.0
        inb = db >= 0.0
        if ina:
            out.append(a)
        if ina != inb:
            t = da / (da - db)
            out.append(_lerp_vertex(a, b, t))
    return out
