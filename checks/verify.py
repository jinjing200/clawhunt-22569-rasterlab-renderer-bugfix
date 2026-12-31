# -*- coding: utf-8 -*-
"""一键复核 22569 题包：黄金帧一致性 / 参考解 / 起始工程 / 缺陷隔离。

用法：python3 checks/verify.py
产物：checks/out/verify.json（交付正文里引用的数字都来自这里）
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TASK = os.path.join(ROOT, "harbor_task")
FIX = os.path.join(TASK, "tests", "fixtures")


def run_verifier(app_dir):
    log = tempfile.mkdtemp(prefix="rl_vlog_")
    env = dict(os.environ, VERIFIER_LOG_DIR=log, APP_DIR=app_dir, FIXTURES_DIR=FIX)
    subprocess.run(["bash", os.path.join(TASK, "tests", "test.sh")], env=env,
                   capture_output=True, text=True)
    return json.load(open(os.path.join(log, "reward.json"), encoding="utf-8"))


def main():
    out = {}
    # 1) 黄金帧可复现：重跑 make_golden 后与仓库内 golden 逐字节一致
    before = {}
    for kind in ("visible", "hidden"):
        d = os.path.join(FIX, "golden", kind)
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".ppm"):
                before[kind + "/" + fn] = open(os.path.join(d, fn), "rb").read()
    subprocess.run([sys.executable, os.path.join(ROOT, "checks", "make_golden.py")],
                   capture_output=True, text=True, check=True)
    same = 0
    diff = []
    for k, v in before.items():
        kind, fn = k.split("/", 1)
        now = open(os.path.join(FIX, "golden", kind, fn), "rb").read()
        if now == v:
            same += 1
        else:
            diff.append(k)
    out["golden_reproducible"] = {"same": same, "diff": diff, "total": len(before)}

    # 2) 参考解
    solved = tempfile.mkdtemp(prefix="rl_solved_")
    shutil.copytree(os.path.join(TASK, "environment", "app"), os.path.join(solved, "app"))
    app = os.path.join(solved, "app")
    r = subprocess.run(["bash", os.path.join(TASK, "solution", "solve.sh")],
                       env=dict(os.environ, APP_DIR=app), capture_output=True, text=True)
    out["solve_sh_rc"] = r.returncode
    out["reference"] = run_verifier(app)

    # 3) 起始工程
    out["starter"] = run_verifier(os.path.join(TASK, "environment", "app"))

    # 4) 缺陷隔离（读 variants.json，若没有就现跑）
    vj = os.path.join(ROOT, "checks", "out", "variants.json")
    if not os.path.isfile(vj):
        subprocess.run([sys.executable, os.path.join(ROOT, "checks", "variants.py")], check=True)
    v = json.load(open(vj, encoding="utf-8"))
    out["variants"] = {k: {"desc": v[k]["desc"], "failed_scenes": v[k]["failed_scenes"]}
                       for k in v}

    with open(os.path.join(ROOT, "checks", "out", "verify.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2, sort_keys=True)

    print("golden reproducible: %d/%d" % (same, len(before)))
    print("reference: %d/%d reward=%s" % (out["reference"]["checks_passed"], out["reference"]["checks_total"],
                                          out["reference"]["reward"]))
    print("starter:   %d/%d reward=%s" % (out["starter"]["checks_passed"], out["starter"]["checks_total"],
                                          out["starter"]["reward"]))
    print("variants uncovered:", [k for k in v if k != "ALL" and not v[k]["failed_scenes"]] or "none")


if __name__ == "__main__":
    main()
