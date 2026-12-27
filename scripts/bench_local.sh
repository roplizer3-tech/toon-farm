#!/usr/bin/env bash
# Render a short benchmark on this machine and print time and peak RAM.
# Usage: scripts/bench_local.sh [frames] [resolution] [samples] [shards]
set -euo pipefail

FRAMES="${1:-240}"
RES="${2:-1080x1920}"
SAMPLES="${3:-16}"
SHARDS="${4:-1}"

WORK="$(mktemp -d)"
cd "$WORK"

echo "host: $(nproc) vCPU, $(free -h | awk '/Mem:/{print $2}') RAM"
blender --version | head -1

blender -b --factory-startup --python "$OLDPWD/scripts/make_bench_scene.py" -- \
  --out bench.blend --res "$RES" --samples "$SAMPLES" --start 1 --end "$FRAMES"

mkdir -p frames
START=$(date +%s.%N)
/usr/bin/time -f "PEAK_RSS_KB %M" -o time.txt \
  blender -b bench.blend -o //frames/f_#### -s 1 -e "$FRAMES" -a > render.log 2>&1
END=$(date +%s.%N)

awk -v s="$START" -v e="$END" -v f="$FRAMES" \
  'BEGIN{printf "frames=%d wall=%.1fs per_frame=%.2fs\n", f, e-s, (e-s)/f}'
cat time.txt
echo "frames written: $(ls frames | wc -l)"
