"""Draw the compiled district and product index from the same cell coordinates."""
from pathlib import Path
from html import escape
from spine_check import verify
from midmall import ROWS,X,PAIRS,SOUTH

def draw():
    parts=verify()
    colors=['#74ded7','#9fbdff','#f4bf72','#bea1fc','#f19a89','#72ce93','#63c2f6']
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="2010" height="1420" viewBox="0 0 2010 1420" font-family="Segoe UI, sans-serif">']
    def box(x,y,w,h,c,r=0):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" rx="{r}"/>')
    def text(x,y,s,size=16,c='#e7f1fa',anchor='start'):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" text-anchor="{anchor}">{escape(str(s))}</text>')
    def px(x):return 52+(x-233)*8.5
    def py(y):return 133+(y-35)*5.2
    box(0,0,2010,1420,'#0b1522')
    text(38,55,'Kilnway   /   Midgame mall',36)
    text(40,89,'49 shops + 5 suppliers    •    47 products    •    7 departments    •    Nauvis    /    x233–369',18,'#9dbacf')
    text(1285,50,'Machine index    /    target stock',25)
    text(1285,83,'Numbers match the machines on the left. Hover for recipes.',16,'#9dbacf')
    index={}
    count=0
    for (title,y,keys,items),c in zip(reversed(ROWS),colors):
        box(px(301),py(y+SOUTH)-24,595,48,'#14263a',6)
        text(px(268),py(y+SOUTH)-5,title,20,c)
        text(px(268),py(y+SOUTH)+18,f'y{y+SOUTH}   /   {len(items)} machines',14,'#94acc2')
        top=119+list(reversed(ROWS)).index((title,y,keys,items))*180
        box(1274,top,700,166,'#14263a',8)
        text(1293,top+26,title,20,c)
        for i,(item,limit,*_) in enumerate(items):
            count+=1
            x=304+6*i+6*(item in ('pump','boiler','rocket-silo'))
            index[x,y+SOUTH]=(count,c,item)
            a=1293+i//5*340
            b=top+53+25*(i%5)
            text(a,b,str(count).zfill(2),15,c)
            text(a+32,b,item.replace('-',' ').capitalize(),15)
            text(a+312,b,limit,15,'#c3d4e2','end')
    channels=dict(zip(X,['#cb9cff','#abcaff','#73de93','#f4a563','#5cd0cf','#dbbc8f']))
    for name,n,(x,y),d,attrs,foot in parts:
        if name!='sb_finish' and not name.startswith('sb_mid') and not(name in ('sb_launch','sb_surplus') and 252<=x<=263):continue
        out.append(f'<g><title>{escape(attrs.get("recipe",n))} ({x}, {y})</title>')
        a,b=px(x),py(y)
        if n=='assembling-machine-2' and name=='sb_finish':
            box(a-12,b-8,24,16,'#fbc577',3)
            text(a,b+5,{'iron-gear-wheel':'G','copper-cable':'C','pipe':'P','iron-stick':'S'}[attrs['recipe']],13,'#0b1522','middle')
        elif n=='assembling-machine-2':
            num,c,item=index[x,y]
            assert item==attrs['recipe']
            box(a-12,b-8,24,16,c,4)
            text(a,b+5,num,14,'#0b1522','middle')
        elif n=='storage-chest':box(a-4,b-4,8,8,'#ffe28d',1)
        elif n=='roboport':box(a-16,b-10,32,20,'#4669b0',5)
        elif 'inserter' in n:box(a-2,b-2,5,5,'#fde3a4',1)
        elif 'pole' in n:box(a-2,b-2,4,4,'#7696ae',2)
        else:
            c='#536f86'
            if x in X.values() and d==0:c=channels[next(k for k,v in X.items() if v==x)]
            for i,j in foot:box(px(i)-4,py(j)-2.5,8,5,c,1)
            if n=='splitter':
                for i,j in foot:box(px(i)-3,py(j)-2,6,4,'#f1f7ff',1)
            elif n=='underground-belt':box(a-3,b-2,6,4,'#091523')
            elif (x+y)%4==0:out.append(f'<path transform="translate({a} {b}) rotate({22.5*d})" d="M-2 2 L0 -2 L2 2" fill="none" stroke="#dce6f1"/>')
        out.append('</g>')
    text(48,1040,'Plate feeds',23)
    for i,line in enumerate(['y60    Iron plates','y63    Copper plates','G    Iron gears','C    Copper cable','P    Pipes','S    Iron sticks']):
        text(48,1078+i*33,line,17,'#fbc577')
    text(445,1040,'Six supply belts',23)
    for i,(k,c) in enumerate(channels.items()):
        text(448,1078+i*33,'x'+str(X[k]),17,c)
        text(520,1078+i*33,' + '.join(q.replace('-',' ') for q in PAIRS[k]),17)
    text(908,1040,'Bus junction',23)
    for i,line in enumerate(['y50    Advanced circuits','y52    Processor reserve','y55    Green circuits','y66    Steel','West inlet for silo steel','Specialty feeds on the east']):
        text(908,1078+i*33,line,17,'#b3ccdd')
    text(48,1320,'Compiled plan    •    Gold squares mark output bins. The three foundation machines share one 180-item target.',18)
    text(48,1357,'Specialty inputs enter at the edges. Production rates depend on upstream supply and technology.',16,'#9dbacf')
    out.append('</svg>')
    Path('Kilnway-mall.svg').write_text('\n'.join(out)+'\n',encoding='utf8')

if __name__=='__main__':draw()
