# the first worm of Vulcanus on the survey bench, from the spider's landing, a look each ten seconds: bash lab/duel.sh END LOOKS
cd /c/fk/spine; export PYTHONPATH=C:/fk D='C:\fk\.game\spine-survey'
rm -f $(python - <<'P'
import json,glob
print(" ".join(f.replace("\\","/") for f in glob.glob("C:/fk/.game/spine-survey/checkpoints/play-*.json") if json.load(open(f))["tick"]>905000))
P
)
AGAIN=1 bash lab/landing.sh vulcanus $1 1 | tail -n 1 | cut -c1-100
for i in $(seq 1 $2); do python -m fk game --file lab/fight.lua -62,-138 --sim --folder "$D" 2>&1 | cut -c1-200 | tr '\n' '|'; echo; python -m fk sim run 10s --folder "$D" >/dev/null; done
