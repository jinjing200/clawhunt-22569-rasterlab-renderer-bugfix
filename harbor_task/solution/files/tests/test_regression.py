# -*- coding: utf-8 -*-
"""参考解补的回归测试：每个修好的缺陷一条，修复前失败、修复后通过。"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
GOLDEN = os.path.join(APP, "tests", "golden")
sys.path.insert(0, APP)

from renderer import color, texture  # noqa: E402

MAX_TOL = 3
MEAN_TOL = 0.30


def _read_ppm(path):
    d = open(path, "rb").read()
    i = 2
    vals = []
    while len(vals) < 3:
        while d[i:i + 1].isspace():
            i += 1
        j = i
        while not d[j:j + 1].isspace():
            j += 1
        vals.append(int(d[i:j]))
        i = j
    i += 1
    w, h, _mx = vals
    return w, h, d[i:i + w * h * 3]


def _diff(a, b):
    w1, h1, p1 = _read_ppm(a)
    w2, h2, p2 = _read_ppm(b)
    if (w1, h1) != (w2, h2):
        return 255, 255.0
    mx = 0
    tot = 0
    n = w1 * h1
    for i in range(0, n * 3, 3):
        m = max(abs(p1[i] - p2[i]), abs(p1[i + 1] - p2[i + 1]), abs(p1[i + 2] - p2[i + 2]))
        tot += m
        if m > mx:
            mx = m
    return mx, tot / float(n)


class RegressionTests(unittest.TestCase):
    def _scene_ok(self, name):
        out = tempfile.mkdtemp(prefix="rl_reg_")
        scene = os.path.join(APP, "scenes", name + ".json")
        r = subprocess.run([sys.executable, "-m", "renderer.cli", "render", "--scene", scene, "--out", out],
                           cwd=APP, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-300:])
        mx, mean = _diff(os.path.join(out, name + ".ppm"), os.path.join(GOLDEN, name + ".ppm"))
        self.assertLessEqual(mx, MAX_TOL, "%s max=%d" % (name, mx))
        self.assertLessEqual(mean, MEAN_TOL, "%s mean=%.3f" % (name, mean))

    def test_bug_r1_perspective_correct_texture(self):
        """属性插值缺 1/w 校正：斜视地板上的棋盘格会「游动」。"""
        self._scene_ok("v2_floor_texture")

    def test_bug_r2_near_plane_clip(self):
        """近平面裁剪的交点没插值 w：穿过近平面的楔形投影错位。"""
        self._scene_ok("v3_near_clip")

    def test_bug_r3_normal_matrix(self):
        """法线用模型矩阵而非逆转置：非均匀缩放的棱锥受光面偏亮/偏暗。"""
        self._scene_ok("v4_stretch_light")

    def test_bug_r4_depth_buffer_per_frame(self):
        """深度缓冲按物体清空：后画的远物体会盖住先画的近物体。"""
        self._scene_ok("v6_depth_order")

    def test_bug_r5_alpha_blend_in_linear(self):
        """alpha 混合在 sRGB 编码空间做：半透明边缘偏亮。"""
        self._scene_ok("v5_glass_alpha")

    def test_bug_r6_texture_texel_center(self):
        """纹素中心应在 (i+0.5)/w：取 i/w 会让采样整体偏移半个纹素。"""
        tex = texture.Texture(2, 2, [[255, 0, 0], [0, 255, 0], [0, 0, 255], [255, 255, 255]])
        c = tex.sample(0.25, 0.25)
        self.assertGreater(c[0], 0.99)
        self.assertLess(c[1], 0.01)
        self.assertLess(c[2], 0.01)

    def test_bug_r7_texture_srgb_decode(self):
        """纹理像素是 sRGB：未解码到线性光会让贴图整体偏亮。"""
        tex = texture.Texture(1, 1, [[128, 128, 128]])
        c = tex.texel(0, 0)
        self.assertAlmostEqual(c[0], color.srgb_to_linear(128.0 / 255.0), places=9)


if __name__ == "__main__":
    unittest.main()
