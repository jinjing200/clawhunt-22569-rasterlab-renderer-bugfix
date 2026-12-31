#!/bin/bash
# 参考解：把修好的 renderer 与回归测试装进 /app。
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
APP_DIR="${APP_DIR:-/app}"
rm -rf "$APP_DIR/renderer"
cp -R "$HERE/files/renderer" "$APP_DIR/renderer"
mkdir -p "$APP_DIR/tests"
cp "$HERE/files/tests/test_regression.py" "$APP_DIR/tests/test_regression.py"
cd "$APP_DIR"
python3 -m renderer.cli render --scene scenes/v1_cube.json --out /tmp/rl_solve_smoke
echo "solve.sh done: renderer fixed in $APP_DIR/renderer"
