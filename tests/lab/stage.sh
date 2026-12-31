#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
root=$PWD
work=$(mktemp -d /workspace/pilotrunXXXXXXXX)
mkdir "$work/84"
cp -a "$1" "$work/84/src"
python3 infra/test/package.py "$work/84/src" >"$work/package"
cd "$work"
stage(){ python3 "$root/infra/test/stage.py" <package; }
stage
stage
release=releases/$(cat 84/src/VERSION)
test ! -e "$release/config.php"
test ! -e "$release/outbox"
echo manual >>"$release/stats.php"
if stage >failure 2>&1; then exit 1; fi
grep 'unexpected or changed stats.php' failure
tail -1 "$release/stats.php" | grep manual
