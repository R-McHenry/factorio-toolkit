# the far ship from nothing, off on its timetable, its log in $TMP/voyage.txt: bash lab/far.sh MINUTES
cd /c/fk/spine; export PYTHONPATH=C:/fk L='C:\fk\.game\spine-lab'
bash lab/albatross.sh > $TMP/alb.txt 2>&1
python -m fk game --file lua/route.lua name=albatross "nauvis:ice>120,carbon>250,iron-ore>400,rocket>350,firearm-magazine>250" "fulgora:ice>200,carbon>250,iron-ore>400,firearm-magazine>200" "aquilo:ice>250,quiet>600" --sim --folder $L >> $TMP/alb.txt 2>&1
bash lab/voyage.sh $1 > $TMP/voyage.txt 2>&1
