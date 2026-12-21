"""Overlay field evidence on later design footprints. Hover over a district for details."""
from pathlib import Path
import json,sys
from collections import Counter
from sb_site import load_site
from fk.api import Catalog,read_layout
record=sys.argv[1]
tick,v=load_site(record)
raw=Path('../.game/ember/plays',record+'.jsonl')
obs=[json.loads(l) for l in raw.open() if 'kw_range.lua' in l and 'hostiles' in l]
survey=json.loads(obs[-1]['changed']['lines'][0])
out=['<svg width="1710" height="1160" viewBox="0 0 1710 1160" xmlns="http://www.w3.org/2000/svg" font-family="Segoe UI,sans-serif"><rect width="100%" height="100%" fill="#0d1923"/>']
def label(x,y,t,size=17,c='#dfecf5'):
    out.append(f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}">{t}</text>')
def dot(x,y,c,w=3,h=3):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>')
def X(x):return 40+3*(x+25)
def Y(y):return 170+3*(y+55)
label(40,52,'KILNWAY   /   Field inspection and expansion plan',30)
label(40,88,'Nauvis    •    %02d:%02d:%02d    •    Each grid interval is 50 tiles'%(tick//216000,tick//3600%60,tick//60%60))
for i,(c,t) in enumerate([('#54d8b4','Standing'),('#4c657b','Ghost'),('#edb667','Future order'),('#a2dd64','Uranium')]):
    dot(950+175*i,68,c,14,14);label(973+175*i,82,t)
for x in range(0,451,50):
    dot(X(x),154,'#21323f',1,805)
    label(X(x)-7,145,x,14,'#8eabbc')
for y in range(-50,201,50):
    dot(30,Y(y),'#21323f',1440,1)
for x,y,q in survey['ore']:dot(X(x),Y(y),'#a2dd64')
for x,y in survey['wet']:
    if y<204:dot(X(x),Y(y),'#234567')
for x,y in survey['cliffs']:
    if y<204:dot(X(x)-5,Y(y)-5,'#7d5552',10,10)
cat=Catalog.load()
for n in ['kw_processors','kw_propellant','kw_chipfeed','kw_berth','kw_academy','kw_packsteel','kw_goldfeed','kw_quarryfeed','kw_framefeed','kw_chipacid','kw_frames','kw_violetfeed','kw_purple','kw_yellow','kw_pitchblende','kw_isotopes','kw_cells']:
    lay=read_layout(n+'.fkp')
    for e in lay.entities.values():
        for x,y in lay.cells(cat,e):dot(X(x),Y(y),'#edb667',2.6,2.6)
for (x,y,n),r in sorted(v.items(),key=lambda kv:kv[1]['state']=='standing'):
    if x< -22 or x>450 or y>200:continue
    w={'roboport':4,'steel-furnace':2,'stone-furnace':2,'lab':3,'electric-mining-drill':3,'gun-turret':2}.get(n,3 if 'assembling' in n else 1)
    c='#54d8b4' if r['state']=='standing' else '#4c657b'
    dot(X(x-w//2),Y(y-w//2),c,3*w-.4,3*w-.4)
for x,y,t in [(3,108,'Starter'),(74,17,'Smelting'),(137,6,'Circuits'),(139,115,'Quarry feeds'),(192,153,'Frames'),(216,163,'Yellow + purple'),(284,68,'Launch'),(315,96,'Mall'),(398,45,'Fuel cycle')]:
    label(X(x),Y(y),t,15)
dot(1490,127,'#162b3a',195,822)
label(1506,162,'North front',20)
label(1506,190,'Survey + orders',15)
for x,y,n in survey['hostiles']:
    if y< -80:dot(1500+x,240+(y+315)*2,'#f57766',6,6)
for key in ['kw_northclaim','kw_wave_scout','kw_wave_near','kw_wave_far']:
    lay=read_layout(key+'.fkp')
    for e in lay.entities.values():
        x,y=lay.xy(e)
        w=5 if e.name=='roboport' else 1.6
        dot(1500+x,240+(y+315)*2,'#edb667' if e.name=='land-mine' else '#9eb9e2',w,w)
for i,s in enumerate(['Red   /   hostile','Gold   /   mine','Blue   /   relay','', 'Three targets','50 mines each','No confirmed','clears yet']):
    label(1508,669+29*i,s,16)
for i,(title,a,b,c,d) in enumerate([('Smelting',82,24,121,66),('Trunk',122,46,263,67),('Shops',116,68,206,105),('Circuits',143,12,200,45),('Chemical science',207,68,232,105)]):
    z=Counter(r['state'] for (x,y,n),r in v.items() if a<=x<=c and b<=y<=d)
    label(40+i*325,1022,title,20)
    label(40+i*325,1062,f"{z['standing']} / {sum(z.values())} installed",22,'#54d8b4')
label(40,1124,'Counts include observed standing entities and ghosts only. Gold layouts are compiled designs. The north inset uses a separate scale.',17,'#94aebf')
Path('Kilnway-frontier.svg').write_text('\n'.join(out+['</svg>'])+'\n',encoding='utf8')
