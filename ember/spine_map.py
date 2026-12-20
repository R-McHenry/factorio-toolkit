"""Draw the compiled metal district in world coordinates, one tile per 10 pixels."""
from pathlib import Path
from spine_check import verify
from spine_build import ROWS, BAYS

def draw():
    parts=verify()
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1320" height="1020" viewBox="0 0 1320 1020" font-family="Segoe UI, sans-serif">']
    def box(x,y,w,h,color,r=0):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>')
    def label(x,y,t,size=16,c='#ebf4ff',anchor='start'):
        out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{c}">{t}</text>')
    def X(x):return 50+(x-85)*10
    def Y(y):return 138+(y-26)*10
    colors=dict(iron='#82cfff',copper='#ffae63',steel='#c6a0ff')
    box(0,0,1320,1020,'#0b1522')
    label(44,53,'Kilnway   /   Metal bus',34)
    label(44,85,'Compiled layout    •    Nauvis    /    x 85–206    /    y 26–105',17,'#9db5cd')
    for i,(key,c) in enumerate(colors.items()):
        box(785+158*i,48,28,7,c,3)
        label(823+158*i,57,f'{key.title()}   y{ROWS[key]}',16,c)
    for (name,a,b,taps),title in zip(BAYS,['Construction mall','Circuits','Engines','Oil equipment','']):
        box(X(a)-5,Y(68)-4,(b-a+1)*10-2,390,'#14263a',5)
        if title:label(X((a+b)/2),951,title,18,'#ddedff','middle')
    label(555,182,'Three belts continue east through every bay',25)
    label(555,218,'Ten splitter branches feed four factories on the south side.',18,'#99b4cd')
    label(555,248,'Gears, pipe and cable stay inside the factories that use them.',18,'#99b4cd')
    label(555,313,'The engine line makes its own gears and pipe.',17)
    label(555,340,'The mall and equipment shop store finished buildings locally.',17)
    label(555,402,'x116   →   x206      /      91 tiles of shared corridor',18,'#7fe0bb')
    for x,t in [(90,'Iron'),(105,'Copper'),(116,'Steel')]:label(X(x),117,t,15,colors[t.lower()],'middle')
    for name,n,(x,y),d,attrs,foot in parts:
        if not (85<=x<=206 and 26<=y<=105):continue
        if name in ('kw_refine','kw_poly','kw_polyfeed','kw_crude','kw_wells'):continue
        u,v=X(x),Y(y)
        if n=='small-electric-pole':continue
        out.append(f'<g><title>{attrs.get("recipe",n)} ({x}, {y})</title>')
        if 'belt' in n or n=='splitter':
            c='#455d75'
            if name=='sb_head' or name.endswith('_bus'):
                if y in ROWS.values() and d==4:c=colors[next(k for k in ROWS if ROWS[k]==y)]
                if name=='sb_head':
                    if x==90 or x==112 and y>=33 or y==32 and x<119:c=colors['iron']
                    if x==105:c=colors['copper']
                    if x==114 and y>=48 and y!=60 and y!=63:c=colors['steel']
                for _,_,_,taps in BAYS:
                    for material,drops in taps.items():
                        for drop in drops:
                            row=ROWS[material]
                            if x==drop-1 and n=='splitter' and y==row+1 or x==drop and y>row and d==8:c=colors[material]
            for i,j in foot:box(X(i)-5,Y(j)-4,10,8,c,1)
            if n=='splitter':box(u-2,v-13,4,16,'#fcffff',1)
            elif 'underground' in n:box(u-3,v-2,6,4,'#0b1522')
            elif x%5==0 or d!=4:out.append(f'<path transform="translate({u} {v}) rotate({d*22.5})" d="M-2 2 L0 -2 L2 2" stroke="#102030" fill="none"/>')
        elif 'inserter' in n:box(u-2,v-2,5,5,'#eed589',2)
        elif 'chest' in n:box(u-4,v-4,8,8,'#ffd25a',1)
        elif n in ('steel-furnace','assembling-machine-2','roboport'):
            c={'steel-furnace':'#536b82','assembling-machine-2':'#258778','roboport':'#4864ac'}[n]
            for i,j in foot:box(X(i)-5,Y(j)-5,9,9,c,1)
        out.append('</g>')
    label(44,990,'Green   assemblers       /       Blue   roboports       /       Gold   inserters and storage       /       Hover for recipes and coordinates',15,'#99b4cd')
    out.append('</svg>')
    Path('Kilnway-spine.svg').write_text('\n'.join(out)+'\n',encoding='utf8')

if __name__=='__main__':draw()
