#!/bin/bash
# look.sh MIN LUA WORDS [-- LUA WORDS ...]: the play's checkpoint nearest that minute on the bench (EliteDesk), read with my scripts. MIN 0: as it stands
export PYTHONPATH='C:\fk' Z=C:/Users/Admin/zybo/factorio-design/elitedesk/zfk.py B=C:/fk/.game/tern-bench; cd /c/fk/tern
m=$1; shift
# look.sh MIN@HHMM: of the older play whose text is ts_HHMM.txt
w=""; if [[ $m == *@* ]]; then h=${m#*@}; m=${m%@*}; f=ts_$h.txt; p=$(ls -t ts_*.txt | grep -A1 "^$f$" | tail -1); w="$(stat -c %Y $p) $(stat -c %Y $f)"; fi
if [ "$m" != 0 ]; then python $Z py ckpt.py $m zz $w; python $Z sim load zz --folder $B > /dev/null; fi
while [ $# -gt 0 ]; do a=(); while [ $# -gt 0 ] && [ "$1" != "--" ]; do a+=("$1"); shift; done; shift
 echo "== ${a[*]}"; f=${a[0]}; python $Z game --sim --folder $B --file $f.lua "${a[@]:1}"; done
