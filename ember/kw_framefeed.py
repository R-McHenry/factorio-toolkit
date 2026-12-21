"""Frame inputs from the science bay, plate bus and existing starter fluid plants."""
import sys
from fk.api import force, read_layout, Oracle
from spine_build import Parts

def supply():
    p = Parts()
    def tube(x, y, end, d='S'):
        x2, y2 = ((x,end) if d in 'NS' else (end,y))
        assert 2 <= abs(x-x2)+abs(y-y2) <= 10
        p.put('pipe-to-ground', x, y, dict(S='N', N='S', E='W')[d])
        p.put('pipe-to-ground', x2, y2, d)
    # Starter taps at -19,-15 (lubricant) and 2,-22 (acid).
    # Both headers cross the north ore belts below grade.
    tube(-19,-16,-25,'N')
    tube(-19,-26,-30,'N')
    tube(2,-23,-31,'N')
    for x,y,right in [(-19,-31,201),(2,-32,206)]:
        p.put('pipe',x,y)
        for i in range(x+1,right,11):
            tube(i,y,min(i+10,right-1),'E')
        p.put('pipe',right,y)
    for x,y in [(201,-30),(206,-31)]:
        tube(x,y,-21)
        for i in (-20,-9,2,13,24):tube(x,i,i+10)
        tube(x,35,40)
    # Tee at 206,42 leaves the east end available to the processors.
    for y in (41,42):p.put('pipe',206,y)
    tube(207,42,213,'E')
    p.put('pipe',214,42)
    for a,b in [(43,48),(49,52),(53,61),(62,70),(71,80)]:tube(206,a,b)
    for y in (81,82):p.put('pipe',206,y)
    p.put('pipe',201,41)
    for a,b in [(42,52),(53,61),(62,72),(73,83),(84,94),(95,100),(101,111),(112,121)]:
        tube(201,a,b)

    # One 15/min battery plant. Withdraw from the south sides of both plate belts.
    p.put('inserter',204,61,'N')
    p.under(204,62,64)
    p.under(204,65,68)
    p.col(204,69,85)
    p.put('inserter',203,64,'N')
    p.under(203,65,69)
    p.col(203,70,85)
    p.put('chemical-plant',207,84,'N recipe=battery')
    p.put('long-handed-inserter',205,83,'W')
    p.put('inserter',205,84,'W')
    p.put('inserter',207,86,'N')
    p.row(207,208,87)
    p.col(209,87,100)
    p.under(209,101,104)
    p.under(209,105,108)
    p.col(209,109,113)
    p.under(209,114,116)
    p.col(209,117,121)

    # Tap engines and green circuits before the copper cable joins.
    p.put('inserter',210,58,'N')
    for a,b in [(59,61),(62,64),(65,68)]:p.under(210,a,b)
    p.col(210,69,101)
    p.put('fast-inserter',213,71,'E')
    p.col(212,71,102)
    for x,y,last in [(194,102,210),(195,103,212)]:
        p.row(x+1,last,y,'W')
        p.col(x,y,104)
        p.under(x,105,108)
        p.col(x,109,121)
    for xy in [(211,59),(205,62),(212,69),(205,69),(205,76),(205,80),(205,85)]:
        p.pole(*xy)
    p.save('kw_framefeed')

def test():
    # Join both real layouts. Only raw inputs and a final collection bin use fixtures.
    l = read_layout('kw_framefeed.fkp')
    f = read_layout('kw_frames.fkp')
    assert not (l.entities.keys() & f.entities.keys())
    fixtures = [l.entity(k,e.name,*f.xy(e),f.dir(e),e.attrs) for k,e in f.entities.items()]
    def add(n,x,y,d=None):
        fixtures.append(l.entity(f'lab{x}_{y}',n,x,y,d))
    for x,y in [(204,60),(203,63),(210,57),(214,71),(207,120),(217,132)]:
        add('steel-chest',x,y)
    add('inserter',207,121,0)
    add('inserter',216,132,12)
    add('small-electric-pole',206,119)
    add('small-electric-pole',216,131)
    add('pipe',-19,-15)
    add('pipe',2,-22)
    l = l.with_entities(add=fixtures)._replace(wires=l.wires+f.wires)
    with Oracle(research='none') as o:
        o.paste(l)
        o._send("""local s=game.get_surface('oracle')
        local feeds={[204]='iron-plate',[203]='copper-plate',[210]='engine-unit',
            [214]='electronic-circuit',[207]='steel-plate'}
        for _,e in pairs(s.find_entities_filtered{type='container'}) do
            local item=feeds[math.floor(e.position.x)]
            if item then e.insert{name=item,count=800} end
        end""")
        counts=[]
        for i in range(36):
            o._send("""local s=game.get_surface('oracle')
            for _,e in pairs(s.find_entities_filtered{type='pipe'}) do
                if e.position.x<0 and math.floor(e.position.y)==-15 then
                    e.insert_fluid{name='lubricant',amount=1000}
                elseif math.floor(e.position.x)==2 and math.floor(e.position.y)==-22 then
                    e.insert_fluid{name='sulfuric-acid',amount=1000}
                end
            end""")
            o.advance(600)
            if i in (11,35):
                count=int(o._send("""local s=game.get_surface('oracle')
                local box=s.find_entity('steel-chest',{217.5,132.5})
                rcon.print(box.get_inventory(defines.inventory.chest).get_item_count('flying-robot-frame'))"""))
                counts.append(count)
                print((i+1)*10,'seconds',count,'frames',flush=True)
        rate=(counts[-1]-counts[0])/4
        print('frames/min',rate)
        if rate<6:
            a=o.reading(None)
            print([(e.piece.xy(a.layout.node),a.seen[k].doing,a.seen[k].holds)
                   for k,e in a.layout.entities.items() if e.name in ('pipe','steel-chest','chemical-plant','assembling-machine-2')])
            print(o._send("""local s=game.get_surface('oracle')
            for _,e in pairs(s.find_entities_filtered{type='pipe-to-ground'}) do
                local x,y=math.floor(e.position.x),math.floor(e.position.y)
                if x>=201 then
                    rcon.print(x..','..y..' '..helpers.table_to_json(e.get_fluid_contents()))
                end
            end"""))
        assert rate>=6, 'below target'

if __name__=='__main__':
    force(research='none')
    supply()
    if '--test' in sys.argv:test()
