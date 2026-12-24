#!/usr/bin/env bash
# Put Tern's start save and its checkpoint at 2h35m into .game/tern. Usage: restore.sh [FOLDER]
# Files already there under the same names are kept.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
to=${1:-$here/../../.game/tern}
mkdir -p "$to"
cp -rn "$here/checkpoints" "$here/planner" "$to/"
touch "$to"/checkpoints/*
echo "the save and the checkpoint are in $(cd "$to" && pwd)"
