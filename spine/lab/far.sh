# the far ship from nothing, off on its timetable, its log in $TMP/voyage.txt: bash lab/far.sh MINUTES
cd /c/fk/spine; export PYTHONPATH=C:/fk L='C:\fk\.game\spine-lab'
while python -m fk sim status --folder $L | grep -q "run .* running"; do sleep 2; done
bash lab/albatross.sh > $TMP/alb.txt 2>&1
python -m fk game --file lua/route.lua name=albatross "nauvis:ice>120,carbon>200,rocket>2200,firearm-magazine>450" "fulgora:ice>200,carbon>200,firearm-magazine>400" "aquilo:ice>200,firearm-magazine>450,rocket>300" --sim --folder $L >> $TMP/alb.txt 2>&1
bash lab/voyage.sh $1 > $TMP/voyage.txt 2>&1
