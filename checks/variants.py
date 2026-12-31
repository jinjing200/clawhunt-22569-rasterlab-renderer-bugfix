# -*- coding: utf-8 -*-
"""缺陷隔离测试：逐个注入单个缺陷，看哪些场景的黄金帧比对会失败。

验证两件事：①每个缺陷都至少被一个 check 抓住；②场景集合对 7 个缺陷全覆盖。
产物：checks/out/variants.json
"""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from diff_ppm import compare          # noqa: E402
import make_broken                    # noqa: E402

FIX = os.path.join(ROOT, "harbor_task", "tests", "fixtures")
VIS = os.path.join(ROOT, "harbor_task", "environment", "app", "scenes")
HID = os.path.join(FIX, "hidden", "scenes")
MAX_TOL = 3
MEAN_TOL = 0.30


def render(ref_dir, scene_dir, out_dir):
    base = os.path.dirname(ref_dir)
    env = dict(os.environ, PYTHONPATH=base)
    os.makedirs(out_dir, exist_ok=True)
    for fn in sorted(os.listdir(scene_dir)):
        if fn.endswith(".json"):
            r = subprocess.run([sys.executable, "-m", "renderer.cli", "render",
                                "--scene", os.path.join(scene_dir, fn), "--out", out_dir],
                               cwd=base, env=env, capture_output=True, text=True)
            if r.returncode != 0:
                raise SystemExit("render failed: " + r.stderr[-300:])


def judge(ppm, golden):
    c = compare(ppm, golden)
    ok = c["max"] <= MAX_TOL and c["mean"] <= MEAN_TOL
    return ok, c


def main():
    tmp = tempfile.mkdtemp(prefix="rlvar_")
    scenes = [("visible", VIS), ("hidden", HID)]
    result = {}
    for bug in list(make_broken.BUGS) + ["ALL"]:
        bugs = list(make_broken.BUGS) if bug == "ALL" else [bug]
        ref = make_broken.build(bugs, os.path.join(tmp, "code_" + bug, "renderer"))
        out = os.path.join(tmp, "out_" + bug)
        rows = {}
        for kind, sdir in scenes:
            render(ref, sdir, os.path.join(out, kind))
            for fn in sorted(os.listdir(sdir)):
                if not fn.endswith(".json"):
                    continue
                name = fn[:-5]
                ok, c = judge(os.path.join(out, kind, name + ".ppm"),
                              os.path.join(FIX, "golden", kind, name + ".ppm"))
                rows[name] = {"pass": ok, "max": c["max"], "mean": round(c["mean"], 4)}
        failed = sorted([k for k, v in rows.items() if not v["pass"]])
        result[bug] = {"desc": make_broken.BUGS[bug][2] if bug in make_broken.BUGS else "全部 7 个缺陷",
                       "failed_scenes": failed, "rows": rows}
        print("%-4s failed(%2d): %s" % (bug, len(failed), " ".join(failed)))
    with open(os.path.join(ROOT, "checks", "out", "variants.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2, sort_keys=True)
    # 覆盖性：每个缺陷都要被抓到
    missing = [b for b in make_broken.BUGS if not result[b]["failed_scenes"]]
    print("uncovered:", missing or "none")
    print("ALL failed:", len(result["ALL"]["failed_scenes"]), "/", len(result["ALL"]["rows"]))


if __name__ == "__main__":
    main()
