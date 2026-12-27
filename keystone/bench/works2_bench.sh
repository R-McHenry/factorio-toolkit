#!/usr/bin/env bash
# The second works on bare ground, in its own game: works2_bench.sh setup | run MINUTES TAG [RATION]
. $HOME/e; export FK_HINDSIGHT=off
B=.game/works2 G="--sim --folder .game/works2"
if [ "$1" = setup ]; then
  [ -e $B/planner ] || python3.12 -m fk sim start --kickoff --folder $B > /dev/null
  python3.12 -m fk sim stop --folder $B > /dev/null; python3.12 -m fk sim start --folder $B > /dev/null 2>&1; python3.12 -m fk sim load start --folder $B > /dev/null
  python3.12 -m fk game --file keystone/bench/ground.lua 40,40 210 66 $G
  python3.12 -m fk paste .game/mod/works2.fkp @40,40 $G | tail -3 | cut -c1-200
  python3.12 -m fk game --file keystone/bench/works2_feed.lua 40,40 $G
else
  for i in $(seq 1 $2); do
    [ -n "$4" ] && python3.12 -m fk game --file keystone/bench/works2_supply.lua 40,40 steel ration $4 $G > /dev/null
    python3.12 -m fk sim run 1m --folder $B > /dev/null
    python3.12 -m fk game --file keystone/bench/works2_count.lua 40,40 $G | grep tick | sed "s/^/$3 $i /" | tee -a $B/log.txt
  done
fi
