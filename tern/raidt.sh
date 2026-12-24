# bench: raidt.sh SAVE EXTRA_ROBOTS "x,y part;x,y part;..." : the raid step by step, a line each three seconds
cd /c/fk/tern; export PYTHONPATH='C:\fk'; B='C:\fk\.game\tern-bench'
g(){ timeout 100 python -m fk game --sim --folder "$B" --file "$@"; }
r(){ timeout 100 python -m fk sim run $1 --folder "$B" >/dev/null; }
timeout 60 python -m fk sim load $1 --folder "$B" | tail -1
[ "$2" != 0 ] && g xrob.lua $2
IFS=';' read -ra S <<< "$3"; for q in "${S[@]}"; do set -- $q; g ../fk/library/spider.lua go $1 >/dev/null; for i in 1 2 3 4 5 6 7 8 9 10 11 12; do r 3s; if g ../fk/library/spider.lua state | grep -q '"arrived":true'; then break; fi; done
 if [ "$2" != - ]; then python -m fk paste out/mines_$2.fkp @0,0 ghosts --sim --folder "$B" >/dev/null 2>&1; fi
 for i in $(seq 1 ${3:-6}); do r 3s; g raidst.lua | cut -c1-420; done; done
