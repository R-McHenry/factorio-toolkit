#!/bin/bash
# late.sh END: the frozen plan late.plan on the main planner, for looking ahead while the opening is worked on
export PYTHONPATH='C:\fk' G='C:\fk\.game\tern'
sed 's/^end +.*//' late.plan > ts.plan; echo "on sample repeat 15s when time >= 3m20s do game --file mk.lua
end +$1" >> ts.plan; python -u play.py ts.plan > ts.txt 2>&1; echo done >> ts.txt
