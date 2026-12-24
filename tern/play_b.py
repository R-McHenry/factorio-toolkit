"""play.py PLAN [--fresh] [--look TICKS] [--from SAVE]: `fk sim play` with a finer look at the game
(default 5 game seconds), so the crowded first minutes do not wait on a 10 s look. Leaves out carry lines."""
import sys, os
import fk.api as api, fastlook
from fk.planner import game as pgame
G=os.environ.get('GF',r'C:\fk\.game\tern')
a=sys.argv[1:]; look=int(a[a.index('--look')+1]) if '--look' in a else 300
name=a[0]; g=pgame.attach(G); text=open(name,encoding='utf-8').read()
if '--from' in a:
    text='\n'.join('from '+a[a.index('--from')+1] if l.startswith('from ') else l for l in text.split('\n'))
if '--end' in a:
    text='\n'.join('end '+a[a.index('--end')+1] if l.startswith('end ') else l for l in text.split('\n'))
def echo(l):
    if 'carry' not in l and 'turn @' not in l: print(l[:260],flush=True)
base=os.path.splitext(os.path.basename(name))[0]
rec=api.play(text,g,record=os.path.join(G,'plays',base+'.jsonl'),resume='--fresh' not in a,echo=echo,base_dir=os.path.dirname(os.path.abspath(name)),folder=G,look=look)
for u in rec.undone: print('undone:',u[:200])
