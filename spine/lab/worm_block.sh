# bench: clear, spider at $1 $2, block at $3 $4 of $5 x $6 turrets with $7; then watch territory $8 for $9 steps of 9 s
cd /c/fk/spine; export PYTHONPATH=C:/fk L='C:\fk\.game\spine-lab'
python -m fk game 'local s=game.surfaces.vulcanus for _,e in pairs(s.find_entities_filtered{force="player"}) do if e.valid and e.name~="character" then e.destroy() end end rcon.print("ok")' --sim --folder $L
python -m fk game --file lab/worm.lua $1 $2 --sim --folder $L >/dev/null; python -m fk game --file lab/worm_guns.lua $3 $4 $5 $6 $7 --sim --folder $L
for i in $(seq 1 $9); do python -m fk sim run 9s --folder $L >/dev/null 2>&1; o=$(python -m fk game --file lab/worm_state.lua $8 --sim --folder $L); q=$(python -m fk game --file lab/worm_run.lua --sim --folder $L); echo "$o $q" | tr '\n' ' ' | cut -c1-190; echo; done
