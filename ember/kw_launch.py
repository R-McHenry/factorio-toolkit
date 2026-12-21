"""Wet end of the launch bus. Processors, light-oil solids and rocket fuel."""
from spine_build import Parts
from pathlib import Path
from fk.api import force,Oracle,read_layout
import sys
force(research='none')
def compile_rows():
    a=Parts()
    a.col(266,69,91)
    a.col(267,69,91)
    a.col(274,72,93)
    for y in range(69,92):a.put('pipe',273,y)
    for y in range(71,92,4):
        a.put('assembling-machine-2',270,y,'E recipe=processing-unit')
        a.put('pipe',272,y)
        a.put('fast-inserter',268,y,'W')
        a.put('long-handed-inserter',268,y-1,'W')
        a.put('long-handed-inserter',272,y+1,'W')
        a.pole(268,y+1)
        a.pole(272,y-1)
    a.put('inserter',274,94,'N')
    a.put('storage-chest',274,95)
    a.pole(272,93)
    a.pole(276,96)
    a.save('kw_processors')
    # Cross the two southern mall drops through the six reserved gaps.
    spur=Parts()
    spur.row(264,265,50)
    spur.col(266,50,53)
    spur.under(266,54,56)
    spur.col(266,57,64)
    spur.row(264,266,55)
    spur.col(267,55,64)
    for x in (266,267):
        spur.under(x,65,67)
        spur.col(x,68,68)
    spur.save('kw_chipfeed')
    b=Parts()
    for y in range(69,94):b.put('pipe',285,y)
    for s in (-1,1):
        x=285+3*s
        b.col(x+s*3,71,93,'N')
        b.col(x+s*4,73,93)
        d='W' if s<0 else 'E'
        for y in (72,76,80,84):
            b.put('assembling-machine-2',x,y,('E' if s<0 else 'W')+' recipe=rocket-fuel')
            b.put('pipe',285+s,y)
            b.put('fast-inserter',x+s*2,y,d)
            b.put('long-handed-inserter',x+s*2,y+1,'E' if s<0 else 'W')
            b.pole(x+s*2,y-1)
        for y in (89,93):
            b.put('chemical-plant',x,y,('E' if s<0 else 'W')+' recipe=solid-fuel-from-light-oil')
            b.put('pipe',285+s,y-1)
            b.put('fast-inserter',x+s*2,y,'E' if s<0 else 'W')
            b.pole(x+s*2,y-1)
        b.put('inserter',x+s*4,94,'N')
        b.put('storage-chest',x+s*4,95)
    b.pole(285,95)
    b.pole(281,95)
    b.pole(289,95)
    b.save('kw_propellant')
    return a,b

if __name__=='__main__':
    a,b=compile_rows()
    if '--check' in sys.argv:quit()
    lab=Parts()
    lab.lines=a.lines+b.lines
    lab.put('steel-chest',266,67)
    lab.put('fast-inserter',266,68,'N')
    lab.col(267,60,68)
    for y in range(60,63):
        for x,d in [(265,'W'),(269,'E')]:
            lab.put('steel-chest',x,y)
            lab.put('fast-inserter',(x+267)//2,y,d)
    lab.pole(268,63)
    lab.pole(266,63)
    lab.pole(268,68)
    lab.save('lab_kw_launch')
    with Oracle(research='none') as o:
        o.paste(read_layout('lab_kw_launch.fkp'),x=-266,y=-67)
        o._send("""local s=game.get_surface('oracle')
        for _,e in pairs(s.find_entities_filtered{type='container'}) do if e.position.y<1 then
            e.insert{name=e.position.y>0 and 'advanced-circuit' or 'electronic-circuit',count=6000}
        end end""")
        # Keep the two fluid networks supplied. Measure completed items in the three real bins.
        for i in range(36):
            o._send("""local s=game.get_surface('oracle')
            for _,e in pairs(s.find_entities_filtered{type='pipe'}) do
                e.insert_fluid{name=e.position.x<12 and 'sulfuric-acid' or 'light-oil',amount=100}
            end""")
            o.advance(600)
            if i in (11,35):
                print(o._send("""local t={}
                for _,e in pairs(game.get_surface('oracle').find_entities_filtered{type='container'}) do
                    if e.position.y>20 then t[tostring(e.position.x)]=e.get_inventory(defines.inventory.chest).get_contents() end
                end
                rcon.print(helpers.table_to_json(t))"""),flush=True)
