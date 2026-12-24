#!/bin/bash
# mk.sh SCRIPT...: compile make scripts in order; stops at the first that does not finish, and says so
export PYTHONPATH='C:\fk'
python ents_gen.py || exit 1
for f in "$@"; do
  s=$(date +%s%N); touch out/.stamp
  python -m fk compile make_$f.py > c_$f.txt 2>&1; r=$?
  grep "verdict [^c]\|OVERLAP\|POLE\|LINE\|APART\|JOIN\|ELAB\|poles gone\|^fk compile\|rror" c_$f.txt | cut -c1-500
  if [ $r != 0 ] || grep -q "^fk compile:\|Traceback" c_$f.txt; then echo "*** make_$f FAILED (exit $r)"; exit 1; fi
  [ out/$f.world -nt out/.stamp ] || { echo "*** make_$f wrote no world"; exit 1; }
  echo "make_$f ok"
done
