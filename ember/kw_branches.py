"""Check the added steel, iron, circuit, coal and explosive feeds against a real starter."""
from collections import Counter
from functools import lru_cache
from math import dist
import json
import re
from pathlib import Path

from fk.api import Catalog, read_layout
from kw_materials import observe


def check(path='kilnway.plan'):
    cat=Catalog.load()
    plan=Path(path).read_text()
    _,_,sites,_=observe('kw_gear144')
    site=sites[-1][1]
    starter={(x,y):n for x,y,n in site}
    # The 144-minute survey includes the old return belt above ground.
    # Check the complete inherited footprint before using the new crossing.
    from fk.api import read_reading
    original=read_reading('history90_layout.json').layout
    assert not any((39,61) in original.cells(cat,e) for e in original.entities.values())
    assert starter.pop((39,61))=='transport-belt'
    stems={'kw_ordnance_pair','kw_ordnance_plant','kw_ordnance_store','kw_ordnance_tools','kw_ordnance_west','kw_ordnance_east','kw_coalspur','kw_twintap','kw_localsteel',
           'kw_stocktap','kw_swarm','kw_coalbox','kw_reserve','kw_reclaim'}
    if 'kw_ordnance_north.fkp' in plan:
        stems.remove('kw_ordnance_pair')
        stems.update(('kw_ordnance_north','kw_ordnance_south'))
    through='kw_steelstart.fkp' in plan
    if through:
        stems.remove('kw_coalbox')
        stems.add('kw_steelstart')
    if 'kw_hatchery_boards.fkp' in plan:
        stems.remove('kw_swarm')
    elif 'kw_foundryarms_belt.fkp' in plan:
        stems.remove('kw_swarm')
        stems.update(('kw_foundryarms_loader','kw_foundryarms_belt'))
    merged='kw_stores_coal.fkp' in plan
    if merged:
        stems.remove('kw_reserve')
        stems.update(('kw_stores_coal','kw_stores_post'))
    occupied={}
    additions={}
    counts=Counter()
    placements=re.findall(r'^  (?:\w+: )?paste (\w+)\.fkp @(-?\d+),(-?\d+)',plan,re.M)
    @lru_cache(None)
    def layout(stem):return read_layout(stem+'.fkp')
    for stem,a,b in placements:
        l=layout(stem)
        for e in l.entities.values():
            # The ore split moved both components from east iron to bulk.
            owner=stem
            if stem in ('kw_district_eastiron','kw_district_bulk'):
                component=e.key.split('/',1)[0]
                owner={'localSteel':'kw_localsteel','backhaul':'kw_iron_return'}.get(component,stem)
            for x,y in l.cells(cat,e):
                q=x+int(a),y+int(b)
                if owner in stems:
                    assert q not in additions,(q,owner)
                    additions[q]=(owner,e.name,l.dir(e) or 0,dict(e.attrs))
                    counts[owner]+=1
                else:occupied[q]=owner
    overlaps=set(occupied)&set(additions)
    assert not overlaps,[(q,occupied[q],additions[q][0]) for q in overlaps]
    # The older retrofit changes only the chest. The direct belt keeps the east pickup.
    if through:
        assert set(additions)&set(starter)=={(-17,62),(-17,63),(-18,62),(-30,62)}
        assert 'decon -18,62,-17,63' in plan and 'decon -30,62,-30,62' in plan
        assert 'kw_coalbox.fkp' not in plan
    else:
        assert set(additions)&set(starter)=={(-17,62)}
        assert 'decon -17,62,-17,62' in plan
    assert set(counts)==stems
    assert counts['kw_stocktap']==(3 if merged else 6)
    if merged:assert counts['kw_stores_post']==1
    def at(q,n,d=None):
        if q in additions:
            _,name,facing,_=additions[q]
            assert (name==n and (d is None or d==facing)),(q,n,name,d,facing)
        else:assert starter[q]==n,(q,n,starter.get(q))
    tools=layout('kw_ordnance_tools')
    internal={frozenset((tools.xy(tools.entities[w.a]),tools.xy(tools.entities[w.b]))) for w in tools.wires if w.colour=='copper'}
    for p,q in [((54,44),(54,47)),((54,47),(54,52)),((9,70),(9,65)),((94,56),(96,57)),((-4,38),(-10,38)),
                ((-10,38),(-9,42)),((-3,-27),(-3,-33)),((-3,-33),(0,-32)),
                ((0,-32),(5,-32)),((5,-32),(9,-32))]:
        assert dist(p,q)<=7.5
        assert frozenset((p,q)) in internal or re.search(r'wire @%d,%d (?:medium|small)-electric-pole @%d,%d small-electric-pole copper'%(*p,*q),plan)
    at((52,44),'electric-mining-drill',12)
    at((50,44),'transport-belt')
    at((54,44),'small-electric-pole')
    # Validate the coal-only footprints against the terrain survey.
    fields={}
    for line in Path('kw_reserve_ore.csv').read_text().splitlines()[1:]:
        kind,x,y,quantity=line.split(',')
        assert int(quantity)>0
        fields.setdefault(kind,set()).add((int(x),int(y)))
    pits=[(52,44)]+[(x,y) for x in (52,56) for y in (48,51,54)]
    for x,y in pits:
        footprint={(i,j) for i in range(x-2,x+3) for j in range(y-2,y+3)}
        assert {k for k,v in fields.items() if footprint & v}=={'coal'},(x,y)
    for y in (48,51,54):
        at((52,y),'electric-mining-drill',4)
        at((56,y),'electric-mining-drill',12)
        if merged and y!=51:at((54,y),'transport-belt',8)
        else:at((54,y),'iron-chest' if merged else 'storage-chest')
    if merged:
        for y in (49,55):at((54,y),'transport-belt',8)
        at((54,50),'inserter',0)
        at((54,53),'long-handed-inserter',8)
        at((96,57),'small-electric-pole')
    # Filter the mixed quarry bin. Cross the main iron return below grade.
    at((44,49),'storage-chest')
    at((44,50),'inserter',0)
    assert 'upgrade @44,50 inserter fast-inserter' in plan
    attrs=additions[44,50][3]
    assert attrs['use_filters']=='true' and json.loads(attrs['filters'])[0]['name']=='coal'
    for x in range(40,45):at((x,51),'transport-belt',12)
    # Fuel takes the straight route. The later iron return tunnels underneath.
    for y in range(51,69):at((39,y),'transport-belt',8)
    for x in range(36,40):at((x,69),'transport-belt',12)
    back=layout('kw_iron_return')
    run={back.xy(e):e for e in back.entities.values()}
    for x,end in ((40,'in'),(38,'out')):
        assert occupied[x,61]=='kw_iron_return'
        e=run[x,61]
        assert e.name=='underground-belt' and back.dir(e)==12 and dict(e.attrs)['ug']==end
    at((35,69),'transport-belt')
    at((-17,64),'transport-belt')
    if through:
        at((-17,63),'transport-belt',0)
        for x in (-17,-18,-30):at((x,62),'transport-belt',12)
        at((-16,62),'fast-inserter')
    else:
        at((-17,62),'iron-chest')
    for q in [(-18,62),(-17,63),(-16,62)]:assert 'inserter' in starter[q]
    at((8,-31),'inserter',8)
    at((8,-32),'storage-chest')
    assert {f['name'] for f in json.loads(additions[8,-31][3]['filters'])}=={'inserter','transport-belt'}
    if 'kw_district_eastiron.fkp' in plan:
        assert 'decon 19,60,19,60' in plan and occupied[19,61]=='kw_iron_return'
    else:
        assert plan.index('decon 19,60,19,60') < plan.index('backhaul: paste kw_iron_return')
    at((4,-42),'requester-chest')
    for x in (0,8):
        for y in (-39,-45):
            at((x,y),'assembling-machine-2')
            assert not additions[x,y][3].get('recipe')
            assert 'recipe @%d,%d assembling-machine-2 land-mine'%(x,y) in plan
    for y in (-39,-45):at((4,y),'chemical-plant')
    for x in range(-9,8):at((x,-36),'pipe')
    for x,y,d in ((8,67,8),(96 if merged else 95,59,8),(124,67,0)):
        dy=1 if d else -1
        at((x,y),'inserter',d)
        at((x,y+dy),'transport-belt')
        at((x,y-dy),'storage-chest')
    for p in ((-12,37),(-3,40)):at(p,'transport-belt')
    at((-5,40),'long-handed-inserter',4)
    at((-12,38),'inserter',0)
    at((-8,43),'storage-chest')
    for y in (39,40):at((-10,y),'inserter',12)
    print('Coal, steel, plate outlets, direct circuits and explosive inputs clear')


if __name__=='__main__':check()

# Shared stores
