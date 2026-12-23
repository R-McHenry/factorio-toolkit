# again.sh S [old files to keep in the snapshot...]: the run goes on from its newest valid checkpoint with the folder as it is now
S=$1; shift; export PYTHONPATH=C:/fk
python -m fk sim stop --folder "C:/fk/.game/spine" | head -1 | cut -c1-160; sleep 4
mkdir -p $S/keep; for f in "$@"; do cp $S/run/spine/out/$f $S/keep/$f; done
find /c/fk/.game/spine/checkpoints -name 'play-*.json' -mmin +2800 -delete; find /c/fk/.game/spine/planner/write/saves -name 'play-*.zip' -mmin +2800 -delete
rm -rf $S/run/spine; cp -r /c/fk/spine $S/run/spine; for f in "$@"; do cp $S/keep/$f $S/run/spine/out/$f; done
(bash $TMP/go.sh $S > /dev/null 2>&1 &)
