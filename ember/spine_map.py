"""Draw the compiled metal district in world coordinates, one tile per 10 pixels."""
from pathlib import Path
from spine_check import verify
from spine_build import ROWS, BAYS

def draw():
    parts=verify(expansion=True)
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1580" height="1090" viewBox="0 0 1580 1090" font-family="Segoe UI, sans-serif">']
    def box(x,y,w,h,color,r=0):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>')
    def label(x,y,t,size=16,c='#ebf4ff',anchor='start'):
        out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{c}">{t}</text>')
    def X(x):return 50+(x-85)*10
    def Y(y):return 138+(y-26)*10
    colors=dict(iron='#82cfff',copper='#ffae63',steel='#c6a0ff')
    box(0,0,1580,1090,'#0b1522')
    label(44,53,'Kilnway   /   Metal bus and chemical science',34)
    label(44,85,'Compiled layout    •    Nauvis    /    x 85–232    /    y 26–109',17,'#9db5cd')
    for i,(key,c) in enumerate(colors.items()):
        box(1050+158*i,48,28,7,c,3)
        label(1088+158*i,57,f'{key.title()}   y{ROWS[key]}',16,c)
    for (name,a,b,taps),title in zip(BAYS,['Construction mall','Circuits','Engines','Oil equipment','']):
        box(X(a)-5,Y(68)-4,(b-a+1)*10-2,390,'#14263a',5)
        if title:label(X((a+b)/2),1018,title,18,'#ddedff','middle')
    label(640,154,'Eastbound supply lines',24)
    label(640,196,'y55    Green circuits    /    four buffers feed one belt',18,'#6ff2a3')
    label(640,226,'y57    Engines    /    pickup beside the engine chest',18,'#ff83bf')
    label(640,275,'y59    Second iron belt    /    future stack shown dimmed',18,'#82cfff')
    label(640,303,'24 furnaces share coal and need a second ore feed.',16,'#99b4cd')
    label(640,352,'y53    Plastic and sulfur enter at x209 on opposite sides',17,'#eacf75')
    box(1150,122,385,252,'#14263a',12)
    label(1172,159,'Chemical science   /   30 per min',22)
    label(1172,192,'Design rate with full inputs',15,'#9db5cd')
    label(1172,232,'1 cable assembler feeds 6 red circuits',17,'#ffae63')
    label(1172,266,'45 red circuits turn north at y101',17,'#ff7b76')
    label(1172,300,'8 science assemblers feed one chest',17,'#6ecfff')
    label(1172,342,'Inputs per minute    90 each of copper,',15)
    label(1172,361,'green circuits and plastic, 30 engines, 15 sulfur',15)
    box(X(214)-5,Y(68)-4,170,345,'#14263a',5)
    label(X(222),1018,'Chemical science',18,'#ddedff','middle')
    label(X(96),Y(105),'Plastic from storage   →',16,'#eacf75')
    label(X(133),117,'Iron II',15,'#82cfff','middle')
    for x,t in [(90,'Iron'),(105,'Copper'),(116,'Steel')]:label(X(x),117,t,15,colors[t.lower()],'middle')
    for name,n,(x,y),d,attrs,foot in parts:
        if not (85<=x<=232 and 25<=y<=109):continue
        if name in ('kw_refine','kw_poly','kw_polyfeed','kw_crude','kw_wells'):continue
        u,v=X(x),Y(y)
        if n=='small-electric-pole':continue
        opacity=0.48 if name=='sb_second' else 1
        out.append(f'<g opacity="{opacity}"><title>{attrs.get("recipe",n)} ({x}, {y})</title>')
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
            if name=='sb_chemfeed':c='#eacf75'
            if name=='sb_east':
                level={214:55,218:63,222:53,228:57}[x] if d==8 else y-int(n=='splitter')
                c={53:'#eacf75',55:'#6ff2a3',57:'#ff83bf',60:colors['iron'],63:colors['copper'],66:colors['steel']}[level]
            if name=='sb_science':
                if x in (221,223) or y==101:c='#ff7b76'
                elif x==222:c='#eacf75'
                elif x in (228,229):c='#ff83bf'
                elif x==230:c='#6ecfff'
                elif x<=215:c='#6ff2a3'
                else:c=colors['copper']
            if name=='sb_green_return' or name=='sb_moreboards' and (x==142 or d==12):c='#6ff2a3'
            if name=='sb_motor_return':c='#ff83bf'
            if name=='sb_second' and y<=26 and x<133:c='#93a6b8'
            if name=='sb_second' and (y==59 or x==133 and y>=34):c=colors['iron']
            if (x,y)==(139,60):c=colors['iron']
            for i,j in foot:box(X(i)-5,Y(j)-4,10,8,c,1)
            if n=='splitter' and d==8:box(u-3,v-2,16,4,'#fcffff',1)
            elif n=='splitter':box(u-2,v-13,4,16,'#fcffff',1)
            elif 'underground' in n:box(u-3,v-2,6,4,'#0b1522')
            elif x%5==0 or d!=4:out.append(f'<path transform="translate({u} {v}) rotate({d*22.5})" d="M-2 2 L0 -2 L2 2" stroke="#109030" fill="none"/>')
        elif 'inserter' in n:box(u-2,v-2,5,5,'#eed589',2)
        elif 'chest' in n:box(u-4,v-4,8,8,'#ffd25a',1)
        elif n in ('steel-furnace','assembling-machine-2','roboport'):
            c={'steel-furnace':'#536b82','assembling-machine-2':'#258778','roboport':'#4864ac'}[n]
            if name=='sb_science':c={218:'#c45146',226:'#1979be'}[x] if y>72 else '#b97133'
            for i,j in foot:box(X(i)-5,Y(j)-5,9,9,c,1)
        out.append('</g>')
    label(44,1055,'Green   assemblers       /       Blue   roboports       /       Gold   inserters and storage       /       Hover for recipes and coordinates',15,'#99b4cd')
    out.append('</svg>')
    Path('Kilnway-spine.svg').write_text('\n'.join(out)+'\n',encoding='utf8')

if __name__=='__main__':draw()
