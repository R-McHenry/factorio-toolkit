"""Build only the additions needed to retrofit the three-hour Kilnway field."""
from pathlib import Path
from dataclasses import replace
from fk.api import Catalog,read_layout,write_layout,force
import json
from kw_nets_test import compiled,check


def build():
    force(research='none')
    cat=Catalog.load()
    # Recorded on kilnway_three. Include empties to test additions as well
    # as removals without depending on the full live-game observation.
    field={(x,y):name for x,y,name in json.loads(Path('kw_three_sites.json').read_text())}
    def sites(l):return {l.xy(e):(e.name,l.dir(e) or 0,dict(e.attrs).get('ug'))for e in l.entities.values()}
    old,new=[read_layout('kw_'+s+'.fkp') for s in ('crank','underdrive')]
    a,b=map(sites,(old,new))
    assert all(field[p]==v[0] for p,v in a.items())
    drop={p for p in a if a[p]!=b.get(p)}
    add={p for p in b if b[p]!=a.get(p)}
    assert all(field[p] is None for p in add-drop)
    ranges=[(-45,42,-45,42),(-43,42,-41,42),(-39,42,-39,42),(-37,42,-34,42),
            (-32,42,-32,42),(-30,42,-30,42),(-28,42,-27,42),
            (-26,33,-26,34),(-26,36,-26,36),(-26,38,-26,38)]
    assert drop=={(i,j) for x,y,u,v in ranges for i in range(x,u+1)for j in range(y,v+1)}
    def patch(layout,keep,name):
        mini=layout.with_entities(remove={k for k,e in layout.entities.items() if layout.xy(e) not in keep})
        path=name+'.fkp'
        write_layout(replace(mini,name=name,wires=()),path,catalog=cat)
        return sites(read_layout(path))
    built={p:v for p,v in a.items() if p not in drop}
    built.update(patch(new,add,'kw_three_tunnels'))
    assert built==b
    d,t,_=compiled('crank')
    check(d,t,new)
    gear=read_layout('kw_clockwork.fkp')
    assert field[4,5]=='assembling-machine-1' and field[4,8]=='storage-chest'
    assert field[4,7]=='inserter' and field[2,5] is None
    assert patch(gear,{(2,5)},'kw_three_hand')=={(2,5):('inserter',4,None)}
    print('Old feed',len(a),'sites. Recover',len(drop),'add',len(add),'final',len(b),flush=True)
    print('Gear press reuses three installed sites and adds the FK transfer arm.')
    if Path('three-frontier.plan').exists():
        text=Path('three-frontier.plan').read_text()
        assert all(f'clear{i}: decon {x},{y},{u},{v}' in text for i,(x,y,u,v) in enumerate(ranges))
        assert all(f'built clear{i}' in text for i in range(len(ranges)))


if __name__=='__main__':
    build()
