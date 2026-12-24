#!/usr/bin/env bash
# Ram with its own engine room, one flight: ramfly.sh BENCH TAG [AT=...] ...   Load: PLOAD, and what the engine room burns
cd "$(dirname "$0")/../.."; export FK_FACTORIO=${FK_FACTORIO:-$HOME/factorio-2.1.28/factorio/bin/x64/factorio} FK_CHECKPOINT_HOURS=${FK_CHECKPOINT_HOURS:-0}; . keystone/ship/loads.sh; b=$1 t=$2; shift 2
python3.12 keystone/lab/voyage.py $b $t ${SHIP:-ramx} "$PKNOW stone-wall advanced-asteroid-processing nuclear-power automation-3" to=${TO:-solar-system-edge} ENGINE=1 ${PLOAD} uranium-fuel-cell=40 ice=${ICE:-2500} carbon=300 iron-ore=300 calcite=350 SETTLE=${SETTLE:-6} "$@" > .game/rig-$b.out 2>&1
