# where every game of ours stands: bash lab/all.sh    (the run's last lines and alerts, each bench's clock and last line)
cd /c/fk/spine; export PYTHONPATH=C:/fk
bash now.sh 0 1 2>/dev/null | grep -v "no-fuel" | cut -c1-230
for p in survey:vulcanus fulgora:fulgora gleba:gleba lab:aquilo; do
  f=/c/fk/.game/spine-${p%:*}; s=$(python -m fk sim status --folder C:/fk/.game/spine-${p%:*} 2>/dev/null | grep -o "running [0-9]* s.*at [0-9hms]*" | head -1)
  [ -n "$s" ] && echo "${p#*:}: ${s##*at } | $(tail -n 1 $f/plays/.${p#*:}.log | cut -c1-150)"
done
