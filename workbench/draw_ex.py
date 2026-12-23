import re
from fk.design import elaborate
from fk.facts.catalog import Catalog
import os; os.chdir('/home/user/work/fk-next/examples/mating'); CAT=Catalog.load(); S='/tmp/claude-0/s/776719653131/scratchpad/loop'
PAL=['#6f8fae','#d07a3f','#3f9b57','#9a6fb0','#c9a23a','#4aa3a3','#b8566b','#7d7f86','#5b7fd0']
def svg(name,title,s=13):
    d=elaborate(f'{name}.fk'); o=[]; box={p:i.area.in_(d.root).tuple(d.root) for p,i in d.instances.items() if i.area is not None and i.kind=='module' and p}
    xs=[v for b in box.values() for v in (b[0],b[2])]; ys=[v for b in box.values() for v in (b[1],b[3])]; x0,y0=min(xs),min(ys)
    X=lambda x:(x-x0+1)*s; Y=lambda y:(y-y0+1)*s+30; W=(max(xs)-x0+3)*s; H=(max(ys)-y0+3)*s+30
    for l in open(f'{S}/o_{name}/{name}.fkp'):
        m=re.match(r'e \S+ (transport-belt|splitter|underground-belt) (-?\d+),(-?\d+)(?: ([NESW])\b)?',l)
        if not m: continue
        h='NESW'.index(m[4] or 'N')
        for a,b in CAT.cells(m[1],(int(m[2]),int(m[3])),h*4):
            at=next((i for i,q in enumerate(box.values()) if q[0]<=a<=q[2] and q[1]<=b<=q[3]),None); c='#ccc' if at is None else PAL[at%9]
            edge=' stroke="#111" stroke-width="1.4"' if m[1]=='splitter' else ''
            o.append(f'<g transform="translate({X(a)+s/2},{Y(b)+s/2}) rotate({h*90})"><rect x="{-s/2+.5}" y="{-s/2+.5}" width="{s-1}" height="{s-1}" fill="{c}"{edge}/><path d="M-2.8 1.8 L0 -2.3 L2.8 1.8" fill="none" stroke="#fff" stroke-width="1.5"/></g>')
    for p,b in box.items(): o.append(f'<rect x="{X(b[0])}" y="{Y(b[1])}" width="{(b[2]-b[0]+1)*s}" height="{(b[3]-b[1]+1)*s}" fill="none" stroke="#1b1f24" stroke-width="1.6" stroke-dasharray="4 3"/>')
    for p,b in (box.items() if name!='sushi' else ()):
        f=', '.join(f'{v.where.split()[1]}={v.value}' for v in d.values if v.text=='fit' and v.where.split()[0]==p)
        for k,t in enumerate([f'{p}: {d.instances[p].of}']+([f'fit {f}'] if f else [])):
            L=len(t)*6.9+8; cx=min(max(X((b[0]+b[2]+1)/2),L/2+2),W-L/2); cy=Y((b[1]+b[3]+1)/2)+k*17
            o.append(f'<rect x="{cx-L/2}" y="{cy-9}" width="{L}" height="17" rx="3" fill="#fff" fill-opacity=".93"/><text x="{cx}" y="{cy+4}" text-anchor="middle" font-family="sans-serif" font-size="12.5" fill="#1b1f24">{t}</text>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H}" style="vertical-align:top;margin-right:34px"><text x="{s}" y="18" font-family="sans-serif" font-size="15" font-weight="600" fill="#1b1f24">{title}</text>'+''.join(o)+'</svg>'
open('/home/user/work/mating.html','w').write('<body style="margin:14px;background:#fff;width:max-content"><p style="font:15px sans-serif;color:#1b1f24;margin:0 0 10px 13px">Dashed boxes are modules. Outlined tiles are splitters. "Fit" sizes were worked out by the toolkit.</p>'+svg('tour','Bus route: one cell written, for q')+svg('sushi','Sushi road')+'</body>')
