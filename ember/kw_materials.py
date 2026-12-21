"""Read construction and production independently. No game is started.

Run python -B kw_materials.py kw_supply141 [--map] [--bill] [--ridge] in ember.
The field table and counters use the named play. The map uses the whole plan.
"""
import json
from pathlib import Path
import sys
from functools import lru_cache
from fk.api import Catalog, read_layout
from kw_workshop_report import clock

@lru_cache(None)
def layout(stem):
    return read_layout(stem+'.fkp')


def observe(name):
    metal,intervals,surveys,work=[],[],[],[]
    with Path('../.game/ember/plays',name+'.jsonl').open(encoding='utf8') as f:
        for line in f:
            if not any(k in line for k in ('"interval"', '"view"', 'sb_flow.lua','kw_mall_watch.lua','kw_workshop.lua')):continue
            row=json.loads(line)
            if row['row']=='interval':intervals.append(row)
            elif row['row']=='view' and row['words'].startswith('read '):
                x,y,i,j=map(int,row['words'].split()[1].split(','))
                if x>0 or y> -220 or i<300 or j<100:continue
                site={}
                for key,b in row['result']['seen'].items():
                    a,c,n=key.split('/')[-1].split('#')[0].split(',')
                    site[int(a),int(c),n]=b
                surveys.append((row['tick'],site))
            elif row.get('changed',{}).get('lines'):
                s=json.loads(row['changed']['lines'][0])
                if 'kilnway' in s:metal.append(s['kilnway'])
                if 'workshop' in s:work.append(s['workshop'])
    if not surveys:raise ValueError("A site read covering both mines is required")
    return intervals,metal,surveys,work


def progress(stems,site,kind=None):
    parts=[(*layout(s).xy(e), e.name) for s in stems.split()
           for e in layout(s).entities.values() if kind is None or e.name==kind]
    return sum(site.get(p,{}).get('state')=='standing' for p in parts),len(parts)


def summary(name):
    rows,metal,surveys,work=observe(name)
    last=rows[-1]
    tick,site=surveys[-1]
    print(name,'field',clock(tick),'interval',clock(last['tick']))
    for stems in ('kw_amspur','kw_eastcap_trunk','kw_orepair','kw_eastcap_lead','kw_eastcap_rest',
                  'kilnway_iron','kilnway_copper','kw_armwing kw_shopline','reachn1 reachn2 reachn3'):
        print(stems,*progress(stems,site))
    for z in metal[-6:]:
        print(clock(round(3600*z['minute'])), *[k+' '+str(z.get(k)) for k in ('east','north','iron','copper','steel')])
    print('Stock and machine output since start')
    for k in ('transport-belt','underground-belt','splitter','inserter','fast-inserter','assembling-machine-1',
              'assembling-machine-2','roboport','steel-furnace','electric-mining-drill','iron-plate','copper-plate',
              'steel-plate','electronic-circuit','advanced-circuit','construction-robot'):
        print(k,*[z.get(k,0) for z in [last['stock'],last['owed']]],last['made'].get(k,0)-rows[0]['made'].get(k,0))
    print('Robots',last['robots'],'losses',last['alerts']['lost'])
    if work:
        print('Crafts',[(k,v[:2]) for k,v in work[-1]['benches'].items()
                         if k in ('24,32','28,32','4,2','136,92','136,82','17,65','118,83')])
    return rows,metal,surveys,work


def draw(name,ridge=False):
    from PIL import Image, ImageDraw, ImageFont
    rows,metal,surveys,work=observe(name)
    last=rows[-1]
    tick,site=surveys[-1]
    cat=Catalog.load()
    image=Image.new('RGB',(1740,1340),'#0b1520')
    d=ImageDraw.Draw(image)
    bg,box,text,low='#0B1520','#122334','#F4F8FF','#A8BDCD'
    fe,cu,chip,steel,coal,muted='#72BBF7','#FFAC70','#5CDFB4','#CDD5FA','#B09A75','#4D6980'
    @lru_cache(None)
    def font(size,bold):
        return ImageFont.truetype('segoeuib.ttf' if bold else 'segoeui.ttf',size)
    def label(x,y,msg,size=20,c=text,b=True,anchor='lt'):
        d.text((x,y),msg,font=font(size,b),fill=c,anchor=anchor)
    def xy(x,y):
        return 70+(x-80)*12,200+y*12
    def panel(x,y,i,j):
        d.rounded_rectangle((x,y,i,j),radius=17,fill=box)
    label(41,30,'Kilnway    /    Metals and circuits',44)
    label(43,95,'Planned routes at their in-game positions     ·     Below, the latest field survey',22,low,False)
    for i,(title,color) in enumerate([('Iron',fe),('Copper',cu),('Steel',steel),('Circuits',chip),('Fuel',coal)]):
        x=1030+i*136
        d.rounded_rectangle((x,61,x+20,70),4,color)
        label(x+30,66,title,19,color,True,'lm')
    panel(32,148,1708,1046)
    for x in range(80,211,5):
        for y in range(5,69,5):
            u,v=xy(x,y)
            d.ellipse((u-1,v-1,u+1,v+1),'#294155')
    stems=('gt_east1 gt_entry gt_spur kilnway_intake kw_firsthead kw_orepair kilnway_iron kilnway_copper '
           'sb_head sb_second sb_mall_bus sb_boards_bus sb_engines_bus sb_oil_bus sb_extension_bus '
           'sb_bank sb_bank2 sb_green_return sb_surplus kw_bankfeed kw_banktaps kw_ore2 kw_share').split()
    if ridge:stems+=['kw_ridge_mill','kw_localsteel']
    def colour(s,x,y):
        if s=='kw_ridge_mill':return cu
        if s=='kw_localsteel':return steel
        if s in ('sb_green_return','sb_surplus'):return chip
        if s=='kw_bankfeed':return cu if (x<130 or y<=9 or x in (154,189) and y==12) else fe
        if s=='kw_banktaps':return cu if x<120 else fe
        if s in ('kw_firsthead','kilnway_copper','sb_second','sb_head') and 25<=y<=31 and x not in (90,105,133):return coal
        if s in ('kilnway_copper','kilnway_intake'):return cu
        if s=='sb_head':
            if x==105 or y==63:return cu
            if x>=113 and 32<=y<=57 or x==114 and y>57 or y==66:return steel
        if s.endswith('_bus'):
            return fe if y==60 else cu if y==63 else steel if y==66 else muted
        if s in ('sb_bank','sb_bank2'):
            x-=(143 if s=='sb_bank' else 178)
            if x==11 and y>=23 or y>=49:return chip
            return cu if x in (0,22) or y<=15 and x!=10 else fe
        return fe
    for stem in stems:
        l=layout(stem)
        for e in l.entities.values():
            x,y=l.xy(e)
            if not (80<=x<=210 and 0<=y<=66):continue
            n=e.name
            if stem=='sb_head' and (x,y) in ((97,60),(100,60),(105,49)):continue
            if stem=='sb_second' and (x,y)==(143,59):continue
            color=colour(stem,x,y)
            u,v=xy(x,y)
            if n in ('steel-furnace','assembling-machine-2','roboport','splitter'):
                coords=[xy(i,j) for i,j in l.cells(cat,e)]
                xs,ys=zip(*coords)
                if n=='roboport':color=muted
                if n=='assembling-machine-2':color=chip if dict(e.attrs).get('recipe')=='electronic-circuit' else cu
                r=(min(xs)-5,min(ys)-5,max(xs)+5,max(ys)+5)
                fill='#1E3648' if n!='splitter' else color
                d.rounded_rectangle(r,3,fill,outline=color,width=2)
                if n=='roboport':label(u-6,v-6,'R',17,low,True,'mm')
            elif n in ('transport-belt','underground-belt'):
                dx,dy=[(0,-1),(1,0),(0,1),(-1,0)][(l.dir(e) or 0)//4]
                if dict(e.attrs).get('ug')=='in':
                    for dist in range(1,6):
                        target=x+dx*dist,y+dy*dist
                        if any(l.xy(t)==target and l.dir(t)==l.dir(e) and
                               dict(t.attrs).get('ug')=='out' for t in l.entities.values()):
                            for j in range(6,dist*12-3,6):
                                d.line((u+dx*j,v+dy*j,u+dx*(j+2),v+dy*(j+2)),color,1)
                            break
                d.line((u,v,u+dx*7,v+dy*7),color,5)
                if n=='underground-belt':
                    d.rectangle((u-4,v-4,u+4,v+4),box,outline=color,width=2)
                elif (x+y)%5==0:
                    d.polygon([(u+5*dx,v+5*dy),(u-3*dx+5*dy,v-3*dy+5*dx),(u-3*dx-5*dy,v-3*dy-5*dx)],color)
            elif 'inserter' in n:d.ellipse((u-2,v-2,u+2,v+2),muted)
    for x,y,t,c in ((94,2,'Iron I',fe),(110,2,'Copper',cu),(128,2,'Iron II',fe),
                    (154,1,'West circuits',chip),(189,1,'East circuits',chip)):
        a,b=xy(x,y)
        label(a,b,t,20,c,True,'mm')
    for x,y,t,c in ((94,17,'24',fe),(110,17,'20' if ridge else '12',cu),(116,17,'8',steel),(137,17,'24',fe)):
        a,b=xy(x,y)
        d.rounded_rectangle((a-21,b-16,a+21,b+16),6,'#0a1722',outline=c,width=1)
        label(a,b,str(t),17,c,True,'mm')
    label(1648,991,'Bus  →',17,text,True,'rm')
    label(62,1016,'Boxed numbers show planned furnace counts.   Outlined belt ends mark tunnels.   R marks a roboport.',18,low,False,'lm')
    panel(32,1066,1708,1309)
    label(60,1095,'Field survey    /    '+clock(tick),26)
    label(1676,1099,name,19,low,True,'rt')
    entries=[('East drills','kw_eastcap_lead kw_eastcap_rest','electric-mining-drill'),
             ('Iron I furnaces','kilnway_iron','steel-furnace'),('Extra drills','kw_ore2','electric-mining-drill'),
             ('Iron II furnaces','sb_second','steel-furnace'),('North drills','kw_ridge_south kw_ridge_north' if ridge else 'cascademine kw_north','electric-mining-drill'),
             ('Cu furnaces','kilnway_copper kw_ridge_mill' if ridge else 'kilnway_copper','steel-furnace'),('Mall parts','kw_shopline kw_armwing',None)]
    for i,(title,stems,kind) in enumerate(entries):
        a,b=progress(stems,site,kind)
        x=60+234*i
        label(x,1155,title,19,low,False)
        label(x,1191,f'{a} / {b}',32,text)
        d.rounded_rectangle((x,1252,x+197,1262),4,'#32495C')
        if a:d.rounded_rectangle((x,1252,x+round(197*a/b),1262),4,chip)
    image.save('Kilnway-ridge.png' if ridge else 'Kilnway-materials.png')


def bill(ridge=False):
    # Gross cost to build each group from scratch. No salvage credit.
    from collections import Counter
    from foundry_numbers import bill as price
    groups = {
        'Lead route': 'kw_eastcap_lead kw_eastcap_trunk kw_orepair',
        'Remaining drills': 'kw_eastcap_rest',
        'Second iron': 'kw_ore2 sb_second',
        'Circuit feeds': 'kw_bankfeed kw_banktaps',
        'Copper mine': 'reachn1 reachn2 reachn3 cascademine kw_north',
        'Copper stack': 'kilnway_intake kilnway_copper',
        'Circuit banks': 'sb_bank sb_bank2 sb_surplus',
    }
    if ridge:
        groups.update({
            'Copper mine': 'reachn1 reachn2 reachn3 kw_ridge_south kw_ridge_north',
            'Copper stack': 'kilnway_intake kilnway_copper kw_ridge_mill',
            'Supply branches': 'kw_reserve kw_coalspur kw_stocktap kw_stocktap kw_pitfuel kw_localsteel kw_greenpair kw_redtap kw_reclaim',
            'Explosives and land mines': 'kw_blast kw_blastfinish',
            'North and east relays': 'kw_sortie_point kw_sortie_tip kw_sortie_watch kw_sortie_height',
            'Uranium and cells': 'kw_ridgeway kw_leach_mine kw_leach_line kw_isotopes kw_leach_cells',
            'Four attacks': 'kw_sortie_near kw_sortie_scout kw_wave_far kw_sortie_east',
        })
    for title,stems in groups.items():
        orders=Counter(e.name for stem in stems.split() for e in layout(stem).entities.values())
        amount=price(orders)
        print(title, sum(orders.values()),'placements',*(k+'='+str(round(amount[k],1))
              for k in ('iron-plate','copper-plate','steel-plate','electronic-circuit')))
    print('Iron includes material consumed by steel production.')


if __name__=='__main__':
    summary(sys.argv[1])
    if '--map' in sys.argv:draw(sys.argv[1],'--ridge' in sys.argv)
    if '--bill' in sys.argv:bill('--ridge' in sys.argv)
