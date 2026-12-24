# the works on Vulcanus cut for the walk; the foundries apart (there are none before the works make them)
export PYTHONPATH='C:\\fk'; cd /c/fk/tern
python pieces.py b_v1 125 20 v1 skip=foundry
python - <<'P'
from fk.api import *
l=read_layout('out/b_v1.fkp'); write_layout(l._replace(entities={k:e for k,e in l.entities.items() if e.name=='foundry'},wires=()),'out/v1f.fkp')
P
