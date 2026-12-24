#!/bin/bash
# s.sh END: remakes the plan and plays it on the main planner, from the last checkpoint that still fits
export PYTHONPATH='C:\fk' G='C:\fk\.game\tern'
python make_plan.py || exit 1; sed "s/^end +.*/end +$1/" tern.plan > ts.plan; python -u play.py ts.plan > ts.txt 2>&1
