# bash lab/redo.sh SURFACE MINUTES FILE ...: clears the bench's surface of what is built, pastes the files free, runs and reports
cd /c/fk/spine; export PYTHONPATH=C:/fk; L='C:\fk\.game\spine-lab'; S=$1; M=$2; shift 2
python -m fk game "local s=game.surfaces.$S for _,e in pairs(s.find_entities_filtered{force='player'}) do e.destroy() end for _,e in pairs(s.find_entities_filtered{name='item-on-ground'}) do e.destroy() end rcon.print('clear')" --sim --folder $L
for f in "$@"; do python -m fk paste out/$f.fkp @0,0 on $S --sim --folder $L | tail -2 | cut -c1-300; done
python -m fk sim run ${M}m --folder $L > /dev/null
python -m fk game --file lab/outpost.lua $S --sim --folder $L; python -m fk game --file lab/flows.lua $S --sim --folder $L
