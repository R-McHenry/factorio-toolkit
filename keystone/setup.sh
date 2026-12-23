#!/bin/bash
# A fresh machine, ready to plan: the game, the fast router, and the kickoff map as the save `start`.
# Run from the repository root. Then `export FK_FACTORIO=...` as below in every shell.
set -e
cd "$(dirname "$0")/.."
export FK_FACTORIO=$HOME/factorio-2.1.28/factorio/bin/x64/factorio
if [ ! -x "$FK_FACTORIO" ]; then
  mkdir -p ~/factorio-2.1.28
  curl -sSL https://factorio.com/get-download/2.1.28/headless/linux64 | tar -xJ -C ~/factorio-2.1.28
fi
python3.12 tools/native_build.py
python3.12 -m fk sim start --kickoff --folder .game/keystone
