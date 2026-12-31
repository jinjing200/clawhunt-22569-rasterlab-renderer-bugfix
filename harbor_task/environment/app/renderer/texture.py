"""纹理：像素以 8 位存储，双线性采样 + repeat 环绕。"""
import math



class Texture(object):
    def __init__(self, width, height, pixels):
        self.width = int(width)
        self.height = int(height)
        self.linear = []
        for (r, g, b) in pixels:
            self.linear.append((r / 255.0, g / 255.0, b / 255.0))

    def texel(self, x, y):
        return self.linear[(y % self.height) * self.width + (x % self.width)]

    def sample(self, u, v):
        """双线性采样（repeat 环绕）。"""
        w, h = self.width, self.height
        fu = (u % 1.0) * w
        fv = (v % 1.0) * h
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
