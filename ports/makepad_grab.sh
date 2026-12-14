#!/bin/sh
# Capture one frame of the Makepad rulioorganism viewer, off screen, through Makepad's own
# frame grab (not an OS screenshot).
#
#   ports/makepad_grab.sh <out.png> <seed> <mono|earth> <nearest|linear> <cell px> <dpi scale>
#
# Needs, built once:
#   (cd ../morphoview && cargo build --release --bin rulioview)
#   (cd ../makepad && cargo build --release -p makepad-remote --bin makepad-remote \
#        --target-dir ../morphoview/target-remote)
#
# Prints the viewer's own report of where it put the plate, in physical pixels; the
# comparison script (ports/makepad_compare.py) crops the grab there.
set -eu
out=$1; seed=$2; palette=$3; filter=$4; cell=$5; dpi=$6
here=$(cd "$(dirname "$0")/.." && pwd)
view=$here/../morphoview
log=$(mktemp)

MAKEPAD_HIDE_WINDOWS=1 MAKEPAD_MUTE=1 \
RULIO_SEED=$seed RULIO_PALETTE=$palette RULIO_FILTER=$filter RULIO_CELL=$cell \
  "$view/target/release/rulioview" --remote --window "1100x700@$dpi" 2>"$log" >/dev/null &
app=$!
trap 'kill $app 2>/dev/null || true; rm -f "$log"' EXIT

# Wait for the endpoint and for the first plate to be laid out.
i=0
until grep -q '\[rulioview\] plate at' "$log" 2>/dev/null; do
  i=$((i + 1)); [ $i -gt 100 ] && { echo "viewer did not start" >&2; cat "$log" >&2; exit 1; }
  sleep 0.1
done
remote="$view/target-remote/release/makepad-remote"
"$remote" app $app grab scale=1 "out=$out" >/dev/null
grep '\[rulioview\] plate at' "$log" | tail -n 1
"$remote" app $app quit >/dev/null 2>&1 || true
wait $app 2>/dev/null || true
