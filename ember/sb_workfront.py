"""Measure construction in actual inspection rectangles, without counting ghosts as built."""
import sys
from collections import Counter
from sb_site import load_site

ZONES={
    'metals': (82,24,121,66),
    'trunk': (122,46,263,67),
    'shops': (116,68,206,105),
    'circuits': (143,12,200,45),
    'science': (207,68,232,105),
    'launch': (233,13,263,45),
    'launch shops': (233,68,263,105),
    'midgame mall': (275,98,371,200),
    'iron pit': (274,-55,303,-44),
}
def report(record):
    tick,v=load_site(record)
    print(record,'read at',round(tick/3600,2),'min')
    ports=[(x,y) for (x,y,n),r in v.items() if n=='roboport' and r['doing']=='working']
    # Tile centres in construction range. Multi-tile objects on the boundary
    # can be reached even if the centre falls outside this approximation.
    pending=Counter()
    for (x,y,n),r in v.items():
        if x<82 or r['state']!='ghost':continue
        if any(-55<=x-i<55 and -55<=y-j<55 for i,j in ports):pending[n]+=1
    print('Near active ports, pending by type',pending.most_common(10))
    for title,(a,b,c,d) in ZONES.items():
        cells=[(n,r) for (x,y,n),r in v.items() if a<=x<=c and b<=y<=d]
        built=Counter(n for n,r in cells if r['state']=='standing')
        loaded=Counter(item for n,r in cells if 'belt' in n for _,item,q in r['holds'] if q)
        if not cells:continue
        print(f'{title:14} {sum(built.values()):4}/{len(cells):4}',
              'belts',built['transport-belt'],'AM2',built['assembling-machine-2'],
              'furnace',built['steel-furnace'],'arms',sum(q for k,q in built.items() if 'inserter' in k),
              'flow',','.join(loaded))
    print('ports',[(x,y,r['doing']) for (x,y,n),r in sorted(v.items())
                   if x>50 and n=='roboport' and r['state']=='standing'])
    print('guns',[(x,y,r['holds']) for (x,y,n),r in v.items()
                  if n=='gun-turret' and r['state']=='standing'])
def draw(record):
    from pathlib import Path
    tick,v=load_site(record)
    if not any(x>300 and y>110 for x,y,n in v):
        raise ValueError('Need an inspection including the eastern mall')
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1580" height="1490" font-family="Segoe UI, sans-serif">',
         '<rect width="100%" height="100%" fill="#101b25"/>']
    def label(x,y,msg,size=16,color='#d8e8ee'):
        out.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}">{msg}</text>')
    label(35,43,'KILNWAY    /    CONSTRUCTION AT %d:%02d:%02d' % (tick//216000,tick//3600%60,tick//60%60),25)
    label(820,42,'Installed',18,'#63e4c1')
    label(955,42,'Loaded belt',18,'#ffcb67')
    label(1120,42,'Working roboport',18,'#91bcff')
    label(1340,42,'Ghost',18,'#8094a4')
    def X(x):return 40+(x-75)*5
    def Y(y):return 80+(y+55)*5
    for x in range(80,371,20):
        out.append(f'<path d="M{X(x)} 78v1285" stroke="#20303d"/>')
        label(X(x)-6,1391,x,14,'#859eaf')
    sizes={'roboport':4,'steel-furnace':2,'electric-mining-drill':3,'splitter':1.5}
    for (x,y,n),r in sorted(v.items(),key=lambda kv:kv[1]['state']=='standing'):
        if x<75 or y< -55 or y>200:continue
        w=sizes.get(n,3 if n.startswith('assembling-machine') else 1)
        c='#42576a'
        if r['state']=='standing':
            c='#63e4c1'
            if 'belt' in n and r['holds']:c='#ffcb67'
            if n=='roboport' and r['doing']=='working':c='#91bcff'
        out.append(f'<rect x="{X(x)-(w-1)*2.5}" y="{Y(y)-(w-1)*2.5}" width="{w*5-0.7}" height="{w*5-0.7}" fill="{c}"/>')
    for title,(a,b,c,d) in ZONES.items():
        rows=[r for (x,y,n),r in v.items() if a<=x<=c and b<=y<=d]
        if not rows:continue
        count=sum(r['state']=='standing' for r in rows)
        txt=f'{title}  {count}/{len(rows)}'
        left=X(a)
        top=Y(b)-6 if b>=0 else Y(d)+23
        if title=='iron pit':top=Y(d)+27
        if title in ('science','launch shops','shops'):top=Y(d)+23
        if title=='circuits':left=X(152)
        if title=='trunk':top=Y(45)
        if title=='shops':left=X(125)
        out.append(f'<rect x="{left-3}" y="{top-16}" width="{len(txt)*8+7}" height="21" fill="#101b25" opacity=".9"/>')
        label(left,top,txt,15)
    label(40,1445,'Physical inspection    /    Installed entities ÷ observed entities in each district. Unissued recipes excluded. Horizontal scale in tiles.',18)
    Path('Kilnway-build.svg').write_text('\n'.join(out+['</svg>']),encoding='utf8')

if __name__=='__main__':
    for record in sys.argv[1:]:
        if record!='--map':
            report(record)
            if '--map' in sys.argv:draw(record)
