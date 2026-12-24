cd /home/user/work/timeplan
(ACT=0 INFRA=none timeout 900 venv/bin/python free.py s_zero.json 30 400 p_zero2.json > p_zero2.out 2>&1; ACT=0 INFRA=none venv/bin/python drills.py p_zero2.json) & (ACT=0.0167 INFRA=lean timeout 900 venv/bin/python free.py s_tick.json 30 400 p_tick2.json > p_tick2.out 2>&1; ACT=0.0167 INFRA=lean venv/bin/python drills.py p_tick2.json) &
wait
