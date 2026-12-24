#!/bin/bash
# one game, one job at a time: ./queue.sh LOGNAME command...   (waits for the lock)
. ./env.sh; log=results/$1.log; shift; exec flock .game.lock "$@" > $log 2>&1
