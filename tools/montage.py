# -*- coding: utf-8 -*-
"""把多张 PPM 拼成一张 PNG 网格（2 列），用于人工查看。"""
import sys
from ppm2png import read_ppm, write_png

paths = sys.argv[2:]
imgs = [read_ppm(p) for p in paths]
cols = 2
rows = (len(imgs) + cols - 1) // cols
cw = max(i[0] for i in imgs)
ch = max(i[1] for i in imgs)
W, H = cw * cols, ch * rows
buf = bytearray(b"\x10" * (W * H * 3))
for k, (w, h, px) in enumerate(imgs):
    ox = (k % cols) * cw
    oy = (k // cols) * ch
    for y in range(h):
        dst = ((oy + y) * W + ox) * 3
        buf[dst:dst + w * 3] = px[y * w * 3:(y + 1) * w * 3]
write_png(sys.argv[1], W, H, bytes(buf))
print("montage", W, H, sys.argv[1])
