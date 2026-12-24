#!/bin/bash
# be.sh END: tern.plan as it is now, played on the bench beside the main planner (its own folder and name)
export PYTHONPATH='C:\fk' GF='C:\fk\.game\tern-bench'
python make_plan.py && sed 's/^end +.*//' tern.plan > be.plan; echo "on sample repeat 15s when time >= 3m20s do game --file mk.lua
end +$1" >> be.plan; python -u play_b.py be.plan > be.txt 2>&1; echo done >> be.txt
