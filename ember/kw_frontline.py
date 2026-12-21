"""Inspect an actual Kilnway field record, including nests before and after a wave.

Run python -B kw_frontline.py kw_NAME [--map] from ember. No game is started.
"""
import json
import sys
from functools import lru_cache
from pathlib import Path
from kw_materials import clock, layout, observe, progress

MINES = [('East iron', 'kw_eastcap_lead kw_eastcap_rest','kilnway_iron','iron'),
         ('East iron II','kw_ore2','sb_second','second'),
         ('North copper','kw_ridge_south kw_ridge_north','kilnway_copper kw_ridge_mill','copper')]


def history(name):
    orders,targets=[],[]
    path=Path('../.game/ember/plays',name+'.jsonl')
    for line in path.open(encoding='utf8'):
        if 'kw_range.lua' in line and 'hostiles' in line:
            row=json.loads(line)
            data=json.loads(row['changed']['lines'][0])
            targets.append((row['started'],set(tuple(e) for e in data['hostiles'])))
        elif 'Wave' in line and 'paste ' in line:
            row=json.loads(line)
            if row.get('done') and (row.get('name') or '').endswith('Wave'):
                orders.append((row['done'],row['name']))
    return sorted(set(orders)),sorted(targets,key=lambda t:t[0])


def count_made(rows, key):
    return rows[-1]['made'].get(key,0)-rows[0]['made'].get(key,0)


def killed(rows, name):
    return sum(v-rows[0]['alerts']['kills'].get(k,0) for k,v in rows[-1]['alerts']['kills'].items() if name in k)


def counts(site,metal):
    for label,pit,mill,k in MINES:
        n=progress(pit,site,'electric-mining-drill')
        f=progress(mill,site,'steel-furnace')
        yield label,n,f,metal.get(k,{}).get('total',0)


def survey(name,draw=False):
    rows,outputs,sites,_=observe(name)
    tick,site=sites[-1]
    work=max((s for s in outputs if round(3600*s['minute'])<=tick),key=lambda s:s['minute'])
    orders,sightings=history(name)
    print(name,'survey',clock(tick),'flow',clock(round(3600*work['minute'])),'end',clock(rows[-1]['tick']))
    for line in counts(site,work):print(*line)
    print('Steel',work.get('steel',{}),'Drill states',work.get('east',{}),work.get('north',{}))
    print('Order times',[(clock(t),k)for t,k in orders])
    previous=None
    for t,targets in sightings:
        spawners={(x,y)for x,y,n in targets if 'spawner' in n}
        if previous is None:print('First spawners',clock(t),sorted(spawners))
        elif previous!=spawners:print(clock(t),'gone',sorted(previous-spawners),'new',sorted(spawners-previous))
        previous=spawners
    print('Kills',rows[-1]['alerts']['kills'],'losses',rows[-1]['alerts']['lost'])
    print('Robots busy/idle',rows[-1]['robots'],'research',rows[-1]['research'][:2])
    for stem in ('kw_reserve','kw_coalspur','kw_pitfuel','kw_redtap','kw_reclaim','kw_swarm','kw_blast','kw_blastfinish','kw_greenpair',
                 'kw_armwing kw_shopline','kw_localsteel','kw_bus_stock','kw_ore2','sb_second',
                 'kw_sortie_point','kw_sortie_tip','kw_sortie_watch','kw_sortie_height'):
        print(stem,*progress(stem,site))
    for key in ('construction-robot','roboport','electric-mining-drill','assembling-machine-2',
                'steel-furnace','steel-plate','transport-belt','advanced-circuit','electronic-circuit',
                'piercing-rounds-magazine','military-science-pack','explosives','land-mine'):
        print(key,count_made(rows,key),'stock',rows[-1]['stock'].get(key,0),'due',rows[-1]['owed'].get(key,0))
    if draw:render(name,rows,sites[-1],work,orders,sightings)


def render(name,rows,field,metal,orders,sightings):
    from PIL import Image,ImageDraw,ImageFont
    tick,site=field
    frame=Image.new('RGB',(1700,1230),'#0A1723')
    d=ImageDraw.Draw(frame)
    white,muted,grey,blue,orange,mint,red,gold='#F3F8FF','#AAC1D0','#486174','#71BEFF','#FFAE77','#6CE7BB','#FF7370','#FFDA83'
    box='#122638'
    @lru_cache(None)
    def font(size,bold):
        return ImageFont.truetype('segoeuib.ttf' if bold else 'segoeui.ttf',size)
    def say(x,y,word,size=20,fill=white,bold=True,anchor='lt'):
        d.text((x,y),str(word),font=font(size,bold),fill=fill,anchor=anchor)
    def tile(x,y):return round(225+2.35*x),round(879+2.35*y)
    def point(x,y,r,color,hollow=False):
        a,b=tile(x,y)
        d.ellipse((a-r,b-r,a+r,b+r),None if hollow else color,color,2)
    def panel(x,y,u,v):
        d.rounded_rectangle((x,y,u,v),17,box)
    def note(x,y,msg,c):
        a,b=tile(x,y)
        length=font(18,True).getlength(msg)
        d.rounded_rectangle((a-7,b-4,a+length+7,b+21),4,'#0B1926')
        say(a,b,msg,18,c)
    t,foes=sightings[-1]
    say(44,33,'Kilnway    /    Expansion survey',41)
    say(1655,46,name,21,muted,True,'rt')
    say(45,96,f'Buildings at {clock(tick)}     ·     Enemies at {clock(t)}     ·     Totals through {clock(rows[-1]["tick"])}',20,muted,False)
    panel(35,143,1031,1199)
    for x in range(-50,301,50):
        a,_=tile(x,0)
        d.line((a,176,a,1122),'#1D3649')
        say(a,1133,str(x),14,muted,False,'mt')
    for y in range(-300,101,50):
        _,b=tile(0,y)
        d.line((95,b,1010,b),'#1D3649')
        say(81,b,str(y),14,muted,False,'rm')
    # Thin outlines locate intended relays even where the orders have not yet fired.
    for file in ('reachn1','reachn2','reachn3','kw_sortie_point','kw_sortie_tip','kw_sortie_watch','kw_sortie_height'):
        l=layout(file)
        for e in l.entities.values():
            x,y=l.xy(e)
            point(x,y,7 if e.name=='roboport' else 2,grey,True)
    def visible(x,y):return -55<=x<=329 and -304<=y<=101
    for (x,y,n),b in site.items():
        if not visible(x,y):continue
        if n in {'roboport','land-mine','gun-turret'}:continue
        live=b['state']=='standing'
        c='#527488' if live else '#2C4053'
        r=1
        if n=='electric-mining-drill':
            r=3
            if live:c=orange if y< -170 else blue if x>260 else grey
        elif 'furnace' in n or 'assembling-machine' in n:
            r=2
            if live:c='#BCD8E3'
        elif 'pole' in n:c=grey if live else c
        a,f=tile(x,y)
        d.rectangle((a-r,f-r,a+r,f+r),c)
    for (x,y,n),b in site.items():
        if not visible(x,y):continue
        if n=='roboport':
            on=b['state']=='standing' and b['doing'] in ('working','normal','low_power')
            point(x,y,6,mint if on else grey,not on)
        if n in ('land-mine','gun-turret') and b['state']=='standing':
            point(x,y,2 if n=='land-mine' else 4,gold)
    for x,y,n in foes:
        if visible(x,y):point(x,y,6 if 'spawner' in n else 3,red)
    gone=set.union(*(f for _,f in sightings))-foes
    for x,y,n in gone:
        if 'spawner' in n and visible(x,y):
            a,b=tile(x,y)
            for sign in (1,-1):d.line((a-5,b-sign*5,a+5,b+sign*5),mint,2)
    note(-45,-236,'North copper',orange)
    note(209,-87,'East iron',blue)
    note(-33,-51,'Starter',white)
    note(70,84,'Smelting and bus',white)
    for i,(c,msg) in enumerate(((mint,'Live port'),(grey,'Planned port'),(red,'Enemy'),(gold,'Defenses'),(mint,'Nest gone'))):
        x=80+183*i
        if i==4:
            for s in (1,-1):d.line((x-5,1172-s*5,x+5,1172+s*5),mint,2)
        else:d.ellipse((x-5,1167,x+5,1177),c if i!=1 else None,c,2)
        say(x+15,1164,msg,17,muted)
    panel(1053,143,1665,472)
    say(1084,171,'Installed capacity and output',27)
    for x,h in [(1084,'Line'),(1383,'Drills'),(1518,'Furnaces'),(1634,'Plates')]:
        say(x,230,h,18,muted,False,'lt' if x==1084 else 'rt')
    for i,(label,pit,mill,n) in enumerate(counts(site,metal)):
        y=273+51*i
        say(1084,y,label,22,orange if i==2 else blue)
        for x,s in [(1383,'%d / %d'%pit),(1518,'%d / %d'%mill),(1634,f'{n:,}')]:
            say(x,y,s,21,white,True,'rt')
    say(1084,433,'Products finished at '+clock(round(metal['minute']*3600)),17,muted,False)
    panel(1053,493,1665,843)
    say(1084,524,'Construction fleet',27)
    limit=max(sum(s['robots']) for s in rows)
    def chart(s):
        u=(s['tick']-rows[0]['tick'])/(rows[-1]['tick']-rows[0]['tick'])
        return round(1094+527*u),round(752-148*sum(s['robots'])/limit)
    pts=[chart(s) for s in rows]
    d.polygon([*pts,(1621,755),(1094,755)],'#193E48')
    d.line(pts,mint,4)
    for s,anchor in [(rows[0],'lb'),(rows[-1],'rb')]:
        x,y=chart(s)
        say(x,y-10,sum(s['robots']),24,mint,True,anchor)
        say(x,775,clock(s['tick']),18,muted,False,anchor[0]+'t')
    panel(1053,864,1665,1199)
    say(1084,898,'Perimeter',27)
    for i,(k,n) in enumerate([('Mines made',count_made(rows,'land-mine')),('Attack waves ordered',len(orders)),
                              ('Spawners destroyed',killed(rows,'spawner')),('Worms destroyed',killed(rows,'worm')),
                              ('Biters and spitters destroyed',sum(v for k,v in rows[-1]['alerts']['kills'].items() if k.endswith(('-biter','-spitter'))))]):
        y=957+i*46
        say(1084,y,k,20,muted,False)
        say(1634,y,n,22,white,True,'rt')
    frame.save('Kilnway-expansion.png')


if __name__=='__main__':
    survey(sys.argv[1],'--map' in sys.argv)
