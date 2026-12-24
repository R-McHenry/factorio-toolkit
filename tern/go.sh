#!/bin/bash
# go.sh: plays ts.plan as it lies, on the main planner, from the last checkpoint that still fits
export PYTHONPATH='C:\fk'; python -u play.py ts.plan > ts.txt 2>&1
