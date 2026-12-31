# -*- coding: utf-8 -*-
"""rasterlab 可见测试：数学 / 纹理基础 / 6 个可见场景的黄金帧比对。"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
GOLDEN = os.path.join(HERE, "golden")
sys.path.insert(0, APP)

from renderer import color, texture, vec  # noqa: E402

MAX_TOL = 3
MEAN_TOL = 0.30


def read_ppm(path):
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


def diff_ppm(a, b):
    w1, h1, p1 = read_ppm(a)
    w2, h2, p2 = read_ppm(b)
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


def render(scene_name, out_dir):
    scene = os.path.join(APP, "scenes", scene_name + ".json")
    return subprocess.run([sys.executable, "-m", "renderer.cli", "render", "--scene", scene, "--out", out_dir],
                          cwd=APP, capture_output=True, text=True)


class TestMath(unittest.TestCase):
    def test_identity_mul(self):
        m = vec.m4_mul(vec.m4_identity(), vec.m4_translate((1.0, 2.0, 3.0)))
        self.assertAlmostEqual(m[3], 1.0)
        self.assertAlmostEqual(m[7], 2.0)
        self.assertAlmostEqual(m[11], 3.0)

    def test_look_at_puts_eye_at_origin(self):
        view = vec.m4_look_at((1.0, 2.0, 5.0), (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
        p = vec.m4_mul_v4(view, (1.0, 2.0, 5.0, 1.0))
        self.assertAlmostEqual(p[0], 0.0)
        self.assertAlmostEqual(p[1], 0.0)
        self.assertAlmostEqual(p[2], 0.0)

    def test_perspective_w_is_minus_z(self):
        proj = vec.m4_perspective(60.0, 1.5, 0.5, 20.0)
        c = vec.m4_mul_v4(proj, (0.0, 0.0, -2.0, 1.0))
        self.assertAlmostEqual(c[3], 2.0)

    def test_normal_matrix_is_inverse_transpose(self):
        m = vec.m3_from_m4(vec.m4_scale((2.0, 0.5, 1.0)))
        n = vec.m3_inverse_transpose(m)
        out = vec.m3_mul_v3(n, (1.0, 1.0, 0.0))
        self.assertAlmostEqual(out[0], 0.5)
        self.assertAlmostEqual(out[1], 2.0)


class TestTexture(unittest.TestCase):
    def setUp(self):
        px = [[255, 0, 0], [0, 255, 0], [0, 0, 255], [255, 255, 255]]
        self.tex = texture.Texture(2, 2, px)

    def test_repeat_wrap(self):
        a = self.tex.sample(0.3, 0.7)
        b = self.tex.sample(1.3, 2.7)
        for i in range(3):
            self.assertAlmostEqual(a[i], b[i], places=9)

    def test_uniform_texture_returns_constant(self):
        t = texture.Texture(2, 2, [[120, 120, 120]] * 4)
        c = t.sample(0.37, 0.61)
        self.assertAlmostEqual(c[0], c[1], places=9)
        self.assertAlmostEqual(c[1], c[2], places=9)


class TestScenes(unittest.TestCase):
    def _check(self, name):
        out = tempfile.mkdtemp(prefix="rl_test_")
        r = render(name, out)
        self.assertEqual(r.returncode, 0, "render failed: %s" % r.stderr[-300:])
        ppm = os.path.join(out, name + ".ppm")
        self.assertTrue(os.path.isfile(ppm), "missing output %s" % ppm)
        mx, mean = diff_ppm(ppm, os.path.join(GOLDEN, name + ".ppm"))
        self.assertLessEqual(mx, MAX_TOL, "%s: max channel diff %d > %d" % (name, mx, MAX_TOL))
        self.assertLessEqual(mean, MEAN_TOL, "%s: mean channel diff %.3f > %.2f" % (name, mean, MEAN_TOL))

    def test_scene_v1_cube(self):
        self._check("v1_cube")

    def test_scene_v2_floor_texture(self):
        self._check("v2_floor_texture")

    def test_scene_v3_near_clip(self):
        self._check("v3_near_clip")

    def test_scene_v4_stretch_light(self):
        self._check("v4_stretch_light")

    def test_scene_v5_glass_alpha(self):
        self._check("v5_glass_alpha")

    def test_scene_v6_depth_order(self):
        self._check("v6_depth_order")


if __name__ == "__main__":
    unittest.main()
