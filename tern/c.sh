#!/bin/bash
# c.sh SCRIPT: compile a make script and print only what is wrong
export PYTHONPATH='C:\fk'
python -m fk compile $1 2>&1 | grep -E "OVERLAP|POLE|verdict [^c]|FIND|^   |Err|ELAB|JOIN|Trace|LINE|WIRE|broken|DUP|refused|^[a-z_]*, line" ; echo "compiled $1"
