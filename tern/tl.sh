#!/bin/bash
# tl.sh FILE: when each part was pasted
grep "tick" $1 | grep "paste out/[obl]_" | sed 's/^\[ *[0-9]*\] *//' | awk '{print $1, $5}' | sed 's/\[//; s/out\///; s/.fkp//' | tr '\n' ';'; echo
