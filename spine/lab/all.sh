# where every bench stands, one line each: bash lab/all.sh
cd /c/fk/spine
bash now.sh 0 1 | grep -v "no-fuel" | cut -c1-150
for p in survey:vulcanus fulgora:fulgora gleba:gleba; do echo "${p#*:}: $(tail -n 1 /c/fk/.game/spine-${p%:*}/plays/.${p#*:}.log 2>/dev/null | cut -c1-150)"; done
echo "far ship: $(grep -a 'min d' $TMP/voyage.txt | tail -n 1 | cut -c1-175)"
