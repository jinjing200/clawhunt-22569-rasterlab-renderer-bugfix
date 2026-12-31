# -*- coding: utf-8 -*-
"""比较两张 PPM：输出最大通道差、平均绝对差、差异像素数。"""
import sys
from ppm2png import read_ppm


def compare(a, b):
    w1, h1, p1 = read_ppm(a)
    w2, h2, p2 = read_ppm(b)
    if (w1, h1) != (w2, h2):
        return {"size_mismatch": True}
    n = w1 * h1
    mx = 0
    tot = 0
    ndiff = 0
    for i in range(0, n * 3, 3):
        d = max(abs(p1[i] - p2[i]), abs(p1[i + 1] - p2[i + 1]), abs(p1[i + 2] - p2[i + 2]))
        tot += d
        if d > mx:
            mx = d
        if d > 0:
            ndiff += 1
    return {"max": mx, "mean": tot / float(n), "ndiff": ndiff, "npix": n}


if __name__ == "__main__":
    print(compare(sys.argv[1], sys.argv[2]))
