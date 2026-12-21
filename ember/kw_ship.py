"""Three ship stamps relative to a platform hub at (0,0). Science and drive are alternatives."""
from pathlib import Path
from collections import Counter
from html import escape
from fk.api import Catalog,read_layout
from spine_build import Parts
cat=Catalog.load()

def arm(p,x,y,d,item=None):
    if item:d+=' filters=\'[{"index":1,"name":"'+item+'"}]\' use_filters=true'
    p.put('inserter',x,y,d)

def ship():
    p=Parts()
    # Collectors occupy the leading edge. Each crusher returns its products to the hub.
    for x,t in [(-3,'oxide'),(0,'metallic'),(3,'carbonic')]:
        p.put('asteroid-collector',x,-11,'N')
        arm(p,x,-9,'N',t+'-asteroid-chunk')
        p.put('crusher',x,-7,'N recipe='+t+'-asteroid-crushing')
        arm(p,x,-5,'N')
    for x,i,d,r in [(-7,-5,'E','W'),(6,4,'W','E')]:
        p.put('electric-furnace',x,-1)
        arm(p,i,-2,d,'iron-ore')
        arm(p,i,-1,r)
    p.put('assembling-machine-2',6,2,'recipe=firearm-magazine')
    arm(p,4,1,'W','iron-plate')
    arm(p,4,2,'E')
    # Separate ammo feeds, with three pairs per side.
    for x,d in [(-5,'E'),(4,'W')]:arm(p,x,-3,d,'firearm-magazine')
    p.row(-10,-6,-3,'W')
    p.row(5,9,-3)
    for x in (-11,10):
        p.col(x,-11,-3,'N')
        for y in (-11,-8,-5):
            arm(p,x-1,y,'E')
            arm(p,x+1,y,'W')
            p.put('gun-turret',x-2,y)
            p.put('gun-turret',x+3,y)
    for x in (-11,-8,9,12):
        for y in range(2,21,3):p.put('solar-panel',x,y)
    for x in (-11,9,12):p.put('solar-panel',x,-1)
    p.save('kw_hull')
    p=Parts()
    for x,item in [(-4,'ice'),(-3,'iron-plate'),(3,'carbon')]:
        arm(p,x,4,'N',item)
        p.row(x,x,5,'S' if x<0 else 'E')
    p.col(4,5,5,'S')
    p.col(3,22,22,'S')
    p.row(-5,3,23,'W')
    p.col(-6,2,23,'N')
    arm(p,-5,2,'W','space-science-pack')
    p.save('kw_whitebus')
    # Refit after banking white science. Melt ice upward, split water to both plants.
    p=Parts()
    for x,item,recipe in [(-3,'carbon','thruster-fuel'),(0,'ice','ice-melting'),(3,'iron-ore','thruster-oxidizer')]:
        arm(p,x,4,'N',item)
        p.put('chemical-plant',x,6,('S' if x==0 else 'N')+' recipe='+recipe)
    for x in (-2,-1,1,2):p.put('pipe',x,4)
    for x in (-3,2):
        for y in (9,10,11):p.put('pipe',x,y)
    p.put('pipe',-2,8)
    p.put('pipe',-2,9)
    p.put('pipe',2,8)
    p.put('thruster',0,13,'N')
    p.save('kw_drive')

def verify():
    rows=['<svg xmlns="http://www.w3.org/2000/svg" width="1410" height="980" font-family="Segoe UI,sans-serif"><rect width="100%" height="100%" fill="#0e1a27"/>']
    def label(x,y,s,size=16):
        rows.append(f'<text x="{x}" y="{y}" fill="#e8f4ff" font-size="{size}">{escape(s)}</text>')
    label(35,42,'NAUVIS   /   First platform and Vulcanus refit',27)
    palette={'solar-panel':'#355085','space-platform-hub':'#866acc','crusher':'#e79463','asteroid-collector':'#f4cc72',
        'gun-turret':'#da6966','assembling-machine-2':'#43bc9b','electric-furnace':'#ca8955','chemical-plant':'#38b0cd','thruster':'#eb9b44','pipe':'#79d4e4','transport-belt':'#657588'}
    for j,deck in enumerate([[('kw_whitebus',0,0),('kw_orbit',-4,6)],[('kw_drive',0,0)]]):
        left=44+690*j
        label(left,82,['01   Orbit   /   white science','02   Transit   /   propulsion'][j],21)
        cells={}
        def add(n,x,y,d,recipe=''):
            foot=cat.cells(n,(x,y),d)
            for q in foot:
                if q in cells:raise ValueError((q,cells[q],n))
                cells[q]=n
            a,b=min(foot)
            c,f=max(foot)
            color=palette.get(n,'#f1df93')
            u,v=left+21*(a+14),106+21*(b+12)
            rows.append(f'<g><title>{escape(recipe or n)} ({x},{y})</title><rect x="{u}" y="{v}" width="{(c-a+1)*21-2}" height="{(f-b+1)*21-2}" rx="3" fill="{color}"/>')
            if n=='space-platform-hub':label(u+59,v+90,'HUB',21)
            if n in ('transport-belt','inserter','long-handed-inserter'):
                rot=(d*22.5+(180 if 'inserter' in n else 0))%360
                rows.append(f'<path d="M-5 3L0 -4L5 3" transform="translate({u+9} {v+9}) rotate({rot})" fill="none" stroke="#162334" stroke-width="2"/>')
            rows.append('</g>')
        add('space-platform-hub',0,0,0)
        for key,dx,dy in [('kw_hull',0,0)]+deck:
            l=read_layout(key+'.fkp')
            for e in l.entities.values():
                x,y=l.xy(e)
                add(e.name,x+dx,y+dy,l.dir(e) or 0,dict(e.attrs).get('recipe',''))
        standing={(x,y) for x in range(-5,5) for y in range(-5,5)}
        todo=set(cells)-standing
        count=len(todo)
        while todo:
            edge={(x,y) for x,y in todo if any(q in standing for q in [(x-1,y),(x+1,y),(x,y+1),(x,y-1)])}
            if not edge:raise ValueError(('island',sorted(todo)[:8]))
            standing.update(edge)
            todo-=edge
        print('phase',j+1,count,'additional occupied tiles')
        label(left,898,f'{count} occupied tiles beyond starter deck   /   12 gun positions   /   31 panels')
    label(44,943,'Compiled modules   •   Hover for equipment and coordinates. Flight, asteroid intake and platform power remain untested.',17)
    Path('Kilnway-orbit.svg').write_text('\n'.join(rows+['</svg>'])+'\n',encoding='utf-8')
if __name__=='__main__':
    ship()
    verify()
