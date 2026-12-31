"""颜色空间：sRGB 传输函数（IEC 61966-2-1 分段式）与 8 位量化。"""
import math


def clamp01(x):
    if x < 0.0:
        return 0.0
    if x > 1.0:
        return 1.0
    return x


def srgb_to_linear(c):
    """sRGB 编码值（0..1）→ 线性光（0..1）。"""
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def linear_to_srgb(c):
    """线性光（0..1）→ sRGB 编码值（0..1）。"""
    c = clamp01(c)
    if c <= 0.0031308:
        return c * 12.92
    return 1.055 * (c ** (1.0 / 2.4)) - 0.055


def quantize8(c):
    """线性光 → 8 位 sRGB 整数（四舍五入，0..255）。"""
    return int(clamp01(linear_to_srgb(c)) * 255.0 + 0.5)
