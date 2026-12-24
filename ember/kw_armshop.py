"""Cross-order FK check and supplied bench for the western inserter shop.

python -B kw_armshop.py --lab
The only stock loaded in the laboratory is copper and iron plate. The
campaign always uses the five named orders from kilnway-open.plan.
"""
from collections import Counter
from pathlib import Path
import json, re, sys

from fk.api import Catalog, Oracle, force, judge, read_layout, read_reading
from kw_firstshift import signatures
from kw_nets_test import compiled, interrupt


def shop():
    force(research='none')
    design,table,whole=compiled('armshop')
    plan=Path('kilnway-open.plan').read_text(encoding='utf8')
    names=('armExchange','firstShift','foundryArms','wireAssist','robotBoards')
    stamps=[]
    for tag in names:
        path,=re.findall(r'^  '+tag+r': paste (\w+\.fkp) @0,0 ghosts strict$',plan,re.M)
        stamps.append(read_layout(path))
    assert signatures(whole)==sum(map(signatures,stamps),Counter())
    # Remove both connecting arms, either iron input, the feed to the
    # cable bench or the fast wire hand. Losing capacity also fails.
    interrupt(design,table,whole,[(-10,43),(-5,46),(-5,49),(-5,50),(-11,38),
                                  (-10,41),(-8,48),(-11,44),(-10,46)])
    v=judge(design,whole,table)
    assert len(v.nets)==9 and v.of('shop/orders').got>=.83
    print('Five issued orders, nine FK nets,',len(whole.entities),'sites. End-to-end design target 49.8 arms/min.',flush=True)
    return whole


def fixture(whole):
    cat=Catalog.load()
    starter=read_reading('history90_layout.json').layout
    lookup={starter.xy(e):e for e in starter.entities.values()}
    # End the supplied fixture at the copper pickups. The separately
    # checked western approach feeds the common line outside this area.
    parts=whole.with_entities(remove=[k for k,e in whole.entities.items() if whole.xy(e)[0]<-20])
    extra=[]
    def place(name,x,y):
        extra.append(parts.entity('fixture/'+str(len(extra)),name,x,y,None,()))
    for y in (38,46):
        pole=lookup[-4,y]
        assert pole.name=='medium-electric-pole'
        place(pole.name,-4,y)
    place('roboport',-4,34)
    for x,y in [(-12,37),(-11,37),(-3,40),(-2,41),(-3,46),(-3,49),(-3,50)]:
        place('steel-chest',x,y)
    result=parts.with_entities(add=extra)
    cells=Counter(p for e in result.entities.values() for p in result.cells(cat,e))
    assert max(cells.values())==1
    return result


def run(factory):
    with Oracle(name='kw-armshop',research='none') as o:
        o.paste(factory)
        def send(body):
            return o._send("local s=game.get_surface('oracle') "+body)
        # Replace Oracle's provider stand-in so the real stock conditions
        # on both output hands see the same shared bin as the campaign.
        send("""local old=s.find_entity('steel-chest',{-7.5,43.5})
        local box={name='storage-chest',position=old.position,force=old.force}
        old.destroy()
        assert(s.create_entity(box))
        for _,e in pairs(s.find_entities_filtered{name='steel-chest'}) do
            local item=e.position.x < -10 and 'copper-plate' or 'iron-plate'
            e.insert{name=item,count=1000}
        end""")
        totals=[]
        for minute in range(1,5):
            o.advance(3600)
            row=json.loads(send("""
              local q={orders=0}
              for _,e in pairs(s.find_entities_filtered{type='assembling-machine'}) do
                q[e.get_recipe().name]=e.products_finished
              end
              local box=s.find_entity('storage-chest',{-7.5,43.5})
              q.orders=box.remove_item{name='inserter',count=1000}
              rcon.print(helpers.table_to_json(q))
            """))
            totals.append(row['orders'])
            print('Minute',minute,row,flush=True)
        assert min(totals[1:])>=40,totals
        print('Sustained output',round(sum(totals[1:])/3,2),'inserters/min after startup.')


if __name__=='__main__':
    bench=fixture(shop())
    if '--lab' in sys.argv:run(bench)
