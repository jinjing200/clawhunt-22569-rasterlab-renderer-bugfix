"""逐像素着色：Blinn-Phong，全部在线性光空间计算。"""
from . import vec


def shade(base, normal, world_pos, eye, light, shininess, specular):
    """返回线性光 RGB（未做 alpha 混合）。"""
    n = vec.v3_norm(normal)
    ldir = light["direction"]
    vdir = vec.v3_norm(vec.v3_sub(eye, world_pos))
    ndl = vec.v3_dot(n, ldir)
    if ndl < 0.0:
        ndl = 0.0
    half = vec.v3_norm(vec.v3_add(ldir, vdir))
    ndh = vec.v3_dot(n, half)
    spec = 0.0
    if ndl > 0.0 and ndh > 0.0:
        spec = (ndh ** shininess) * specular
    amb = light["ambient"]
    lc = light["color"]
    return (base[0] * (amb[0] + lc[0] * ndl) + lc[0] * spec,
            base[1] * (amb[1] + lc[1] * ndl) + lc[1] * spec,
            base[2] * (amb[2] + lc[2] * ndl) + lc[2] * spec)
