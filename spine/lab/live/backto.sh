# backto.sh HOUR S: the main run goes on from its newest valid checkpoint before HOUR: the later ones are put aside on both machines first (the laptop's copy is what again.sh sends)
Z=C:/Users/Admin/zybo/factorio-design/elitedesk/zfk.py; C=.game/spine/checkpoints; cd /c/fk/spine
python $Z sim stop --folder C:/fk/.game/spine | head -1 | cut -c1-120; sleep 4; python $Z end spine > /dev/null 2>&1
scp -q lab/live/aside.py zach:aside.py; python $Z sh "python3 ~/aside.py $1 ~/fk/$C; rm ~/aside.py"; python lab/live/aside.py $1 C:/fk/$C
bash lab/live/again.sh $2
