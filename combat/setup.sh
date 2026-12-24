#!/usr/bin/env bash
# Set up a fresh machine. Run from anywhere; safe to run again. Usage: setup.sh [BENCH ...], a planner game for each
# The game download and the router build do not depend on each other, so they run together.
set -euo pipefail
cd "$(dirname "$0")/.."
export FK_FACTORIO=${FK_FACTORIO:-$HOME/factorio-2.1.28/factorio/bin/x64/factorio} FK_CHECKPOINT_HOURS=${FK_CHECKPOINT_HOURS:-0}
get_game() {
  [ -x "$FK_FACTORIO" ] && return 0
  mkdir -p ~/factorio-2.1.28
  curl -sSL https://factorio.com/get-download/2.1.28/headless/linux64 | tar -xJ -C ~/factorio-2.1.28
}
build_router() {
  [ -f fk/router/search/fkroute.so ] && return 0
  python3.12 tools/native_build.py
}
get_game & g=$!
build_router & b=$!
wait $g; wait $b
for bench in "$@"; do
  [ -e ".game/$bench" ] || python3.12 -m fk sim start --kickoff --folder ".game/$bench"
done
echo "export FK_FACTORIO=$FK_FACTORIO FK_CHECKPOINT_HOURS=0"
