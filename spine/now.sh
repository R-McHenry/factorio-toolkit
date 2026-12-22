# where the play stands: bash now.sh [cells per alert]
cd /c/fk/spine; export PYTHONPATH=C:/fk G='C:\fk\.game\spine'
python -m fk sim status --folder $G | head -1 | cut -c1-120
python -m fk alerts --sim --folder $G --cells ${1:-6} | cut -c1-210
grep "^\[" /c/fk/.game/spine/plays/spine.log | grep -v "  research " | tail -${2:-4} | cut -c1-110
grep -o '"msg": "[^"]*not pasted[^"]*"[^}]*"where": "[^"]*"' /c/fk/.game/spine/plays/spine.jsonl | sed 's/"msg": "//; s/", "step.*"where": "/ @/' | sort | uniq -c | cut -c1-200
