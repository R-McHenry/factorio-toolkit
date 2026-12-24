# BENCH ONLY: every later part at once on a saved base, biters cleared every two minutes, for MIN minutes
cd /c/fk/tern; export PYTHONPATH='C:\fk' B='C:\fk\.game\tern-bench'
g(){ timeout 60 python -m fk game --sim --folder "$B" --file "$@"; }
timeout 100 python -m fk sim load $1 --folder "$B" >/dev/null 2>&1; g gen_e2.lua
for p in b_yard b_bots b_adv b_port2 b_efe b_est b_mid b_road b_depot b_heavy b_rkt b_cab3 b_pu b_pw b_eci b_insreq b_labs3 b_silo b_cir2 b_fuelc b_rf2; do timeout 60 python -m fk paste out/$p.fkp @0,0 --sim --folder "$B" >/dev/null 2>&1; done
for f in givemod benchtech; do g $f.lua; done
for p in m_adv m_eng m_blue m_plast m_lds m_fuel; do timeout 60 python -m fk paste out/$p.fkp @0,0 ghosts --sim --folder "$B" >/dev/null 2>&1; done; g benchall.lua
for i in $(seq 1 $2); do timeout 300 python -m fk sim run 120s --folder "$B" >/dev/null; g noenemy.lua; done
