# again.sh S: the run goes on from its newest valid checkpoint with the folder as it is now. S/run/spine keeps a copy of what plays, for back.py.
# The games run on another machine: zfk.py is fk with that machine's games (its own notes say how), and its bg plays from a copy it makes there.
S=$1; Z=C:/Users/Admin/zybo/factorio-design/elitedesk/zfk.py; G="--folder C:/fk/.game/spine"; cd /c/fk/spine
python $Z sim stop $G | head -1 | cut -c1-160; sleep 4; python $Z end spine > /dev/null 2>&1
rm -rf $S/run/spine; mkdir -p $S/run; cp -r /c/fk/spine $S/run/spine
python $Z pull spine | tail -1; PYTHONPATH=C:/fk python $Z bring spine.plan spine      # the laptop keeps every checkpoint, the other machine only its own
python $Z sim start $G | cut -c1-120; python $Z bg spine py lab/run.py spine.plan $G --every 30; sleep 12; python $Z log spine 3 | cut -c1-160
