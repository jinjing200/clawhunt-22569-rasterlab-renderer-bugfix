# -*- coding: utf-8 -*-
"""22569 · B6 Bug Fixing 图形渲染引擎 —— 判分器（Harbor verifier）。

判分口径（全部在 instruction.md 里对解题者公开）：
  * 隐藏场景 8 个、可见场景 6 个，逐个渲染成 PPM 与黄金帧比对：
    逐像素最大通道差 <= 3 且 平均通道差 <= 0.30 才算通过（每个场景两条 CHECK）。
  * 同一场景连渲两次必须逐字节一致；meta.json 的 ppm_sha256 必须与实际文件一致。
  * 解题者自己补的回归测试（tests/ 下 test_bug_ 开头的用例）必须 >= 3 个且整套 unittest 通过。
输出：CHECK|<id>|<group>|PASS|FAIL|<detail> 与 SUMMARY|total=..|passed=..|failed=..
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.environ.get("APP_DIR", "/app")
FIXTURES_DIR = os.environ.get("FIXTURES_DIR", os.path.join(HERE, "fixtures"))
PYTHON = os.environ.get("PYTHON", sys.executable or "python3")
MAX_TOL = 3
MEAN_TOL = 0.30
MIN_NEW_TESTS = 3

_checks = []


def check(cid, group, ok, detail=""):
    _checks.append((cid, group, bool(ok), detail))
    print("CHECK|%s|%s|%s|%s" % (cid, group, "PASS" if ok else "FAIL", detail))
    sys.stdout.flush()


def read_ppm(path):
    with open(path, "rb") as fh:
        d = fh.read()
    if d[:2] != b"P6":
        raise ValueError("not a P6 PPM: %s" % path)
    i = 2
    vals = []
    while len(vals) < 3:
        while d[i:i + 1].isspace():
            i += 1
        if d[i:i + 1] == b"#":
            while d[i:i + 1] != b"\n":
                i += 1
            continue
        j = i
        while not d[j:j + 1].isspace():
            j += 1
        vals.append(int(d[i:j]))
        i = j
    i += 1
    w, h, mx = vals
    px = d[i:i + w * h * 3]
    if len(px) != w * h * 3:
        raise ValueError("truncated PPM: %s" % path)
    return w, h, px


def diff(a_path, b_path):
    w1, h1, p1 = read_ppm(a_path)
    w2, h2, p2 = read_ppm(b_path)
    if (w1, h1) != (w2, h2):
        return {"max": 255, "mean": 255.0, "size": "%dx%d!=%dx%d" % (w1, h1, w2, h2)}
    n = w1 * h1
    mx = 0
    tot = 0
    for i in range(0, n * 3, 3):
        d0 = p1[i] - p2[i]
        if d0 < 0:
            d0 = -d0
        d1 = p1[i + 1] - p2[i + 1]
        if d1 < 0:
            d1 = -d1
        d2 = p1[i + 2] - p2[i + 2]
        if d2 < 0:
            d2 = -d2
        m = d0 if d0 > d1 else d1
        if d2 > m:
            m = d2
        tot += m
        if m > mx:
            mx = m
    return {"max": mx, "mean": tot / float(n)}


def render(scene_path, out_dir, cwd):
    env = dict(os.environ)
    env["PYTHONPATH"] = APP_DIR + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    r = subprocess.run([PYTHON, "-m", "renderer.cli", "render", "--scene", scene_path, "--out", out_dir],
                       cwd=cwd, env=env, capture_output=True, text=True)
    return r


def scenes_of(scene_dir):
    out = []
    for fn in sorted(os.listdir(scene_dir)):
        if fn.endswith(".json") and not fn.startswith("_"):
            out.append((fn[:-5], os.path.join(scene_dir, fn)))
    return out


def judge_scene(name, kind, scene_path, golden_dir, out_dir, cwd):
    r = render(scene_path, out_dir, cwd)
    ppm = os.path.join(out_dir, name + ".ppm")
    golden = os.path.join(golden_dir, name + ".ppm")
    if r.returncode != 0 or not os.path.isfile(ppm):
        check("%s-%s-MAX" % (kind, name), kind, False, "render rc=%s %s" % (r.returncode, r.stderr.strip()[-200:]))
        check("%s-%s-MEAN" % (kind, name), kind, False, "no output")
        return None
    d = diff(ppm, golden)
    check("%s-%s-MAX" % (kind, name), kind, d["max"] <= MAX_TOL, "max=%d tol=%d" % (d["max"], MAX_TOL))
    check("%s-%s-MEAN" % (kind, name), kind, d["mean"] <= MEAN_TOL, "mean=%.3f tol=%.2f" % (d["mean"], MEAN_TOL))
    return ppm


def count_new_tests(tests_dir):
    n = 0
    for root, _dirs, files in os.walk(tests_dir):
        for fn in files:
            if not fn.endswith(".py"):
                continue
            with open(os.path.join(root, fn), "r", encoding="utf-8", errors="replace") as fh:
                txt = fh.read()
            n += len(re.findall(r"^\s*def\s+(test_bug_\w+)\s*\(", txt, re.M))
    return n


def main():
    work = tempfile.mkdtemp(prefix="rl_verify_")
    hid_scenes = os.path.join(FIXTURES_DIR, "hidden", "scenes")
    hid_golden = os.path.join(FIXTURES_DIR, "golden", "hidden")
    vis_scenes = os.path.join(APP_DIR, "scenes")
    vis_golden = os.path.join(FIXTURES_DIR, "golden", "visible")

    if not os.path.isdir(os.path.join(APP_DIR, "renderer")):
        check("APP-PRESENT", "contract", False, "renderer package missing under %s" % APP_DIR)
        return summary()

    # 1) 隐藏场景
    hid_out = os.path.join(work, "hid")
    for name, path in scenes_of(hid_scenes):
        judge_scene(name, "HID", path, hid_golden, hid_out, APP_DIR)

    # 2) 可见场景（重新渲染，防止只改黄金帧）
    vis_out = os.path.join(work, "vis")
    for name, path in scenes_of(vis_scenes):
        judge_scene(name, "VIS", path, vis_golden, vis_out, APP_DIR)

    # 3) 确定性 + meta 契约
    first = os.path.join(hid_out, "h7_mixed.ppm")
    if os.path.isfile(first):
        sha1 = hashlib.sha256(open(first, "rb").read()).hexdigest()
        again = os.path.join(work, "again")
        render(os.path.join(hid_scenes, "h7_mixed.json"), again, APP_DIR)
        p2 = os.path.join(again, "h7_mixed.ppm")
        sha2 = hashlib.sha256(open(p2, "rb").read()).hexdigest() if os.path.isfile(p2) else "missing"
        check("DET-REPEAT", "contract", sha1 == sha2, "sha %s vs %s" % (sha1[:12], sha2[:12]))
        meta_path = os.path.join(hid_out, "h7_mixed.json")
        ok = False
        detail = "meta missing"
        if os.path.isfile(meta_path):
            try:
                meta = json.load(open(meta_path, encoding="utf-8"))
                need = ["scene", "width", "height", "ppm_sha256", "triangles_total",
                        "triangles_clipped", "triangles_culled", "pixels_shaded"]
                ok = all(k in meta for k in need) and meta["ppm_sha256"] == sha1
                detail = "keys=%d sha_match=%s" % (len([k for k in need if k in meta]), meta.get("ppm_sha256") == sha1)
            except Exception as exc:  # noqa: BLE001
                detail = "meta unreadable: %s" % exc
        check("META-CONTRACT", "contract", ok, detail)
    else:
        check("DET-REPEAT", "contract", False, "h7_mixed.ppm missing")
        check("META-CONTRACT", "contract", False, "h7_mixed.ppm missing")

    # 4) 解题者补的回归测试
    tests_dir = os.path.join(APP_DIR, "tests")
    n_new = count_new_tests(tests_dir) if os.path.isdir(tests_dir) else 0
    check("TESTS-ADDED", "tests", n_new >= MIN_NEW_TESTS, "test_bug_* count=%d need>=%d" % (n_new, MIN_NEW_TESTS))
    env = dict(os.environ, PYTHONPATH=APP_DIR + os.pathsep + os.environ.get("PYTHONPATH", ""))
    r = subprocess.run([PYTHON, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-v"],
                       cwd=APP_DIR, env=env, capture_output=True, text=True)
    tail = (r.stderr or r.stdout).strip().splitlines()[-1:] or [""]
    check("TESTS-PASS", "tests", r.returncode == 0, tail[0][:160])
    return summary()


def summary():
    total = len(_checks)
    passed = sum(1 for c in _checks if c[2])
    failed = total - passed
    print("SUMMARY|total=%d|passed=%d|failed=%d" % (total, passed, failed))
    return 0 if failed == 0 and total > 0 else 1


if __name__ == "__main__":
    try:
        rc = main()
    except Exception as exc:  # noqa: BLE001
        print("CHECK|VERIFIER-CRASH|contract|FAIL|%s" % exc)
        rc = summary() or 1
    sys.exit(rc)
