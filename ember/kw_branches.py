"""Check the added steel, iron, circuit, coal and explosive feeds against a real starter."""
from collections import Counter
from functools import lru_cache
from math import dist
import json
import re
from pathlib import Path

from fk.api import Catalog, read_layout
from kw_materials import observe


def check():
    cat=Catalog.load()
    plan=Path('kilnway.plan').read_text()
    _,_,sites,_=observe('kw_gear144')
    site=sites[-1][1]
    starter={(x,y):n for x,y,n in site}
    stems={'kw_blast','kw_blastfinish','kw_coalspur','kw_crate_green','kw_localsteel',
           'kw_stocktap','kw_swarm','kw_pitfuel','kw_reserve','kw_redtap','kw_reclaim'}
    occupied={}
    additions={}
    counts=Counter()
    placements=re.findall(r'^  (?:\w+: )?paste (\w+)\.fkp @(-?\d+),(-?\d+)',plan,re.M)
    @lru_cache(None)
    def layout(stem):return read_layout(stem+'.fkp')
    for stem,a,b in placements:
        l=layout(stem)
        for e in l.entities.values():
            for x,y in l.cells(cat,e):
                q=x+int(a),y+int(b)
                if stem in stems:
                    assert q not in additions,(q,stem)
                    additions[q]=(stem,e.name,l.dir(e) or 0,dict(e.attrs))
                    counts[stem]+=1
                else:occupied[q]=stem
    overlaps=set(occupied)&set(additions)
    assert not overlaps,[(q,occupied[q],additions[q][0]) for q in overlaps]
    # The pre-retrofit view contains the coal requester and its three arms.
    assert set(additions)&set(starter)=={(-16,62),(-17,62),(-18,62),(-17,63)}
    assert 'decon -18,62,-16,62' in plan and 'decon -17,63,-17,63' in plan
    assert set(counts)==stems
    assert counts['kw_stocktap']==6
    def at(q,n,d=None):
        if q in additions:
            _,name,facing,_=additions[q]
            assert (name==n and (d is None or d==facing)),(q,n,name,d,facing)
        else:assert starter[q]==n,(q,n,starter.get(q))
    for p,q in [((54,44),(54,47)),((54,47),(54,52)),((9,70),(9,65)),((94,56),(96,57)),((-4,38),(-10,38)),
                ((-10,38),(-9,42)),((-3,-27),(-3,-33)),((-3,-33),(0,-32)),
                ((0,-32),(5,-32)),((5,-32),(9,-32))]:
        assert dist(p,q)<=7.5
        assert re.search(r'wire @%d,%d (?:medium|small)-electric-pole @%d,%d small-electric-pole copper'%(*p,*q),plan)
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
        at((54,y),'storage-chest')
    # Filter the mixed quarry bin. Cross the main iron return below grade.
    at((44,49),'storage-chest')
    at((44,50),'fast-inserter',0)
    attrs=additions[44,50][3]
    assert attrs['use_filters']=='true' and json.loads(attrs['filters'])[0]['name']=='coal'
    for x in range(40,45):at((x,51),'transport-belt',12)
    for y in (*range(51,59),*range(65,69)):at((39,y),'transport-belt',8)
    for y,end in ((59,'in'),(64,'out')):
        at((39,y),'underground-belt',8)
        assert additions[39,y][3]['ug']==end
    for x in range(36,40):at((x,69),'transport-belt',12)
    assert occupied[39,61]=='kw_iron_return'
    at((35,69),'transport-belt')
    at((-17,64),'transport-belt')
    for x,d in ((-17,12),(-16,4)):
        at((x,63),'splitter',0)
        at((x,62),'transport-belt',d)
    at((-18,62),'transport-belt',12)
    for x in [-19,-15]:at((x,62),'transport-belt')
    # Two inputs from the same bin. The long hand bridges the middle tile.
    # Keep the combat stock in the requester. Only plates may reach the
    # side feed at (6,-30). Recover completed goods at the downstream end.
    at((5,-31),'long-handed-inserter',0)
    at((5,-29),'transport-belt',4)
    at((6,-29),'transport-belt',0)
    at((6,-30),'transport-belt')
    at((8,-30),'transport-belt')
    at((8,-31),'inserter',8)
    at((8,-32),'storage-chest')
    for q,wanted in [((5,-31),{'iron-plate'}),((8,-31),{'inserter','transport-belt'})]:
        attrs=additions[q][3]
        assert attrs['use_filters']=='true'
        assert {f['name'] for f in json.loads(attrs['filters'])}==wanted
    assert plan.index('decon 19,60,19,60') < plan.index('backhaul: paste kw_iron_return')
    assert plan.index('charges: paste kw_blastfinish') < plan.index('when built charges and research land-mine')
    assert 'recipe @2,-34 assembling-machine-1 land-mine' in plan
    assert not additions[2,-34][3].get('recipe')
    at((5,-33),'requester-chest')
    at((4,-33),'inserter',4)
    at((6,-33),'inserter',12)
    at((5,-34),'long-handed-inserter',4)
    for x in (-1,0,2,8):
        at((x,-34),{-1:'storage-chest',0:'inserter',2:'assembling-machine-1',8:'chemical-plant'}[x])
    for x in range(-9,8):at((x,-36),'pipe')
    for x,y,d in ((8,67,8),(95,59,8),(124,67,0)):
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
