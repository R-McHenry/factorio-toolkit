#!/usr/bin/env bash
# The starving tests and the extension, after: smelter_bench.sh setup s1; fk sim run 3m --folder .game/s1; 8m more for the rates (count before and after).
. $HOME/e; export FK_HINDSIGHT=off FK_CHECKPOINT_HOURS=1; G="--folder .game/s1"; M=keystone/bench/smelter_mode.lua
run() { python3.12 -m fk sim run $1 $G >/dev/null; }
mode() { python3.12 -m fk game --file $M $1 $2 $3 --sim $G; }
cnt() { echo "-- $1"; keystone/bench/smelter_bench.sh count s1 | grep -E "^(P8|S8)"; }
cnt steady
mode 40,70 orehalf 4; mode 40,180 orehalf 4; run 3m; cnt "half a"; run 7m; cnt "half b"
mode 40,70 orefull 4; mode 40,180 orefull 4; run 3m; cnt "full again a"; run 7m; cnt "full again b"
mode 40,70 coalcut 8; mode 40,180 coalcut 8; run 1m; cnt "nocoal 1m"; run 5m; cnt "nocoal 6m"; run 1m; cnt "nocoal 7m"
mode 40,70 coalon 8; mode 40,180 coalon 8; run 1m; cnt "coal back 1m"; run 2m; cnt "coal back 3m"; run 7m; cnt "coal back 10m"
mode 40,70 outstop 6; mode 40,180 outstop 11; run 6m; cnt "blocked 6m"
mode 40,70 outgo 6; mode 40,180 outgo 11; run 1m; cnt "unblocked 1m"; run 7m; cnt "unblocked 8m"
mode 40,70 coalcut 8; mode 40,180 coalcut 8; run 25m; cnt "coal cut 25m"
mode 40,70 coalon 8; mode 40,180 coalon 8; run 3m; cnt "back 3m"; run 7m; cnt "back 10m"
mode 40,70 outstop 6; mode 40,180 outstop 11; run 25m; cnt "blocked 25m"
mode 40,70 outgo 6; mode 40,180 outgo 11; run 3m; cnt "open 3m"; run 7m; cnt "open 10m"
# growing: P3 -> 8 segments and S3 -> 8 while running; every unit number that stood must still stand
H=keystone/bench; T=$(mktemp -d)
python3.12 -m fk game --file $H/ground.lua 40,40 54 13 --sim $G; python3.12 -m fk game --file $H/ground.lua 40,140 55 21 --sim $G
for k in 0 1; do
  python3.12 -m fk game --file $H/stamp.lua 40,40 54 13 --sim $G > $T/p$k; python3.12 -m fk game --file $H/stamp.lua 40,140 55 21 --sim $G > $T/s$k
  [ $k = 0 ] && { python3.12 -m fk paste .game/mod/smelter-plates-8.fkp @40,40 --sim $G; python3.12 -m fk paste .game/mod/smelter-steel-8.fkp @40,140 --sim $G; }
done
for k in p s; do echo "$k: stood $(grep -c . $T/${k}0), gone or changed $(comm -23 <(sort $T/${k}0) <(sort $T/${k}1) | wc -l)"; done
rm -r $T; run 4m; keystone/bench/smelter_bench.sh count s1
