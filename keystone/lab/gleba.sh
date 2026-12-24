#!/bin/bash
# Spine's Gleba put down whole and free on our map, fed by lua/serve.lua: how many packs a minute, and does it hold. lab/gleba.sh; then: sim play keystone/gleba_free.plan
cd "$(dirname "$0")/../.."; B=.game/gleba; F="--sim --folder $B"
mkdir -p $B/planner/write/saves; [ -e $B/planner/world.json ] || cp .game/planets/planner/world.json $B/planner/; cp -n .game/planets/planner/write/saves/bare.zip $B/planner/write/saves/
python3.12 -m fk sim status --folder $B | grep -q "planner: running" || python3.12 -m fk sim start --folder $B | tail -1
python3.12 -m fk sim load bare --folder $B | tail -1
g() { python3.12 -m fk game --file "$@" $F | tail -2 | cut -c1-300; }
lay() { for k in 1 2; do g keystone/lua/clearway.lua gleba; g keystone/lua/serve.lua lay gleba; done; }
g keystone/lua/planet.lua gleba -260,-520,120,-120
for l in gleba_fill gleba_jelly_fill gleba_yumako_fill; do g spine/out/$l.lua clear; g spine/out/$l.lua; done; lay
for p in "$@" yard heat jelly_ports yumako_ports "" jelly yumako; do python3.12 -m fk paste spine/out/gleba${p:+_$p}.fkp @0,0 ghosts force on gleba $F | head -1; done; lay
python3.12 -m fk decon -74,-297,-74,-297 on gleba $F | tail -1; python3.12 -m fk decon -66,-297,-66,-297 on gleba $F | tail -1; lay
for p in first more chop cells jelly_tower yumako_tower; do python3.12 -m fk paste spine/out/gleba_$p.fkp @0,0 ghosts force on gleba $F | head -1; done; lay
g keystone/lua/choppers.lua; g keystone/lua/start_gleba.lua; g keystone/lua/jolt.lua gleba on 20
