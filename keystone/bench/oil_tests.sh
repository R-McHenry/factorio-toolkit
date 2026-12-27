#!/usr/bin/env bash
# After oil_bench.sh setup FOLDER: the steady rates, the refinery's cases on R2, and growing R1, P1, P3 while running.  oil_tests.sh FOLDER
. $HOME/e; export FK_HINDSIGHT=off FK_CHECKPOINT_HOURS=1; F=$1; G="--folder .game/$1"; B=keystone/bench; T=$(mktemp -d)
run() { python3.12 -m fk sim run $1 $G >/dev/null; }
cnt() { $B/oil_bench.sh count $F "$@" >> $T/c; }
show() { echo "== $1"; python3.12 $B/oil_rates.py < $T/c; rm $T/c; }
mode() { python3.12 -m fk game --file $B/oil_mode.lua 40,80 "$@" --sim $G >/dev/null; }
all() { for y in 7 9 11; do mode $1 $y; done; }
run 6m; cnt; run 8m; cnt; show "steady"
mode close 9; mode close 11; run 20m; cnt R2; run 8m; cnt R2; show "(a) only gas"
mode close 7; mode open 9; cnt R2; for t in 2m 4m 6m 3m 8m; do run $t; cnt R2; done; show "(b) only light"
all open; run 8m; cnt R2; all close; run 15m; cnt R2; run 1m; cnt R2; all open; run 1m; cnt R2; run 8m; cnt R2; show "(c) nothing 15m, then all"
mode half 20 80; run 2m; cnt R2; run 8m; cnt R2; mode full 20; run 1m; cnt R2; run 8m; cnt R2; show "(d) half crude, then full"
mode close 9; mode close 11; mode half 20 80; run 20m; cnt R2; run 8m; cnt R2; show "(d2) half crude, only gas"
# growing while running
python3.12 -m fk game --file $B/ground.lua 80,40 36 21 --sim $G; python3.12 -m fk game --file $B/ground.lua 48,130 12 13 --sim $G
python3.12 -m fk game --file $B/ground.lua 56,160 14 13 --sim $G
stamp() { python3.12 -m fk game --file $B/stamp.lua $1 $2 $3 --sim $G; }
for k in 0 1; do
  stamp 40,40 71 21 > $T/r$k; stamp 40,130 13 13 > $T/p$k; stamp 40,160 25 13 > $T/q$k
  [ $k = 0 ] && for a in "refinery-2 40,40" "plastic-3 40,130" "plastic-7 40,160"; do
    set -- $a; python3.12 $B/oil_make.py ${1%-*} ${1#*-} | grep complete; python3.12 -m fk paste .game/mod/oil-$1.fkp @$2 --sim $G | tail -1 | cut -c1-200
  done
done
for k in r p q; do echo "$k: stood $(grep -c . $T/${k}0), now $(grep -c . $T/${k}1), gone or changed $(comm -23 <(sort $T/${k}0) <(sort $T/${k}1) | wc -l)"; done
run 4m
big() { for a in "R1 40,40 71 21" "P1 40,130 13 13" "P3 40,160 25 13"; do set -- $a; python3.12 -m fk game --file $B/oil_count.lua $a --sim $G; done; }
big > $T/c; run 8m; big >> $T/c; show "grown"
rm -r $T
