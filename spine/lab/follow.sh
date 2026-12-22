# bash lab/follow.sh SHIP BENCH TIMES [WAIT]: a line of lab/ship.lua every WAIT seconds of ours, into $TMP/follow-SHIP.txt
export PYTHONPATH=C:/fk; cd /c/fk/spine
for i in $(seq $3); do python -m fk game --file lab/ship.lua $1 --sim --folder "C:\\fk\\.game\\spine-$2" 2>&1 | cut -c1-300; sleep ${4:-5}; done > $TMP/follow-$1.txt
