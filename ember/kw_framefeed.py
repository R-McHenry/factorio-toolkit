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
    # Lubricant crosses under the acid header at (201,-31).
    for x,y,right in [(-19,-31,206),(2,-32,201)]:
        p.put('pipe',x,y)
        for i in range(x+1,right,11):
            if y==-31 and i==191:
                tube(191,y,198,'E')
                tube(199,y,205,'E')
                break
            tube(i,y,min(i+10,right-1),'E')
        p.put('pipe',right,y)
    for x,y in [(206,-30),(201,-31)]:
        tube(x,y,-21)
        for i in (-20,-9,2,13,24):tube(x,i,i+10)
        tube(x,35,40)
    # Tee at 201,42 leaves the east end available to the processors.
    for y in (41,42):p.put('pipe',201,y)
    tube(202,42,212,'E')
    for x in (213,214):p.put('pipe',x,42)
    for a,b in [(43,52),(53,61),(62,72),(73,82)]:tube(201,a,b)
    for a,b in [(41,48),(49,52),(53,61),(62,70),(71,80),(81,86)]:tube(206,a,b)
    for x in (204,205,206):p.put('pipe',x,87)
    tube(204,88,98)
    tube(204,99,109)

    # One 15/min battery plant. Withdraw from the south sides of both plate belts.
    p.put('inserter',204,61,'N')
    p.under(204,62,64)
    p.under(204,65,68)
    p.col(204,69,84)
    p.put('inserter',203,64,'N')
    p.under(203,65,69)
    p.col(203,70,84)
    p.put('chemical-plant',200,84,'N recipe=battery')
    p.put('long-handed-inserter',202,83,'E')
    p.put('inserter',202,84,'E')
    p.put('inserter',200,86,'N')

    # Steel and batteries shift two columns at the end of the oil equipment bay.
    p.put('inserter',198,67,'N')
    for x,first,last in [(198,68,101),(200,87,102)]:
        p.col(x,first,last-1)
        p.row(x-1,x,last,'W')
        p.col(x-2,last,104)
    # Engines and circuits drop straight down beside the battery unit.
    p.put('inserter',211,58,'N')
    for a,b in [(59,61),(62,64),(65,68)]:p.under(211,a,b)
    p.col(211,69,104)
    p.put('long-handed-inserter',212,71,'E')
    p.col(210,71,104)
    for x in (196,198,210,211):
        p.under(x,105,108)
        p.col(x,109,109)
    for xy in [(210,59),(205,62),(212,69),(205,69),(199,69),(205,76),
               (202,80),(202,85),(202,91),(202,97),(202,103)]:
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
    for x,y in [(204,60),(203,63),(211,57),(214,71),(198,66),(217,122)]:
        add('steel-chest',x,y)
    add('inserter',216,122,12)
    add('small-electric-pole',216,121)
    add('pipe',-19,-15)
    add('pipe',2,-22)
    l = l.with_entities(add=fixtures)._replace(wires=l.wires+f.wires)
    with Oracle(research='none') as o:
        o.paste(l)
        o._send("""local s=game.get_surface('oracle')
        local feeds={[204]='iron-plate',[203]='copper-plate',[211]='engine-unit',
            [214]='electronic-circuit',[198]='steel-plate'}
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
                local box=s.find_entity('steel-chest',{217.5,122.5})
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
