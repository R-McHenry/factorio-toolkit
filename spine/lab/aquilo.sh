# bash lab/aquilo.sh MINUTES: the Aquilo works on the bench: the west corner until it makes its own fuel, then the rest,
# the two lines and what ships would bring; then MINUTES more
cd /c/fk/spine; export PYTHONPATH=C:/fk; L='C:\fk\.game\spine-lab'
g() { python -m fk game --file "$@" --sim --folder $L; }
tiles() { for i in 1 2; do g out/$1_floor.lua; g lab/aquilo.lua floor | head -1; done; }
build() { python -m fk paste out/$1.fkp @0,0 on aquilo --sim --folder $L | tail -2 | cut -c1-400; }
watch() { for i in $(seq $(($1 / 3))); do python -m fk sim run 3m --folder $L > /dev/null; g lab/aquilo.lua look | grep "tower\|turbine\|jack\|frozen \|made" | tr '\n' ' ' | cut -c1-900; echo; done; }
g lab/aquilo.lua clear | tail -1
for t in aquilo aquilo_brine aquilo_fluorine; do tiles $t; done
build aquilo_west
python -m fk sim run 10s --folder $L > /dev/null
g lab/aquilo.lua feed | head -3
watch 24
for t in aquilo aquilo_brine aquilo_fluorine; do build $t; done
python -m fk sim run 10s --folder $L > /dev/null
g lab/aquilo.lua chests | tail -1
watch $1
g lab/aquilo.lua look
