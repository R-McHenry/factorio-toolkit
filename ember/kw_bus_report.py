"""Render the real metal district from a synchronized FK site and flow read."""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from sb_site import load_site

record=sys.argv[1]
tick,site=load_site(record)
with Path('../.game/ember/plays',record+'.jsonl').open() as f:
    flow=[json.loads(json.loads(line)['changed']['lines'][0])['kilnway']
          for line in f if 'sb_flow.lua' in line and 'plants' in line][-1]
assert abs(flow['minute']*3600-tick)<1
W,H=1840,1300
im=Image.new('RGB',(W,H),'#101922')
d=ImageDraw.Draw(im)
def label(x,y,msg,size=21,colour='#eef5f8',bold=False,anchor='lt'):
    face='segoeuib.ttf' if bold else 'segoeui.ttf'
    d.text((x,y),msg,font=ImageFont.truetype(face,size),anchor=anchor,fill=colour)
def box(x,y,w,h,c,r=0):
    d.rounded_rectangle((x,y,x+w-1,y+h-1),r,fill=c)
metal={'iron-plate':'#c3e5fa','copper-plate':'#f6a463','steel-plate':'#a89af4'}
label(54,35,'Kilnway   /   The main bus',40,bold=True)
label(1782,48,'NAUVIS     •     %02d:%02d:%02d'%(tick//216000,tick//3600%60,tick//60%60),23,'#9db4c8',True,'rt')
for i,(k,name) in enumerate([('iron','Iron plates'),('copper','Copper plates'),('steel','Steel plates')]):
    x=54+418*i
    colour=list(metal.values())[i]
    box(x,111,6,65,colour)
    label(x+21,112,name,21,colour,True)
    label(x+21,143,f"{flow[k].get('total',0):,} made in this stack",23)
label(1310,113,'Roboport coverage',21,'#65e2b8',True)
label(1310,144,str(sum(flow['ports'].values()))+' active across the base',23)
a,b,c,e=79,23,235,108
step=11
def X(x):return 55+(x-a)*step
def Y(y):return 236+(y-b)*step
box(49,230,1739,960,'#0a111a',5)
for x in range(80,236,10):
    box(X(x)+5,232,1,954,'#192631')
    label(X(x)+5,207,str(x),15,'#849cae',anchor='mt')
for y in range(30,109,10):
    box(50,Y(y)+5,1735,1,'#192631')
    label(39,Y(y)+5,str(y),15,'#849cae',anchor='rm')
for (x,y,n),r in sorted(site.items(),key=lambda pair:pair[1]['state']=='standing'):
    if not(a<=x<=c and b<=y<=e):continue
    live=r['state']=='standing'
    w=4 if n=='roboport' else 3 if 'assembling-machine' in n or n in ('chemical-plant','electric-mining-drill','storage-tank') else 2 if 'furnace' in n else 1
    xx,yy=X(x-w//2),Y(y-w//2)
    L=w*step-1
    col='#425c6d' if live else '#202f3e'
    if not live:
        box(xx,yy,L,L,col,min(4,w))
    elif w>1:
        col='#65e2b8' if r['doing']=='working' else '#62899d'
        if n=='roboport':col='#e7c76c'
        box(xx,yy,L,L,col,4)
        box(xx+3,yy+3,L-6,L-6,'#152534',3)
        if n=='roboport':label(xx+L//2,yy+L//2,'R',19,col,True,'mm')
        elif r['doing']=='working': box(xx+L//2-4,yy+L//2-4,8,8,col,4)
    elif 'inserter' in n:
        box(xx+1,yy+1,8,8,'#d2b57f',4)
    elif 'pole' in n:
        box(xx+2,yy+2,6,6,'#ccdfeb',1)
    elif 'belt' in n or n=='splitter':
        box(xx,yy,L,L,'#344f61',1)
        for lane,k,q in r['holds']:
            col=metal.get(k,{'iron-ore':'#6685af','copper-ore':'#a46842','coal':'#879298'}.get(k,'#93ceac'))
            box(xx+1,yy+(1 if lane=='lane1' else 5),8,4,col,1)
    else:
        box(xx,yy,L,L,col,2)
for title,x0,x1 in [('Smelting',82,114),('Mall',116,142),('Circuits',143,156),('Engines',157,173),('Oil equipment',174,206),('Chemical science',207,232)]:
    x=X(x0)
    box(x,1207,X(x1)-x,3,'#426374')
    label(x,1220,title,20,bold=True)
label(55,1264,'Mint marks working machines. Blue marks installed equipment. Dim tiles are ghosts. Belt stripes show observed cargo. R marks a roboport.',18,'#a3b9ca')
im.save('Kilnway-bus-live.png')
