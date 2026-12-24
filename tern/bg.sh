#!/bin/bash
# bg.sh OUT PLAN ITEMS [args]: t.sh writing to OUT
o=$1; shift; bash t.sh "$@" > $o 2>&1; echo done >> $o
