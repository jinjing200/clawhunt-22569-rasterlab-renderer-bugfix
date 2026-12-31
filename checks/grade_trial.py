# -*- coding: utf-8 -*-
"""用隐藏判分器给一份试做产物打分。

用法：
  python3 checks/grade_trial.py <app_dir> <label>
读：<app_dir> 作为 APP_DIR，harbor_task/tests/fixtures 作为 FIXTURES_DIR，跑 harbor_task/tests/test.sh
写：checks/graded/<label>.json（reward.json 原文）、checks/graded/<label>.txt（逐条 CHECK 输出）
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TASK = os.path.join(ROOT, "harbor_task")


def grade(app_dir, label):
    log = tempfile.mkdtemp(prefix="grade_" + label + "_")
    env = dict(os.environ, VERIFIER_LOG_DIR=log, APP_DIR=os.path.abspath(app_dir),
               FIXTURES_DIR=os.path.join(TASK, "tests", "fixtures"))
    subprocess.run(["bash", os.path.join(TASK, "tests", "test.sh")], env=env,
                   capture_output=True, text=True)
    r = json.load(open(os.path.join(log, "reward.json"), encoding="utf-8"))
    out_dir = os.path.join(ROOT, "checks", "graded")
    os.makedirs(out_dir, exist_ok=True)
    json.dump(r, open(os.path.join(out_dir, label + ".json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    shutil.copyfile(os.path.join(log, "output.txt"), os.path.join(out_dir, label + ".txt"))
    print("%s: %d/%d reward=%s failed=%s" % (label, r["checks_passed"], r["checks_total"],
                                             r["reward"], r["failed_check_ids"]))
    print("groups:", {k: "%d/%d" % (v["passed"], v["total"]) for k, v in r["groups"].items()})
    return r


if __name__ == "__main__":
    grade(sys.argv[1], sys.argv[2])
