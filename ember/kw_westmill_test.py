"""Run the two independent ore lines in a supplied Factorio lab."""
from collections import Counter
from fk.api import Oracle, force, read_layout


def fixture():
    site = read_layout('kw_westmill_bank.fkp')
    extra = []
    def put(n,x,y,d=None,a=()):
        extra.append(site.entity(f'bench/test{len(extra)}',n,x,y,d,a))
    for name in ['kw_westmill_pit','kw_westmill_bridge','kw_westhopper']:
        layout=read_layout(name+'.fkp')
        for e in layout.entities.values():
            attrs=dict(e.attrs)
            if e.name=='electric-mining-drill':
                attrs['resource']='iron-ore'
            put(e.name,*layout.xy(e),layout.dir(e),attrs)
    # The relay carries this pole. The lab feeds only coal.
    put('small-electric-pole',-78,49)
    for x in range(-76,-69):
        put('transport-belt',x,60,4)
    for x in [-76,-74,-72,-70]:
        for k in [-1,1]:
            put('fast-inserter',x,60+k,0 if k>0 else 8)
            put('steel-chest',x,60+2*k)
            put('small-electric-pole',x+1,60+k)
    return site.with_entities(add=extra)


def run():
    force(research='none')
    with Oracle(research='none') as o:
        o.paste(fixture())
        prev=0
        for minute in range(1,13):
            o._send("""local s=game.get_surface('oracle')
            s.find_entity('iron-chest',{-77.5,50.5}).insert{name='coal',count=200}""")
            o.advance(3600)
            if minute not in (3,6,9,12):
                continue
            a=o.reading(None)
            total=0
            ovens=Counter()
            drills=Counter()
            for key,e in a.layout.entities.items():
                state=a.seen[key]
                if e.name=='steel-chest':
                    total+=sum(n for _,item,n in state.holds if item=='iron-plate')
                elif e.name=='stone-furnace':
                    ovens[state.doing]+=1
                elif e.name=='electric-mining-drill':
                    drills[state.doing]+=1
            rate=(total-prev)/3
            print(minute,'min',total,'plates',round(rate,1),'per minute',dict(ovens),dict(drills),flush=True)
            for key,e in a.layout.entities.items():
                x,y=a.layout.xy(e)
                if y in (55,65) and -108<=x<=-77:
                    items=a.seen[key].holds
                    assert len({lane for lane,n,k in items if n=='coal'})<=1,((x,y),items)
            prev=total
        assert sum(ovens.values())==32 and sum(drills.values())==20
        assert rate>=580,rate


if __name__=='__main__':
    run()
