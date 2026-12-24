#!/bin/bash
# s1.sh SCRIPT END: a play of the plan another script writes, on the main planner
export PYTHONPATH='C:\fk'; python $1; sed 's/^end +.*//' tern.plan > ts.plan; echo "on sample repeat 15s when time >= 3m20s do game --file mk.lua
end +$2" >> ts.plan; python make_plan.py; python -u play.py ts.plan > ts.txt 2>&1
