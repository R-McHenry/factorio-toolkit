"""Test the actual quarry to military science route, including the two taps.

Run python -B kw_wallfeed.py --build --lab to compile and make 100 packs in
a private Oracle. The live factory only receives the regular FK paste.
"""
from collections import Counter
from math import dist
from pathlib import Path
import re
import sys

from fk.api import Catalog, Oracle, force, read_layout, read_reading
from kw_masonry import terrain
from kw_westbelts import compile_site

NAME='kw_wallfeed'
ORDERS="""# Tap both brick outputs below the quarry. The west end feeds the wall
# press directly, leaving the line to the starter storage bin intact.
[
  at 101m
  when done grayHandling and done eastpit and (research stone-wall or made steel-furnace >= 4 or time >= 111m)
  wallFeed: paste kw_wallfeed.fkp @0,0 ghosts strict
  wire @41,11 small-electric-pole @45,11 small-electric-pole copper
  wire @69,7 small-electric-pole @67,9 small-electric-pole copper
]"""
RECIPES={(35,16):'firearm-magazine',(39,16):'piercing-rounds-magazine',
         (43,12):'stone-wall',(43,16):'military-science-pack',(47,16):'grenade'}


def lift_source():
    # Use the identical routed quarry module, rotated west. The northbound
    # belt comes from the existing factory. Leave its tile untouched.
    from kw_pitstart import routed
    _,_,l=routed('walllift')
    rows=[]
    for key,e in l.entities.items():
        x,y=l.xy(e)
        if (x,y)==(62,12):
            assert e.name=='transport-belt' and not l.dir(e)
            continue
        direction='' if e.name.endswith('pole') else ' '+'NESW'[(l.dir(e) or 0)//4]
        rows.append(f'{e.name} {x-45},{y-9}'+direction)
    assert len(rows)==4
    return '\n'.join(sorted(rows))+'\n'


def issue(cat,build=False):
    from kw_nets_test import compiled,interrupt
    target=Path(NAME+'_lift.ent')
    body=lift_source()
    if build:target.write_text(body,encoding='utf8')
    assert target.read_text()==body
    interrupt(*compiled('wallfeed'),[(65,9),(66,9),(63,12),(61,12),(45,12)])
    return compile_site(cat,build,NAME)


def check(feed,cat):
    _,blocked,_,known=terrain()
    for file in ('kilnway.plan','kilnway-open.plan'):
        text=Path(file).read_text()
        assert text.count(ORDERS)==1
        parts={}
        def add(layout,dx=0,dy=0):
            for e in layout.entities.values():
                x,y=layout.xy(e)
                if not(32<=x+dx<=80 and 1<=y+dy<=22):continue
                for i,j in layout.cells(cat,e):
                    parts[i+dx,j+dy]=(e.name,layout.dir(e) or 0)
        add(read_reading('history90_layout.json').layout)
        for stem,x,y,tail in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',text):
            if stem!=NAME and 'on platform' not in tail:
                add(read_layout(stem+'.fkp'),int(x),int(y))
        for e in feed.entities.values():
            for q in feed.cells(cat,e):
                assert q not in parts and q not in blocked and (q[0]//32,q[1]//32) in known,q
        assert parts[62,12]==('transport-belt',0)
        add(feed)
        for a,b in [((69,7),(67,9)),((41,11),(45,11))]:
            assert dist(a,b)<=7.5 and all(parts[p][0]=='small-electric-pole' for p in (a,b))
        for x in (65,66):
            assert parts[x,8]==('transport-belt',12) and parts[x,9]==('inserter',0)
            assert all(parts[x,y]==('transport-belt',8) for y in (10,11))
        assert parts[45,12]==('inserter',4) and parts[44,12][0]=='assembling-machine-1'
        for x in range(46,67):
            if x not in (62,63,64):assert parts[x,12]==('transport-belt',12)
        assert parts[63,12]==('long-handed-inserter',4)
        assert parts[64,12][0]=='small-electric-pole'
        assert dist((64,12),(67,9))<=7.5
        for p,item in RECIPES.items():
            assert f'recipe @{p[0]},{p[1]} {parts[p][0]} {item}' in text
        assert text.count('carry stone-brick 100 in @43,12')<=6
    print('Both plans connect the brick row to the wall bench.',Counter(e.name for e in feed.entities.values()))


def rig(feed,upgraded):
    more=[]
    def put(name,x,y,d=None,attrs=()):
        more.append(feed.entity('rig/e'+str(len(more)),name,x,y,d,attrs))
    for stem in ['kw_quarry_fire','kw_quarry_line','kw_mineunlock_start','kw_mineunlock_direct',
                 'kw_mineunlock_arms','kw_mineunlock_wall','kw_mineunlock_supply']:
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            x,y=l.xy(e)
            if stem=='kw_quarry_line' and not(69<=x<=77 and 3<=y<=8 or y==8 and 65<=x<=68):
                continue
            if x==77 and e.name=='transport-belt':continue
            attrs=dict(e.attrs)
            if (x,y) in RECIPES:attrs['recipe']=RECIPES[x,y]
            name='steel-chest' if e.name=='storage-chest' else e.name
            if upgraded and (x,y) in ((43,16),(47,16)):name='assembling-machine-2'
            put(name,x,y,l.dir(e),attrs)
    # The extra power poles represent the neighbouring live starter belt.
    for x,y in [(68,2),(40,47),(37,30),(51,15),(64,7)]:
        put('small-electric-pole',x,y)
    # Supply interfaces on the actual production belts. Keep accepting
    # surplus brick at the old western end to stress both new pickup arms.
    for x,y,d in [(68,3,12),(39,47,8),(39,28,4),(51,16,4),(64,8,4)]:
        put('fast-inserter',x,y,d)
    for x,y,d in [(39,46,4),(38,28,4),(50,16,0)]:
        put('transport-belt',x,y,d)
    for x,y in [(67,3),(39,48),(40,28),(52,16),(63,8)]:
        put('steel-chest',x,y)
    return feed.with_entities(add=more)


def lab(feed,upgraded):
    with Oracle(name='kw-wallfeed',research='none') as o:
        o.paste(rig(feed,upgraded))
        o._send("""local s=game.get_surface('oracle')
        for _,q in ipairs{{67,3,'stone',2200},{39,48,'iron-plate',950},
                {40,28,'copper-plate',300},{52,16,'coal',950}} do
          assert(s.find_entity('steel-chest',{q[1]+0.5,q[2]+0.5}).insert{name=q[3],count=q[4]}==q[4],q[3])
        end
        for x=70,76,2 do
            local f=s.find_entity('stone-furnace',{x,6})
            assert(f.get_fuel_inventory().insert{name='coal',count=24}==24,'fuel at '..x)
        end
        local press=s.find_entity('assembling-machine-1',{39.5,16.5})
        assert(press.get_inventory(defines.inventory.crafter_input).insert{name='steel-plate',count=25}==25,'steel')""")
        last=0
        for t in (2,8,14,18,21):
            o.advance((t-last)*3600)
            last=t
            view=o.reading(None)
            state={view.layout.xy(e):view.seen[k] for k,e in view.layout.entities.items()}
            def count(p,item):
                return sum(n for _,k,n in state[p].holds if k==item)
            packs=count((43,19),'military-science-pack')
            print(t,'min',packs,'packs',count((63,8),'stone-brick'),'excess bricks')
            if packs>=100:break
        if packs!=100:
            for p in [*RECIPES,(65,9),(66,9),(45,12),(70,6),(39,45),(37,29),(38,18),(43,14)]:
                print(p,state[p].doing,state[p].holds)
        assert packs==100,packs


if __name__=='__main__':
    force(research='none')
    cat=Catalog.load()
    feed=issue(cat,'--build' in sys.argv)
    check(feed,cat)
    if '--lab' in sys.argv:
        for upgraded in (False,True):
            print('Upgraded pair' if upgraded else 'Five basic machines')
            lab(feed,upgraded)
