#!/bin/bash
# waitt.sh MIN: returns when the play's clock passes MIN, or it ends
while :; do
 t=$(tail -c 3000 ts.txt | grep -o ' [0-9]*h[0-9]*m' | tail -1 | tr -d ' ' | sed 's/h/ /;s/m//')
 if [ -n "$t" ]; then set -- $1 $t; m=$((10#$2*60+10#$3)); [ $m -ge $1 ] && break; fi
 grep -q "^undone\|Traceback\|stopped at" ts.txt && break
 sleep 5
done
date +%T; tail -1 ts.txt | cut -c1-60
