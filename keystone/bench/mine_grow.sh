#!/usr/bin/env bash
# Growing a mine while it runs: a strip of 3, then the same pasted as 8, then a second strip pasted 7 rows below.
# mine_grow.sh FOLDER   (a game mine_bench.sh has set up). Every entity that stood must still stand, unchanged.
. $HOME/e; export FK_HINDSIGHT=off FK_CHECKPOINT_HOURS=1; G="--folder .game/$1"; H=keystone/bench
run() { python3.12 -m fk sim run $1 $G >/dev/null; }
g() { python3.12 -m fk game --file $H/$1 ${@:2} --sim $G < /dev/null; }
drills() { echo "-- $1"; python3.12 -m fk game 'local s=game.surfaces.nauvis local t,n={},0 for k,v in pairs(defines.entity_status) do t[v]=k end local c={} for _,e in pairs(s.find_entities_filtered{type="mining-drill",area={{300,30},{370,70}}}) do n=n+1 c[t[e.status]]=(c[t[e.status]] or 0)+1 end local o="drills="..n for k,v in pairs(c) do o=o.." "..k..":"..v end local left=0 for _,e in pairs(s.find_entities_filtered{type="resource",area={{300,30},{370,70}}}) do left=left+e.amount end rcon.print(game.tick.." "..o.." ore-left="..left)' --sim $G; }
python3.12 $H/mine_make.py strip 3 | grep complete; python3.12 $H/mine_make.py strip 8 | grep complete
g ground.lua 300,40 60 16; g mine_ore.lua iron-ore 300,40 58 14 2000
python3.12 -m fk paste .game/mod/mine-strip-3.fkp @300,40 --sim $G | tail -1; g mine_drain.lua 300,40; run 1m; drills "3 segments"; run 1m; drills "3 segments, a minute on"
g stamp.lua 300,40 58 14 > /tmp/claude-0/s/777101255668/scratchpad/mine_s0
python3.12 -m fk paste .game/mod/mine-strip-8.fkp @300,40 --sim $G | tail -1; run 1m; drills "8 segments"; run 1m; drills "8 segments, a minute on"
g stamp.lua 300,40 58 14 > /tmp/claude-0/s/777101255668/scratchpad/mine_s1
echo "stood $(grep -c . /tmp/claude-0/s/777101255668/scratchpad/mine_s0), gone or changed $(comm -23 <(sort /tmp/claude-0/s/777101255668/scratchpad/mine_s0) <(sort /tmp/claude-0/s/777101255668/scratchpad/mine_s1) | wc -l)"
python3.12 $H/mine_make.py field 8,8 | grep complete; python3.12 -m fk paste .game/mod/mine-field-8-8.fkp @300,40 --sim $G | tail -1; run 1m; drills "second strip"; run 1m; drills "second strip, a minute on"
g stamp.lua 300,40 58 14 > /tmp/claude-0/s/777101255668/scratchpad/mine_s2
echo "stood $(grep -c . /tmp/claude-0/s/777101255668/scratchpad/mine_s1), gone or changed $(comm -23 <(sort /tmp/claude-0/s/777101255668/scratchpad/mine_s1) <(sort /tmp/claude-0/s/777101255668/scratchpad/mine_s2) | wc -l)"
rm /tmp/claude-0/s/777101255668/scratchpad/mine_s0 /tmp/claude-0/s/777101255668/scratchpad/mine_s1 /tmp/claude-0/s/777101255668/scratchpad/mine_s2
