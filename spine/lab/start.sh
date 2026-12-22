#!/bin/sh
# a fresh bench with one stocked ship: lab/start.sh, from the run's folder, PYTHONPATH and L set
python -m fk sim stop --folder "$L" | tail -1
python -m fk sim stop --folder "$L" 2>/dev/null | tail -1
python -m fk sim start --folder "$L" 2>&1 | tail -1 | cut -c1-120
python -m fk game --file lab/orbit.lua name=swallow space-platform-foundation=950 asteroid-collector=4 crusher=3 solar-panel=20 inserter=50 \
  long-handed-inserter=10 medium-electric-pole=30 substation=1 assembling-machine-2=1 electric-furnace=2 chemical-plant=4 gun-turret=24 thruster=2 \
  transport-belt=200 underground-belt=6 pipe=60 pipe-to-ground=20 firearm-magazine=400 repair-pack=50 --sim --folder "$L"
python -m fk sim play lab/swallow.plan --background --fresh --folder "$L" 2>&1 | tail -1 | cut -c1-100
