#!/bin/bash
# run.sh PLAN [args]: play and print without the carry lines
export PYTHONPATH='C:\fk' G='C:\fk\.game\tern'
python -m fk sim play "$1" --folder "$G" "${@:2}" 2>&1 | grep -v "carry" | cut -c1-260
