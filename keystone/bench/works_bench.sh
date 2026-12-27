#!/usr/bin/env bash
# The works on bare ground: works_bench.sh FOLDER setup | run MINUTES TAKE RED [TAG]  (RED: -1 leaves the red chest alone)
. $HOME/e; export FK_HINDSIGHT=off
B=.game/$1 G="--sim --folder .game/$1"
if [ "$2" = setup ]; then
  [ -e $B/planner ] || python3.12 -m fk sim start --kickoff --folder $B > /dev/null
  python3.12 -m fk sim stop --folder $B > /dev/null; python3.12 -m fk sim start --folder $B > /dev/null 2>&1; python3.12 -m fk sim load start --folder $B > /dev/null
  python3.12 -m fk game --file keystone/bench/ground.lua 40,40 260 52 $G
  python3.12 -m fk paste .game/mod/works.fkp @40,40 $G | tail -3 | cut -c1-200
  python3.12 -m fk game --file keystone/bench/works_feed.lua 40,40 240 $G
else
  for i in $(seq 1 $3); do
    python3.12 -m fk sim run 1m --folder $B > /dev/null
    python3.12 -m fk game --file keystone/bench/works_take.lua 40,40 252 $4 $5 $G | grep tick | sed "s/^/$6 /" | tee -a $B/log.txt
  done
fi
