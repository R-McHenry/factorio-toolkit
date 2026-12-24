# bench: raidr.sh SAVE "x,y n;x,y n;...": the rocket raid stop by stop, n looks of six seconds each; the spider whole and armed first
cd /c/fk/tern; export PYTHONPATH='C:\fk'; B='C:\fk\.game\tern-bench'
g(){ timeout 100 python -m fk game --sim --folder "$B" --file "$@"; }
timeout 60 python -m fk sim load $1 --folder "$B" | tail -1; g heal.lua x; g arm.lua 200
IFS=';' read -ra S <<< "$2"; for q in "${S[@]}"; do set -- $q; g ../fk/library/spider.lua go $1 >/dev/null; for i in $(seq 1 30); do timeout 60 python -m fk sim run 2s --folder "$B" >/dev/null; if g ../fk/library/spider.lua state | grep -q '"arrived":true'; then break; fi; done; for i in $(seq 1 $2); do timeout 60 python -m fk sim run 6s --folder "$B" >/dev/null; g rk2.lua x; done; done
