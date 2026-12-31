# -*- coding: utf-8 -*-
"""把参考实现（solution/files）按缺陷清单打补丁，生成/校验起始工程（environment/app）。

用法：
  python3 tools/make_broken.py                 # 全部 7 个缺陷 → 写入 environment/app/renderer
  python3 tools/make_broken.py R1 R4           # 只注入列出的缺陷（写到 --out）
  python3 tools/make_broken.py --out /tmp/x R2 # 指定输出目录
"""
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXED = os.path.join(ROOT, "harbor_task", "solution", "files", "renderer")

AFFINE_BLOCK = """            z = w0 * v0[2] + w1 * v1[2] + w2 * v2[2]
"""
ATTRS = [("u", 4), ("v", 5), ("nx", 6), ("ny", 7), ("nz", 8), ("wx", 9), ("wy", 10), ("wz", 11)]


def r1(src):
    src = src.replace(
        "            # 透视校正：所有属性先乘 1/w 插值，再除以插值后的 1/w\n"
        "            iw = w0 * p0 + w1 * p1 + w2 * p2\n"
        "            if iw <= 0.0:\n"
        "                continue\n"
        "            z = (w0 * p0 * v0[2] + w1 * p1 * v1[2] + w2 * p2 * v2[2]) / iw\n",
        AFFINE_BLOCK)
    for name, i in ATTRS:
        src = src.replace(
            "            %s = (w0 * p0 * v0[%d] + w1 * p1 * v1[%d] + w2 * p2 * v2[%d]) / iw\n" % (name, i, i, i),
            "            %s = w0 * v0[%d] + w1 * v1[%d] + w2 * v2[%d]\n" % (name, i, i, i))
    src = src.replace("    p0, p1, p2 = v0[3], v1[3], v2[3]          # 顶点 1/w\n", "")
    return src


def r2(src):
    return src.replace(
        "def _lerp_vertex(a, b, t):\n"
        "    return tuple(a[i] + (b[i] - a[i]) * t for i in range(len(a)))\n",
        "def _lerp_vertex(a, b, t):\n"
        "    out = list(a[i] + (b[i] - a[i]) * t for i in range(len(a)))\n"
        "    out[3] = a[3]\n"
        "    return tuple(out)\n")


def r3(src):
    return src.replace("        nmat = vec.m3_inverse_transpose(m3)\n", "        nmat = m3\n")


def r4(src):
    src = src.replace("    zbuf = [1e30] * (width * height)\n", "")
    return src.replace("        mesh = load_mesh(resolve(base_dir, obj[\"mesh\"]))\n",
                       "        zbuf = [1e30] * (width * height)\n"
                       "        mesh = load_mesh(resolve(base_dir, obj[\"mesh\"]))\n")


def r5(src):
    old = ("            if alpha >= 1.0:\n"
           "                fb[idx] = col\n"
           "            else:\n"
           "                old = fb[idx]\n"
           "                fb[idx] = (old[0] + (col[0] - old[0]) * alpha,\n"
           "                           old[1] + (col[1] - old[1]) * alpha,\n"
           "                           old[2] + (col[2] - old[2]) * alpha)\n")
    new = ("            if alpha >= 1.0:\n"
           "                fb[idx] = col\n"
           "            else:\n"
           "                old = fb[idx]\n"
           "                dst = (linear_to_srgb(old[0]), linear_to_srgb(old[1]), linear_to_srgb(old[2]))\n"
           "                src = (linear_to_srgb(col[0]), linear_to_srgb(col[1]), linear_to_srgb(col[2]))\n"
           "                fb[idx] = (srgb_to_linear(dst[0] + (src[0] - dst[0]) * alpha),\n"
           "                           srgb_to_linear(dst[1] + (src[1] - dst[1]) * alpha),\n"
           "                           srgb_to_linear(dst[2] + (src[2] - dst[2]) * alpha))\n")
    src = src.replace(old, new)
    src = src.replace("from .shading import shade\n",
                      "from .color import linear_to_srgb, srgb_to_linear\nfrom .shading import shade\n")
    return src


def r6(src):
    src = src.replace("        fu = (u % 1.0) * w - 0.5\n        fv = (v % 1.0) * h - 0.5\n",
                      "        fu = (u % 1.0) * w\n        fv = (v % 1.0) * h\n")
    return src.replace('        """双线性采样。纹素 (i, j) 的中心位于 ((i + 0.5) / w, (j + 0.5) / h)。"""\n',
                       '        """双线性采样（repeat 环绕）。"""\n')


def r7(src):
    src = src.replace('"""纹理：像素以 sRGB 8 位存储，采样时解码到线性光，双线性 + repeat 环绕。"""',
                      '"""纹理：像素以 8 位存储，双线性采样 + repeat 环绕。"""')
    src = src.replace("            self.linear.append((srgb_to_linear(r / 255.0),\n"
                      "                                srgb_to_linear(g / 255.0),\n"
                      "                                srgb_to_linear(b / 255.0)))\n",
                      "            self.linear.append((r / 255.0, g / 255.0, b / 255.0))\n")
    return src.replace("from .color import srgb_to_linear\n", "")


BUGS = {
    "R1": ("raster.py", r1, "属性按屏幕重心坐标线性插值，缺透视校正（1/w）"),
    "R2": ("clip.py", r2, "近平面裁剪生成的交点沿用端点 w，未对 w 插值"),
    "R3": ("pipeline.py", r3, "法线用模型矩阵 3x3 变换，缺逆转置"),
    "R4": ("pipeline.py", r4, "深度缓冲在每个物体前被清空（应整帧一次）"),
    "R5": ("raster.py", r5, "alpha 混合在 sRGB 编码空间做（应在线性光空间）"),
    "R6": ("texture.py", r6, "双线性采样纹素中心取 i/w 而非 (i+0.5)/w"),
    "R7": ("texture.py", r7, "纹理像素未做 sRGB→线性 解码"),
}


def build(bugs, out_dir):
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    for fn in os.listdir(FIXED):
        if fn.endswith(".py"):
            shutil.copy(os.path.join(FIXED, fn), os.path.join(out_dir, fn))
    for b in bugs:
        fn, fn_patch, _desc = BUGS[b]
        p = os.path.join(out_dir, fn)
        src = open(p, encoding="utf-8").read()
        new = fn_patch(src)
        if new == src:
            raise SystemExit("patch %s did not apply" % b)
        open(p, "w", encoding="utf-8").write(new)
    return out_dir


def main():
    args = sys.argv[1:]
    out_dir = os.path.join(ROOT, "harbor_task", "environment", "app", "renderer")
    bugs = []
    i = 0
    while i < len(args):
        if args[i] == "--out":
            out_dir = args[i + 1]
            i += 2
        else:
            bugs.append(args[i])
            i += 1
    if not bugs:
        bugs = list(BUGS)
    build(bugs, out_dir)
    print("built %s with %s" % (out_dir, ",".join(bugs)))


if __name__ == "__main__":
    main()
