"""Private fixture for kw_beltmill. Reproduce the three existing belts."""
from collections import Counter
from fk.api import force,read_layout,Oracle


def test():
    force(research='none')
    l=read_layout('kw_beltmill.fkp')
    fixture=[]
    def put(n,x,y,d=None,attrs=()):
        fixture.append(l.entity(f'lab{x}_{y}',n,x,y,d,attrs))
    # Iron ore moves north, coal sideloads on its opposite lane.
    for y in range(68,84):put('transport-belt',-1,y,0)
    for x in range(18):put('transport-belt',x,69,12)
    for x in range(15):put('transport-belt',x,68,4)
    put('steel-chest',1,83)
    put('fast-inserter',0,83,4)
    put('small-electric-pole',-2,81)
    put('steel-chest',17,67)
    put('fast-inserter',17,68,0)
    put('small-electric-pole',16,66)
    # Withdraw plates and sample continuing coal demand west of the new tap.
    put('inserter',-2,69,4,{'use_filters':'true','filters':'[{"index":1,"name":"coal"}]'})
    put('steel-chest',-3,69)
    put('small-electric-pole',-2,67)
    put('fast-inserter',14,67,8)
    put('steel-chest',14,66)
    put('small-electric-pole',13,66)
    l=l.with_entities(add=fixture)
    with Oracle(research='none') as o:
        o.paste(l)
        o._send("""local s=game.get_surface('oracle')
        s.find_entity('steel-chest',{1.5,83.5}).insert{name='iron-ore',count=1800}
        s.find_entity('steel-chest',{17.5,67.5}).insert{name='coal',count=1800}""")
        prev=Counter()
        for minute in (2,6):
            o.advance(3600*(2 if minute==2 else 4))
            a=o.reading(None)
            totals=Counter()
            furnaces=[]
            for k,e in a.layout.entities.items():
                xy=a.layout.xy(e)
                if xy in ((-3,69),(14,66)):
                    for _,item,n in a.seen[k].holds:totals[item]+=n
                if e.name=='stone-furnace':
                    furnaces.append((xy,a.seen[k].doing,a.seen[k].holds))
            print(minute,'minutes:',dict(totals),flush=True)
            if minute==2:prev=totals
        rates={k:(totals[k]-prev[k])/4 for k in ('iron-plate','coal')}
        print('per minute',rates,flush=True)
        if rates['iron-plate']<100:print(furnaces)
        assert rates['iron-plate']>=85 and rates['coal']>0


if __name__=='__main__':test()
