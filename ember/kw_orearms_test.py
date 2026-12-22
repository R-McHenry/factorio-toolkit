"""Run the mine, both long belts, the head smelters and arm wing in Factorio.

The Oracle supplies power, ore under the drills, and a coal chest in place of
the existing coal belt. No plates, gears, boards or starter kits are injected.
"""
from collections import Counter
from pathlib import Path
import re
import sys
from fk.api import Oracle,force,read_layout
from kw_headwater import SUPPLY


def rig(fast=False):
    stamps={tag:(stem,int(x),int(y)) for tag,stem,x,y in
            re.findall(r'^  (\w+): paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',Path('kilnway.plan').read_text(),re.M)}
    site=read_layout('kw_stores_arms.fkp')
    extra=[]
    def add(name,x,y,d=None,a=()):
        extra.append(site.entity(f'test/arm{len(extra)}',name,x,y,d,a))
    for tag in SUPPLY:
        if tag in ('armWing','starterReach','eastpit','south','busPort'):continue
        stem,i,j=stamps[tag]
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            # Keep the arm port for the three output limits. Omit the eastern chain.
            if e.name=='roboport' and tag!='reach': continue
            x,y=l.xy(e)
            attrs=dict(e.attrs)
            if e.name=='electric-mining-drill':
                attrs['resource']={'northpit':'copper-ore','eastOre':'iron-ore'}[tag]
            name=e.name
            if fast and (x+i,y+j)==(51,26):
                assert name=='inserter'
                name='fast-inserter'
            add(name,x+i,y+j,l.dir(e),attrs)
    add('steel-chest',50,26)
    return site.with_entities(add=extra)


def test():
    force(research='none')
    site=rig('--fast' in sys.argv)
    print(len(site.entities),'entities in supplied mine to arm test',flush=True)
    with Oracle(research='none') as o:
        o.paste(site)
        o._send("""local s=game.get_surface('oracle')
            s.find_entity('steel-chest',{50.5,26.5}).insert{name='coal',count=2000}""")
        for minutes in range(4,25,4):
            o.advance(4*3600)
            result=o.reading(None)
            stock=Counter()
            bench={}
            drills=Counter()
            ovens=Counter()
            cold=Counter()
            for k,e in result.layout.entities.items():
                q=result.layout.xy(e)
                v=result.seen[k]
                if q==(92,77):stock.update({n:c for _,n,c in v.holds})
                if e.name.startswith('assembling-machine'):bench[q]=(v.doing,[(n,c) for _,n,c in v.holds])
                if e.name=='electric-mining-drill':drills[v.doing]+=1
                if 'furnace' in e.name:
                    ovens[v.doing]+=1
                    if v.doing=='no_fuel':cold[q[0]]+=1
            print(minutes,'min',dict(stock),dict(drills),dict(ovens),'cold by x',dict(cold),flush=True)
        print('Benches',bench)
        assert sum(drills.values())==20 and sum(ovens.values())==34  # 14 iron, 12 copper, 8 steel
        assert all(stock[k] for k in ('inserter','long-handed-inserter','fast-inserter')),stock


if __name__=='__main__':test()
