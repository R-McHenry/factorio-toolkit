# bench.sh: follows the last studies on the bench; ends when they are done, or when nothing moved for ten looks. bench.sh TECH
cd /c/fk/spine; Z=C:/Users/Admin/zybo/factorio-design/elitedesk/zfk.py; last=x; still=0
while sleep 60; do
  python $Z game --file lab/live/packs.lua x --sim --folder C:/fk/.game/spine-survey > /dev/null 2>&1
  now=$(python $Z game "local f=game.forces.player rcon.print(string.format('%s %s %.3f', tostring(f.technologies['$1'].researched), tostring(f.current_research and f.current_research.name), f.research_progress))" --sim --folder C:/fk/.game/spine-survey 2>&1 | tail -1)
  case "$now" in true*) echo "done: $now"; exit;; esac
  if [ "$now" = "$last" ]; then still=$((still+1)); else still=0; last=$now; fi
  if [ $still -ge 10 ]; then echo "stands still: $now"; exit; fi
done
