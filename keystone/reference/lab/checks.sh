. $HOME/e; python3.12 keystone/lab/haves.py | tail -3; python3.12 keystone/lab/made.py | grep "NEVER\|MET AT ONCE"; python3.12 keystone/lab/techcheck.py | tail -1; python3.12 keystone/lab/limits.py run.plan full | tail -8; python3.12 -m fk sim play keystone/run.plan --check | tail -1
python3.12 keystone/lab/luacheck.py run.plan ${1:-full}
