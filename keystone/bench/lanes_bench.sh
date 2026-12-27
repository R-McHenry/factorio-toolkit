#!/usr/bin/env bash
# Join and Tap in the planner's game, every case: lanes_bench.sh FOLDER (under .game/; about FOLDER's life, delete it after)
. $HOME/e; export FK_HINDSIGHT=off
python3.12 keystone/bench/lanes_bench.py $1
