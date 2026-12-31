#!/bin/bash
# Harbor verifier entrypoint：跑判分器，写 reward.txt / reward.json。
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
LOG_DIR="${VERIFIER_LOG_DIR:-/logs/verifier}"
mkdir -p "$LOG_DIR"
export APP_DIR="${APP_DIR:-/app}"
export FIXTURES_DIR="${FIXTURES_DIR:-$HERE/fixtures}"
export PYTHON="${PYTHON:-python3}"
python3 "$HERE/test_outputs.py" > "$LOG_DIR/output.txt" 2>&1
rc=$?
line="$(grep '^SUMMARY|' "$LOG_DIR/output.txt" | tail -1)"
total="$(printf '%s' "$line" | sed -n 's/.*total=\([0-9]*\).*/\1/p')"
passed="$(printf '%s' "$line" | sed -n 's/.*passed=\([0-9]*\).*/\1/p')"
failed="$(printf '%s' "$line" | sed -n 's/.*failed=\([0-9]*\).*/\1/p')"
: "${total:=0}" "${passed:=0}" "${failed:=-1}"
if [ "$rc" -eq 0 ] && [ "$failed" = "0" ] && [ "$total" != "0" ]; then reward="1"; else reward="0"; fi
printf '%s\n' "$reward" > "$LOG_DIR/reward.txt"
python3 - "$LOG_DIR/reward.json" "$reward" "$total" "$passed" "$failed" "$rc" <<'PY'
import json, os, sys
path, reward, total, passed, failed, rc = sys.argv[1:7]
groups = {}
failed_ids = []
with open(os.path.join(os.path.dirname(path), "output.txt"), encoding="utf-8") as fh:
    for line in fh:
        if not line.startswith("CHECK|"):
            continue
        parts = line.rstrip("\n").split("|")
        if len(parts) < 4:
            continue
        _, cid, group, status = parts[:4]
        g = groups.setdefault(group, {"total": 0, "passed": 0, "failed": 0})
        g["total"] += 1
        g["passed" if status == "PASS" else "failed"] += 1
        if status != "PASS":
            failed_ids.append(cid)
doc = {"reward": float(reward), "checks_total": int(total), "checks_passed": int(passed),
       "checks_failed": int(failed), "exit_code": int(rc), "groups": groups,
       "failed_check_ids": failed_ids, "task": "22569-graphics-renderer-bugfix"}
json.dump(doc, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
PY
exit 0
