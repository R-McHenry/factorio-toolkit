"""Draw the exact FK build and its neighbouring bus. No hand-placed belt paths."""
from pathlib import Path
from html import escape
from spine_check import verify
from fk.api import Catalog,read_layout

ink='#e8f1f6'
muted='#9cb6c7'
purple='#ce9fff'
gold='#ffda72'
frame='#69dbc0'
steel='#85c6ff'
orange='#e9a574'
grey='#526d7f'
out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1620 1280" width="1620" height="1280" font-family="Segoe UI, sans-serif"><rect width="1620" height="1280" fill="#0c1721"/>']
def rect(x,y,w,h,c,r=0):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>')
def label(x,y,msg,size=18,c=ink,weight=400,anchor='start'):
    out.append(f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(msg))}</text>')
def X(x):return 65+(x-184)*12
def Y(y):return 166+(y-62)*12
label(48,45,'KILNWAY     /     NAUVIS     /     COMPILED PLAN',17,frame,600)
label(46,96,'Production and utility science',38,ink,650)
label(1162,92,'Dashed lines mark machine centres',17,muted,400,'end')
rect(48,140,1131,1068,'#122332',10)
for i in range(190,278,10):
    rect(X(i),145,1,1055,'#22394a')
    label(X(i),132,i,14,muted,400,'middle')
for i in range(70,150,10):
    rect(51,Y(i),1125,1,'#22394a')
    label(37,Y(i)+5,i,14,muted,400,'end')
# Guides sit behind the actual machines and continue below to the column names.
axes=[(207,84,'FRAMES',frame),(239,71,'YELLOW',gold),(253,71,'PURPLE',purple)]
for x,y,_,c in axes:
    out.append(f'<path d="M{X(x)} {Y(y)-24}V{Y(140)}" stroke="{c}" stroke-width="36" opacity=".08"/>')
    out.append(f'<path d="M{X(x)} {Y(y)-24}V{Y(140)}" stroke="{c}" stroke-width="2" stroke-dasharray="5 5" opacity=".6"/>')
cat=Catalog.load()
parts=verify(expansion=True)
for name in 'kw_quarryfeed kw_packsteel kw_academy kw_framefeed kw_chipacid kw_processors kw_violetfeed kw_goldfeed kw_frames kw_purple kw_yellow'.split():
    l=read_layout(name+'.fkp')
    for e in l.entities.values():
        parts.append((name,e.name,l.xy(e),l.dir(e) or 0,dict(e.attrs),l.cells(cat,e)))

abbr={'processing-unit':'CPU','low-density-structure':'LDS','battery':'BAT','flying-robot-frame':'FR',
      'electric-engine-unit':'EE','productivity-module':'PM','electric-furnace':'EF','rail':'R',
      'iron-stick':'S','utility-science-pack':'Y','production-science-pack':'P','speed-module':'SM'}
for name,k,(x,y),direction,attrs,foot in parts:
    if not (184<=x<=276 and 62<=y<=147):continue
    color={'kw_packsteel':steel,'kw_violetfeed':purple,'kw_purple':purple,
           'kw_goldfeed':gold,'kw_yellow':gold,'kw_processors':gold,'sb_structures':gold,'sb_modules':purple,
           'kw_quarryfeed':orange,'kw_framefeed':frame,'kw_frames':frame,'kw_chipacid':frame}.get(name,grey)
    if name=='kw_violetfeed' and (y in (106,107) or x==247 and y in (108,109,110,111,113,114)):color=orange
    if name=='kw_framefeed' and x==202 and 67<=y<=90:color=steel
    if name=='kw_purple' and x==257:color=steel
    if name=='kw_purple' and ((x==249 and 107<=y<=109) or (x==248 and y==114)):color=orange
    if k=='small-electric-pole':
        rect(X(x)-2,Y(y)-2,4,4,'#758a9b',2)
        continue
    a,b=min(i for i,j in foot),min(j for i,j in foot)
    w,h=12*(1+max(i for i,j in foot)-a),12*(1+max(j for i,j in foot)-b)
    xx,yy=X(a)-6,Y(b)-6
    recipe=attrs.get('recipe',k)
    out.append(f'<g><title>{name} · {recipe} ({x}, {y})</title>')
    if k in ('transport-belt','underground-belt','splitter'):
        rect(xx+.5,yy+.5,w-1,h-1,color,1)
        if k=='underground-belt':
            rect(xx+2,yy+2,8,8,'#192331',1)
        for i,j in foot:
            stroke=color if k=='underground-belt' else '#132334'
            out.append(f'<path transform="translate({X(i)} {Y(j)}) rotate({direction*22.5})" fill="none" stroke="{stroke}" stroke-width="1.6" d="M-3 2L0 -1L3 2"/>')
    elif 'inserter' in k:
        out.append(f'<path transform="translate({X(x)} {Y(y)}) rotate({direction*22.5})" fill="{color}" d="M-1 -5H1V0H4L0 5L-4 0H-1Z"/>')
    elif k in ('pipe','pipe-to-ground'):
        rect(xx+2,yy+2,8,8,'#64b6b1',4)
    elif k=='storage-chest':
        rect(xx,yy,12,12,ink,2)
        rect(xx+2,yy+2,8,8,color)
    elif k=='roboport':
        rect(xx+1,yy+1,w-2,h-2,'#34536c',8)
        label(xx+w/2,yy+h/2+4,'BOT',12,muted,600,'middle')
    else:
        rect(xx+1,yy+1,w-2,h-2,color,4)
        rect(xx+3,yy+3,w-6,h-6,'#142635',3)
        label(xx+w/2,yy+h/2+4,abbr.get(recipe,''),12,color,650,'middle')
    out.append('</g>')

# Name the aligned columns in the free space beneath the rows.
for x,_,title,c in axes:
    y=142
    label(X(x),Y(y),title,15,c,650,'middle')
    label(X(x),Y(y)+21,f'x = {x}',14,muted,400,'middle')
rect(1204,140,378,1068,'#192d3c',10)
def panel(y,title,c,rows):
    label(1231,y,title,22,c,650)
    for i,t in enumerate(rows):label(1231,y+35+27*i,t,17,ink)
panel(185,'Shared supply',steel,['Steel feeds frames and the rail line.','Stone and bricks enter from the','west on rows 106 and 107.','Grey shows neighbouring builds.'])
panel(366,'Purple science',purple,['S     Iron sticks for local rails','R     Two rail presses','PM   Productivity modules','EF    Electric furnaces','P      Three pack assemblers','Output bin at (249, 134)'])
panel(601,'Flight components',frame,['BAT   Batteries from acid and plates','EE     Electric engines','FR     Flying robot frames','Frames go straight east to yellow.'])
panel(778,'Yellow science',gold,['LDS   Low-density structures','CPU   Processing units','Y       Three pack assemblers','Output bin at (242, 134)','The two launch taps open above','50 of each item in network stock.'])
panel(1015,'Joined lab test',ink,['Empty launch bins at startup.','Six minutes to warm up.','Next four minutes delivered','81 purple and 78 yellow packs.','Upstream inputs supplied.'])
label(49,1248,'Arrowheads show flow. Dark centres mark underground endpoints. Hover for the source module, recipe and coordinates.',17,muted)
Path('Kilnway-science.svg').write_text('\n'.join(out+['</svg>'])+'\n',encoding='utf8')
