"""Verify the five western machines and both paths across the coal belt.

Test the original intake and the replacement pickups against the physical
stamps in the campaign. Supply the shop with only iron, copper and steel.
"""
from collections import Counter
import json
import sys

from fk.api import Catalog, Oracle, force, read_layout
from kw_firstshift import signatures
from kw_nets_test import compiled, interrupt


def check():
    force(research='none')
    tests={
        'machinefeed':(8,[(-60,10),(-70,37),(-69,41),(-78,45),(-75,54),(-44,43),
                          (-75,42),(-72,46),(-73,48),(-71,48),(-72,57)]),
        'linepress':(4,[(-75,53),(-74,50),(-59,9),(-43,44),(-69,37)]),
        'linepress_out':(2,[(-73,48),(-71,48)]),
        'presslift_gears':(3,[(-77,39),(-77,41),(-74,42)])}
    for name,(count,cuts) in tests.items():
        d,t,l=compiled(name)
        assert len(d.nets)==count
        interrupt(d,t,l,cuts)
        assert signatures(l)==signatures(read_layout('kw_'+name+'.fkp'))
        print(name,len(l.entities),'sites',count,'nets',len(cuts),'cuts detected',flush=True)
    assert not signatures(read_layout('kw_linepress_out.fkp'))-signatures(read_layout('kw_machinefeed.fkp'))


def fixture(detour):
    base=read_layout('kw_machinefeed.fkp')
    holes={(-75,54),(-75,50),(-60,8),(-77,40),(-44,44)} if detour else set()
    remove=[k for k,e in base.entities.items() if base.xy(e) in holes]
    assert len(remove)==len(holes)
    extra=[]
    def put(n,x,y,d=0,attrs=()):
        extra.append(base.entity('test/w'+str(len(extra)),n,x,y,d,attrs))
    for name in ('linepress','presslift_gears'):
        l=read_layout('kw_'+name+'.fkp')
        for e in l.entities.values():put(e.name,*l.xy(e),l.dir(e) or 0,e.attrs)
    inputs=[(-76,60,'iron-plate'),(-75,60,'iron-plate'),(-60,7,'copper-plate'),
            (-59,7,'copper-plate'),(-44,45,'steel-plate'),(-43,45,'steel-plate')]
    for x,y,_ in inputs:put('steel-chest',x,y)
    # Output arms read the logistics network even when its chest is empty.
    put('roboport',-81,47)
    put('storage-chest',-72,58)
    put('small-electric-pole',-80,50)
    put('small-electric-pole',-77,58)
    put('small-electric-pole',-44,42)
    out=base.with_entities(remove=remove,add=extra)
    cat=Catalog.load()
    cells=Counter(p for e in out.entities.values() for p in out.cells(cat,e))
    assert max(cells.values())==1,[p for p,n in cells.items() if n>1]
    return out,inputs


def lab(detour):
    layout,inputs=fixture(detour)
    with Oracle(name='kw-bench-port',research='none') as o:
        p=o.paste(layout)
        print('Missing sites' if detour else 'Full shop',p.revived,'revived,',p.dark,'dark',flush=True)
        assert p.revived==len(layout.entities) and not p.dark
        def send(body):return o._send("local s=game.get_surface('oracle')\n"+body)
        send('\n'.join("s.find_entity('steel-chest',{%s,%s}).insert{name='%s',count=2000}"%(x+.5,y+.5,n)
                        for x,y,n in inputs))
        # Oracle represents the receiving storage chest with a steel chest.
        # Count both products at the physical outlet before the stock caps bind.
        for minute in (4,8,12):
            o.advance(4*3600)
            result=json.loads(send("""
            local box=s.find_entities_filtered{position={-71.5,58.5},type={'container','logistic-container','infinity-container'}}[1]
            local a={basic=box.get_item_count('assembling-machine-1'),
                     upgrade=box.get_item_count('assembling-machine-2')}
            for _,e in pairs(s.find_entities_filtered{type='assembling-machine'}) do
              a[e.get_recipe().name]=e.products_finished
            end
            rcon.print(helpers.table_to_json(a))"""))
            print(minute,result,flush=True)
            if minute==8:assert min(result.values())>0,result
        assert len(result)==7 and min(result.values())>0,result
        assert min(result['basic'],result['upgrade'])>=(10 if detour else 18),result


if __name__=='__main__':
    check()
    if '--lab' in sys.argv:
        lab(False)
        lab(True)
