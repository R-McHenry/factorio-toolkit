"""Draw the compiled metal district in world coordinates, one tile per 10 pixels."""
from pathlib import Path
from spine_check import verify
from spine_build import ROWS, BAYS

def draw():
    parts=verify(expansion=True)
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="2460" height="1250" viewBox="0 0 2460 1250" font-family="Segoe UI, sans-serif">']
    def box(x,y,w,h,color,r=0):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>')
    def label(x,y,t,size=16,c='#ebf4ff',anchor='start'):
        out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{c}">{t}</text>')
    def X(x):return 50+(x-85)*10
    def Y(y):return 138+(y-26)*10
    colors=dict(iron='#82cfff',copper='#ffae63',steel='#c6a0ff')
    box(0,0,2460,1250,'#0b1522')
    label(44,53,'Kilnway   /   Metal bus, science and launch industry',34)
    label(44,85,'Compiled layout    •    Nauvis    /    x 85–319    /    y 13–109',17,'#9db5cd')
    for i,(key,c) in enumerate(colors.items()):
        box(1050+158*i,48,28,7,c,3)
        label(1088+158*i,57,f'{key.title()}   y{ROWS[key]}',16,c)
    out.append('<g transform="translate(0 160)">')
    for (name,a,b,taps),title in zip(BAYS,['Construction mall','Circuits','Engines','Oil equipment','']):
        box(X(a)-5,Y(68)-4,(b-a+1)*10-2,390,'#14263a',5)
        if title:label(X((a+b)/2),1018,title,18,'#ddedff','middle')
    for x,t in [(154,'West'),(189,'East')]:
        box(X(x)-118,Y(13)-8,236,274,'#14263a',6)
        label(X(x),-25,t+'   /   600 circuits per min',17,'#6ff2a3','middle')
        label(X(x),-8,'600 iron   +   900 copper',14,'#a9bfd4','middle')
    box(45,-43,530,126,'#14263a',9)
    label(65,-12,'Circuit reserve',22)
    label(65,17,'y55    Science, modules and red circuits',17,'#6ff2a3')
    label(65,43,'y54 → y52    Extra belt to the processor site',17,'#6ff2a3')
    label(65,68,'Dimmed iron stack needs its own ore supply.',15,'#9db5cd')
    label(640,366,'y46    Plastic to science, circuits and structures',17,'#eacf75')
    box(1240,122,287,198,'#14263a',12)
    label(1250,159,'Chemical science   /   30 per min',22)
    label(1250,192,'Design rate with full inputs',15,'#9db5cd')
    label(1250,232,'1 cable machine feeds 6 red AM2s',17,'#ffae63')
    label(1250,266,'45 reds turn north at y101',17,'#ff7b76')
    label(1250,300,'8 science AM2s feed one chest',17,'#6ecfff')
    box(X(214)-5,Y(68)-4,170,345,'#14263a',5)
    label(X(222),1018,'Chemical science',18,'#ddedff','middle')
    label(X(96),Y(105),'Plastic from plants   →',16,'#eacf75')
    label(X(133),117,'Iron II',15,'#82cfff','middle')
    for x,t in [(90,'Iron'),(105,'Copper'),(116,'Steel')]:label(X(x),117,t,15,colors[t.lower()],'middle')
    label(1580,68,'Copper ↓   /   540 per min',16,'#ffae63')
    label(1672,157,'Red circuits',19,'#ff7b76')
    label(1672,183,'30 per min',16,'#e4b5ae')
    label(1672,212,'Local cable',15,'#9db5cd')
    label(1672,235,'4 assemblers',15,'#9db5cd')
    label(1672,260,'↓  Modules',15,'#9db5cd')
    for x,w,t in [(235,9,'Structures'),(249,14,'Modules + AM3')]:
        box(X(x)-5,Y(68)-4,w*10,290,'#14263a',5)
        label(X(x+(w-1)/2),1018,t,16,'#ddedff','middle')
    label(1860,63,'↓   Midgame mall    /    49 assemblers',21,'#74ded7')
    label(1860,93,'Taps on y50, y55 and y66    •    See Kilnway-mall.svg',16,'#a9bfd4')
    label(1860,154,'Reserved land    /    x266–319',24)
    label(1860,188,'Dashed lines show future routes and footprints.',17,'#9db5cd')
    label(1860,217,'Silo feeds share the north edge. Fluids stay local.',17,'#9db5cd')
    def reserve(x,y,w,h):
        out.append(f'<rect x="{X(x)-5}" y="{Y(y)-5}" width="{w*10}" height="{h*10}" rx="5" stroke="#66849d" stroke-dasharray="5 5" fill="#152738"/>')
    for y,title,c in [(39,'Processors','#66baff'),(42,'Low-density structures','#a5dfd7'),(44,'Rocket fuel','#ffab65'),(50,'Advanced circuits','#ff7b76'),(55,'Green circuits','#6ff2a3'),(66,'Steel','#c6a0ff')]:
        out.append(f'<path d="M{X(264)-5} {Y(y)} h560" stroke="{c}" stroke-dasharray="6 6"/>')
        box(X(274),Y(y)-12,226,24,'#0b1522')
        label(X(275),Y(y)+5,f'y{y}    {title}',16,c)
    for x,w,t,sub in [(266,10,'Processors','6 AM2'),(277,15,'Fuel','8 AM2 + 4 plants'),(293,12,'Silo A','9 × 9'),(306,13,'Silo B','9 × 9')]:
        reserve(x,69,w,28 if x<293 else 15)
        mid=X(x+(w-1)/2)
        label(mid,Y(73),t,17,'#ddedff','middle')
        label(mid,Y(76),sub,14,'#9db5cd','middle')
    reserve(293,86,26,11)
    label(X(305),Y(92),'Platform cargo and staging',16,'#ddedff','middle')
    for x in (264,265):
        for a,b in ((35 if x==265 else 37,38),(40,41),(45,49),(51,54),(56,65),(67,107)):
            box(X(x)-3,Y(a)-3,6,(b-a)*10+6,'#74ded7')
    for name,n,(x,y),d,attrs,foot in parts:
        if not (85<=x<=263 and 13<=y<=109):continue
        if name in ('kw_refine','sb_polyfeed','kw_crude','kw_wells'):continue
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
            if name=='sb_midhall':c='#74ded7'
            if name in ('sb_launch','sb_structures','sb_modules'):
                if x==235:c='#eacf75'
                elif x==236:c=colors['copper']
                elif x==243 and y>=68:c='#a5dfd7'
                elif y in (66,67) and d==4 or x==242 and y>=67:c=colors['steel']
                elif x==249 and y>=56 or y==55 and d==4:c='#6ff2a3'
                else:c='#ff7b76'
            if name in ('sb_chemfeed','sb_resin'):c='#eacf75'
            if name=='kw_poly' and y==100:c='#eacf75'
            if name=='sb_redworks':
                c='#ff7b76' if x==245 else '#ffae63'
                if y>=31 and x<=239 and x!=236:
                    c='#eacf75' if x==238 and y<=45 or y==45 else '#6ff2a3'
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
            if name in ('sb_bank','sb_bank2'):
                center=154 if name=='sb_bank' else 189
                c='#6ff2a3' if x==center and y>=23 else colors['iron'] if abs(x-center)<=1 and y!=15 and (x!=center or y>=18) else colors['copper']
            if name=='sb_surplus':c='#6ff2a3'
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
        elif n=='chemical-plant':box(u-14,v-14,28,28,'#997744',4)
        elif n in ('pipe','pipe-to-ground'):box(u-4,v-4,8,8,'#b7c6d3',2)
        elif 'inserter' in n:box(u-2,v-2,5,5,'#eed589',2)
        elif 'chest' in n:box(u-4,v-4,8,8,'#ffd25a',1)
        elif n in ('steel-furnace','assembling-machine-2','roboport'):
            c={'steel-furnace':'#536b82','assembling-machine-2':'#258778','roboport':'#4864ac'}[n]
            if name in ('sb_bank','sb_bank2') and attrs.get('recipe')=='copper-cable':c='#b97133'
            if name=='sb_redworks' and n!='roboport':c='#c45146' if y>28 else '#b97133'
            if name=='sb_science':c={218:'#c45146',226:'#1979be'}[x] if y>72 else '#b97133'
            for i,j in foot:box(X(i)-5,Y(j)-5,9,9,c,1)
        out.append('</g>')
    label(44,1055,'Green   assemblers       /       Blue   roboports       /       Gold   inserters and storage       /       Hover for recipes and coordinates',15,'#99b4cd')
    out.append('</g></svg>')
    Path('Kilnway-spine.svg').write_text('\n'.join(out)+'\n',encoding='utf8')

if __name__=='__main__':draw()
