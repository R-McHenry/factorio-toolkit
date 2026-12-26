#!/usr/bin/env bash
# The same stretch flown by several drawings at once, one bench each: duel.sh TAG FROM TO SHIP [SHIP ...]   KNOW and LOAD from ship/loads.sh (L..., unless SET says otherwise). Then losses.py.
cd "$(dirname "$0")/../.."; export FK_FACTORIO=${FK_FACTORIO:-$HOME/factorio-2.1.28/factorio/bin/x64/factorio} FK_CHECKPOINT_HOURS=${FK_CHECKPOINT_HOURS:-0}; . keystone/ship/loads.sh; k=${SET:-L}KNOW l=${SET:-L}LOAD; tag=$1 a=$2 z=$3; shift 3; i=0; R=""
for s in "$@"; do i=$((i + 1)); python3.12 keystone/lab/voyage.py s$i $tag$i $s "${!k} stone-wall $XKNOW" from=aquilo to=solar-system-edge mw=${MW:-60} fuel=${FUEL:-6} ${!l} AT=aquilo,solar-system-edge,$a STOP=$z SETTLE=1 STEP=30s > .game/rig-s$i.out 2>&1 & R="$R s$i/$tag$i"; done; wait
python3.12 keystone/lab/losses.py $R
