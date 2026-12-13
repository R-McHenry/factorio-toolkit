#!/bin/bash
# batch.sh: each line "name rates asks": generate, route at round 1, measure
export FK_FACTORIO="C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe"
while read n r a; do
  [ -z "$n" ] && continue
  python gen.py $n "$r" "$a"
  python route.py x 1 none des/$n.fkp des/$n/design.fk > des/$n.route.log 2>&1
  python meas2.py des/$n/design.fk des/$n.fkp none > des/$n.meas.log 2>&1
  echo "$n S=$r A=$a judge: $(grep ' R:' des/$n.route.log | awk '{print $2"="$5}' | tr '\n' ' ')"
  echo "$n        game: $(grep -E '^(p|c)[0-9]' des/$n.meas.log | awk '{printf "%s=%.3f ", $1, $4}') $(tail -n1 des/$n.meas.log)"
  echo "$n hands: $(grep '^e ~' des/$n.fkp | grep inserter | awk '{print $3"@"$4}' | tr '\n' ' ')"
done
