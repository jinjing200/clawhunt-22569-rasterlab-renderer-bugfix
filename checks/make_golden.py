# -*- coding: utf-8 -*-
"""用参考解（harbor_task/solution/files）生成 visible / hidden 两套黄金帧。

用法：python3 checks/make_golden.py
产物：harbor_task/tests/fixtures/golden/{visible,hidden}/<scene>.ppm + index.json
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "harbor_task", "solution", "files")
FIX = os.path.join(ROOT, "harbor_task", "tests", "fixtures")
VIS = os.path.join(ROOT, "harbor_task", "environment", "app", "scenes")
HID = os.path.join(FIX, "hidden", "scenes")


def render_all(ref_dir, scene_dir, out_dir):
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    env = dict(os.environ, PYTHONPATH=ref_dir)
    index = {}
    for fn in sorted(os.listdir(scene_dir)):
        if not fn.endswith(".json"):
            continue
        p = os.path.join(scene_dir, fn)
        r = subprocess.run([sys.executable, "-m", "renderer.cli", "render", "--scene", p, "--out", out_dir],
                           cwd=ref_dir, env=env, capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit("render failed %s: %s" % (fn, r.stderr[-400:]))
        name = fn[:-5]
        ppm = os.path.join(out_dir, name + ".ppm")
        index[name] = {"sha256": hashlib.sha256(open(ppm, "rb").read()).hexdigest()}
    return index


def main():
    idx = {"visible": render_all(REF, VIS, os.path.join(FIX, "golden", "visible")),
           "hidden": render_all(REF, HID, os.path.join(FIX, "golden", "hidden"))}
    with open(os.path.join(FIX, "golden", "index.json"), "w", encoding="utf-8") as fh:
        json.dump(idx, fh, ensure_ascii=False, indent=2, sort_keys=True)
    print("golden: visible=%d hidden=%d" % (len(idx["visible"]), len(idx["hidden"])))


if __name__ == "__main__":
    main()
