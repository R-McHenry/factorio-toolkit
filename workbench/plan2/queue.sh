cd /home/user/work/plan2
while kill -0 16153 2>/dev/null; do sleep 1; done
B=$(../timeplan/venv/bin/python -c "
import json
F=['old/x_kinds.json','x_kinds1.json','x_kinds2.json','x_plain1.json','x_plain2.json']
print(min(F,key=lambda f: json.load(open(f))['total']))"); echo "lead $B"
bash q_base.sh $B & bash q_sat.sh & wait; echo done
