"""Draw installed shop equipment from the final field read and the FK upgrade layouts."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from fk.api import read_layout, Catalog


SHOPS = ('kw_armwing','kw_shopline','kw_armwing_bulk','kw_armwing_stack',
         'kw_speed_red','kw_speed_blue','kw_speed_auto')
OTHER = ('sb_head','sb_mall_bus','kw_prime')
LABELS = {
    'inserter':'Arm','long-handed-inserter':'Long','fast-inserter':'Fast',
    'bulk-inserter':'Bulk','stack-inserter':'Stack','iron-gear-wheel':'Gear',
    'assembling-machine-1':'AM1','assembling-machine-2':'AM2',
    'copper-cable':'Wire','electronic-circuit':'Chip','lab':'Lab',
    'transport-belt':'Belt','underground-belt':'UG','splitter':'Split',
    'electric-mining-drill':'Drill',
}
COLS = dict(bg='#0d1621', panel='#132230', faint='#213442', bright='#edf5fc',
            muted='#abc1d2', mint='#60dfbe', amber='#f3bc6a', plan='#68839d')


def clock(tick):
    sec=tick//60
    return f'{sec//3600}h{sec//60%60:02}m{sec%60:02}s'


def read(name):
    surveys, work, intervals = [], [], {}
    with Path('../.game/ember/plays',name+'.jsonl').open() as f:
        for line in f:
            if not any(k in line for k in ('"interval"', 'kw_workshop.lua', 'kw_mall_watch.lua', '"view"')):
                continue
            row = json.loads(line)
            if row['row']=='interval' and row['tick']%3600==0:
                intervals[row['tick']//3600] = row['made']
            if row['row']=='view' and row['words'].startswith('read '):
                bounds=row['words'].split()[1].split(',')
                if len(bounds)!=4:continue
                x,y,i,j=map(int,bounds)
                if x<=90 and y<=60 and i>=141 and j>=97:
                    surveys.append((row['tick'],{k.split('/')[-1].split('#')[0]:b['state']
                                                for k,b in row['result']['seen'].items()}))
            if ('kw_mall_watch.lua' in line or 'kw_workshop.lua' in line) and row.get('changed',{}).get('lines'):
                sample=json.loads(row['changed']['lines'][0])['workshop']
                if 'benches' in sample:
                    work.append((round(sample['minute']*3600),sample['benches']))
    return surveys, work, intervals


def diagram(latest,previous):
    surveys,logs,counts=read(latest)
    baseline=read(previous)[2]
    cat=Catalog.load()
    layouts={k: read_layout(k+'.fkp') for k in SHOPS+OTHER}
    final,site=surveys[-1]
    overlay=('kw_share',) if site.get('97,60,splitter') else ()
    for stem in overlay:layouts[stem]=read_layout(stem+'.fkp')
    stamp,benches=logs[-1]
    def tally(stem,state):
        l=layouts[stem]
        return sum(state.get(f'{x},{y},{e.name}')=='standing'
                   for e in l.entities.values() for x,y in [l.xy(e)])
    for tick,state in surveys:
        print(clock(tick),*[tally(stem,state) for stem in ('kw_shopline','kw_armwing','kw_prime')])
    seen=set()
    for tick,data in logs:
        for k,(item,amount,status) in sorted(data.items()):
            if k in seen or int(k.split(',')[0])<90 or not amount:continue
            seen.add(k)
            print('First observed craft',clock(tick),k,item,amount)
    w,h=1620,1320
    img=Image.new('RGB',(w,h),COLS['bg'])
    d=ImageDraw.Draw(img)
    def txt(x,y,label,size=20,c='bright',bold=False,anchor='lt'):
        f=ImageFont.truetype('segoeuib.ttf' if bold else 'segoeui.ttf',size)
        d.text((x,y),str(label),font=f,fill=COLS.get(c,c),anchor=anchor)
    def panel(x,y,i,j):
        d.rounded_rectangle((x,y,i,j),radius=15,fill=COLS['panel'])
    txt(42,34,'Kilnway    /    Construction mall',42,bold=True)
    txt(1574,44,clock(final)+'   ·   Nauvis',26,'muted',True,'rt')
    txt(44,98,'Installed equipment and expansion sites at their in-game positions',22,'muted')
    panel(35,146,1033,1286)
    panel(1054,146,1586,492)
    panel(1054,511,1586,946)
    panel(1054,965,1586,1286)
    unit=16
    def xy(x,y):return int(100+unit*(x-88)),int(192+unit*(y-60))
    for x in range(87,144):
        for y in range(59,125):
            a,b=xy(x,y)
            d.point((a,b),fill='#365061')
    for x,y,mark in [(89,60,'Fe'), (89,63,'Cu'), (113,66,'Steel →')]:
        a,b=xy(x,y)
        txt(a-17,b,mark,15,'muted',True,'rm')
    for stem in OTHER+overlay+SHOPS:
        l=layouts[stem]
        later=stem in SHOPS[2:]
        for e in l.entities.values():
            x,y=l.xy(e)
            if x<89 or x>143 or y<59 or y>124:continue
            kind=e.name
            if overlay and stem=='sb_head' and (x,y) in ((97,60),(100,60)):continue
            key=f'{x},{y}'
            exists=site.get(key+','+kind)=='standing'
            color=COLS['plan' if later else 'mint' if exists else 'amber']
            a,b=xy(x,y)
            def rotate(i,j):
                for _ in range((l.dir(e) or 0)//4):i,j=-j,i
                return (a+i,b+j)
            if 'assembling-machine' in kind:
                recipe=dict(e.attrs)['recipe']
                short=LABELS[recipe.replace('fast-','').replace('express-','')] if recipe not in LABELS else LABELS[recipe]
                ink='#284356' if later else '#115d58' if exists else '#664f30'
                d.rounded_rectangle((a-22,b-22,a+22,b+22),5,fill=ink,outline=color,width=2)
                txt(a,b-1,short,14,'bright',True,'mm')
            elif kind in ('transport-belt','underground-belt','splitter'):
                lane='#41637b' if later else '#346e70' if exists else '#916736'
                for i,j in l.cells(cat,e):
                    u,v=xy(i,j)
                    d.rectangle((u-7,v-7,u+7,v+7),fill=lane)
                d.line([rotate(-4,3),rotate(0,-2),rotate(4,3)],fill=color,width=2)
                if kind!='transport-belt':
                    d.rectangle((a-7,b-7,a+7,b+7),outline=color,width=2)
            elif 'inserter' in kind:
                d.line([rotate(0,-6),rotate(0,6)],fill=color,width=2)
                d.polygon([rotate(-5,0),rotate(0,7),rotate(5,0)],fill=color)
            elif 'chest' in kind:
                d.rectangle((a-6,b-6,a+6,b+6),fill=color)
            elif 'pole' in kind:d.ellipse((a-3,b-3,a+3,b+3),fill=color)
            elif kind=='roboport':
                d.rounded_rectangle((a-38,b-38,a+22,b+22),6,outline=color,width=2)
                txt(a-8,b-8,'Port',15,color,True,'mm')
            elif 'pipe' in kind:d.ellipse((a-6,b-6,a+6,b+6),outline=color,width=2)
    for x,y,t in [(105,80,'Inserters'),(114,101,'Main workshop'),(117,114,'Red belts'),(117,121,'Blue belts')]:
        txt(*xy(x,y),t,19,'muted',True)
    for x,c,t in [(75,'mint','Installed'),(266,'amber','Pending'),(453,'plan','Future upgrade')]:
        d.rectangle((x,1245,x+15,1260),fill=COLS[c])
        txt(x+26,1243,t,18,'muted')
    txt(1082,172,'Construction progress',26,bold=True)
    for j,(stem,name) in enumerate([('kw_shopline','Main workshop'),('kw_armwing','Inserter workshop'),
                                    ('kw_prime','Starter plate feeds')]):
        y=230+j*83
        full=len(layouts[stem].entities)
        n=tally(stem,site)
        txt(1084,y,name,20)
        txt(1556,y,f'{n} / {full}',21,'mint',True,'rt')
        d.rounded_rectangle((1084,y+36,1556,y+47),5,fill=COLS['faint'])
        if n:d.rounded_rectangle((1084,y+36,1084+int(472*n/full),y+47),5,fill=COLS['mint'])
    txt(1082,542,'Production by 1h59m',26,bold=True)
    txt(1084,587,'Made since 1h30m',18,'muted')
    txt(1446,587,'Earlier',18,'muted',False,'rt')
    txt(1556,587,'Revised',18,'muted',False,'rt')
    for j,(key,label) in enumerate([('inserter','Basic inserters'),('long-handed-inserter','Long inserters'),
                                   ('fast-inserter','Fast inserters'),('storage-chest','Storage chests'),
                                   ('assembling-machine-2','AM2s'),('transport-belt','Yellow belts'),
                                   ('underground-belt','Underground ends'),('splitter','Splitters')]):
        y=632+j*36
        a,b=[record[119].get(key,0)-record[90].get(key,0) for record in (baseline,counts)]
        txt(1084,y,label,19)
        txt(1446,y,f'{a:,}',20,'muted',False,'rt')
        txt(1556,y,f'{b:,}',20,'mint' if b>a else 'amber',True,'rt')
    txt(1084,990,'On-site production',26,bold=True)
    txt(1084,1034,'Machines with a finished craft by '+clock(stamp),18,'muted')
    for j,(stem,label) in enumerate([('kw_shopline','Main'),('kw_armwing','Inserters')]):
        l=layouts[stem]
        coords=[f'{x},{y}' for e in l.entities.values() if 'assembling-machine' in e.name
                for x,y in [l.xy(e)]]
        totals=[benches.get(k,(None,0))[1] for k in coords]
        n=sum(t>0 for t in totals)
        txt(1084,1087+j*54,label,21)
        txt(1556,1087+j*54,f'{n} of {len(coords)} machines',21,'mint',True,'rt')
        print(stem,{k:benches[k][:2] for k in coords if k in benches})
    for tick,scan in surveys:
        if all(tally(k,scan)==len(layouts[k].entities) for k in SHOPS[:2]):
            txt(1084,1197,'All 375 components installed by '+clock(tick),18,'mint',True)
            break
    txt(1084,1233,'Includes local gears, circuits and copper cable.',18,'muted')
    img.save('Kilnway-workshop.png')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('record')
    parser.add_argument('--baseline',default='kw_rush119')
    args=parser.parse_args()
    diagram(args.record,args.baseline)
