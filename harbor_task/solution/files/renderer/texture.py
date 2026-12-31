"""纹理：像素以 sRGB 8 位存储，采样时解码到线性光，双线性 + repeat 环绕。"""
import math

from .color import srgb_to_linear


class Texture(object):
    def __init__(self, width, height, pixels):
        self.width = int(width)
        self.height = int(height)
        self.linear = []
        for (r, g, b) in pixels:
            self.linear.append((srgb_to_linear(r / 255.0),
                                srgb_to_linear(g / 255.0),
                                srgb_to_linear(b / 255.0)))

    def texel(self, x, y):
        return self.linear[(y % self.height) * self.width + (x % self.width)]

    def sample(self, u, v):
        """双线性采样。纹素 (i, j) 的中心位于 ((i + 0.5) / w, (j + 0.5) / h)。"""
        w, h = self.width, self.height
        fu = (u % 1.0) * w - 0.5
        fv = (v % 1.0) * h - 0.5
        x0 = int(math.floor(fu))
        y0 = int(math.floor(fv))
        tx = fu - x0
        ty = fv - y0
        c00 = self.texel(x0, y0)
        c10 = self.texel(x0 + 1, y0)
        c01 = self.texel(x0, y0 + 1)
        c11 = self.texel(x0 + 1, y0 + 1)
        out = []
        for i in range(3):
            top = c00[i] + (c10[i] - c00[i]) * tx
            bot = c01[i] + (c11[i] - c01[i]) * tx
            out.append(top + (bot - top) * ty)
        return (out[0], out[1], out[2])
