"""East bus head and a repeatable 30 chemical science/min bay."""
from pathlib import Path
from spine_build import Parts, build

def east():
    p=Parts()
    # Drop columns for greens, copper, chemistry, engines. Preserve through belts.
    for y,start,tap,cross in [(53,209,222,[231]),(55,207,214,[222]),
          (57,207,228,[214,222]),(60,207,None,[]),
          (63,207,218,[228]),(66,207,None,[])]:
        for x in range(start,233):
            if x in cross:continue
            if x+1==tap:p.put('splitter',x,y+1,'E')
            elif x+1 in cross:p.put('underground-belt',x,y,'E ug=in')
            elif x-1 in cross:p.put('underground-belt',x,y,'E ug=out')
            else:p.row(x,x,y)
    p.col(214,56,56)
    p.under(214,57,61)
    p.under(214,62,67)
    p.col(218,64,64)
    p.under(218,65,67)
    p.col(222,54,54)
    p.under(222,55,57)
    p.under(222,58,61)
    p.under(222,62,67)
    p.col(228,58,58)
    p.under(228,59,62)
    p.under(228,63,67)
    for x in (197,203,208,212):p.pole(x,67)
    for y in (52,58,64):p.pole(212,y)
    p.save('sb_east')

    p=Parts()
    # Lift plastic beside the chemical plant and thread the smelter outlets.
    p.row(93,95,100,'W')
    p.col(92,100,101)
    p.row(92,109,102)
    p.col(110,96,102,'N')
    for a,b in [(95,93),(64,62),(61,59)]:
        p.put('underground-belt',110,a,'N ug=in')
        p.put('underground-belt',110,b,'N ug=out')
    p.col(110,65,92,'N')
    p.row(110,110,58)
    for a,b in [(111,115),(132,134)]:
        p.put('underground-belt',a,58,'E ug=in')
        p.put('underground-belt',b,58,'E ug=out')
    p.row(116,131,58)
    p.row(135,139,58)
    p.col(140,47,58,'N')
    p.row(140,199,46)
    p.put('splitter',200,47,'E')
    p.col(201,47,50)
    p.row(201,208,51)
    p.col(209,51,52)
    p.row(210,210,51,'W')
    p.put('inserter',211,51,'E')
    p.save('sb_chemfeed')
    p=Parts()
    p.row(201,232,46)
    p.put('splitter',233,46,'E')
    p.row(234,234,46)
    p.col(235,46,46)
    p.save('sb_resin')
    p=Parts()
    p.put('requester-chest',212,51)
    p.save('sb_sulfur_in')
    p=Parts()
    p.put('inserter',8,-22,'N')
    p.put('storage-chest',8,-21,'bar=1')
    p.save('sb_sulfur_out')
    # Retain the legacy coal supply but bypass its storage transfer.
    old=Path('kw_polyfeed.ent').read_text().split('transport-belt -1,6 W')[0]
    assert 'small-electric-pole -2,4' in old
    Path('sb_polyfeed.ent').write_text(old.strip()+'\n')
    Path('sb_polyfeed.fk').write_text('coal = Literal<file="sb_polyfeed.ent"> @(96,94)\n')
    build('sb_polyfeed')
    science()
    build('sb_fast')
    build('sb_blueport')
    for layout in ('sb_guardshop','sb_guardbins','sb_guard'):
        build(layout)
    # Reuse the first board cell and its northbound collector.
    p=Parts()
    p.under(144,79,81)
    p.col(154,79,81)
    p.col(142,81,94,'N')
    for y in (88,94):p.put('inserter',146,y,'E')
    p.put('underground-belt',145,88,'W ug=in')
    p.put('underground-belt',143,88,'W ug=out')
    p.row(143,145,94,'W')
    p.save('sb_moreboards','''import Boards from "sb_boards.fk"
second = Boards @(144,82)
joins = Literal<file="sb_moreboards.ent"> @(0,0)
''')

def science():
    # Local origin (214,68). Two parallel rows share chemistry and red circuits.
    p=Parts()
    p.col(0,0,5)
    p.row(0,0,6)
    p.col(1,6,26)
    p.col(4,0,0)
    p.put('fast-inserter',4,1,'N')
    p.put('fast-inserter',3,5,'N')
    p.put('fast-inserter',5,5,'N')
    p.row(2,5,6,'W')
    p.pole(2,1)
    p.pole(2,7)
    p.col(8,0,31)
    p.row(14,14,0)
    p.col(15,0,32)
    p.col(7,9,32)
    p.row(7,8,33)
    p.col(9,9,33,'N')
    p.col(16,4,32,'N')
    p.put('inserter',16,3,'S')
    p.pole(14,3)
    p.pole(14,6)
    p.pole(6,6)
    p.pole(10,6)
    src=['import Assembler, Chest from "machines.fk"',
         'module ScienceBay box (0,0) (16,33) {',
         '  runs = Literal<file="sb_science.ent"> @(0,0)',
         '  port greens: in electronic-circuit @(0,0,n)',
         '  port copper: in copper-plate @(4,0,n)',
         '  port plastic, sulfur: in plastic-bar | sulfur @(8,0,n)',
         '  port motors: in engine-unit @(14,0,n)',
         '  cable = Assembler<entity=assembling-machine-2,recipe=copper-cable> @(4,3)',
         '  bin = Chest<entity=storage-chest> @(16,2)']
    for i in range(8):
        y=10+3*i
        if i<6:
            src.append(f'  red{i} = Assembler<entity=assembling-machine-2,recipe=advanced-circuit> @(4,{y})')
            p.put('fast-inserter',2,y,'W')
            p.put('inserter',6,y,'W')
            p.put('long-handed-inserter',6,y-1,'E')
            for x in (2,6):p.pole(x,y+1)
        src.append(f'  blue{i} = Assembler<entity=assembling-machine-2,recipe=chemical-science-pack> @(12,{y})')
        p.put('inserter',10,y,'W')
        p.put('long-handed-inserter',10,y-1,'W')
        p.put('inserter',14,y,'E')
        p.put('long-handed-inserter',14,y-1,'W')
        for x in (10,14):p.pole(x,y+1)
    def ends(prefix,port,n):
        return ', '.join(f'{prefix}{i}.{port}' for i in range(n))
    r,b=ends('red','feed',6),ends('blue','feed',8)
    for name,a,z in [('metal','copper','cable.feed'),('winding','cable.take',r),
                     ('chips','greens',r),('bars','plastic',r),('advanced',ends('red','take',6),b),
                     ('yellow','sulfur',b),('engines','motors',b),('packs',ends('blue','take',8),'bin.fill')]:
        src.append(f'  net {name}: {a} -> {z}')
    src+=['}','pair = ScienceBay @(214,68)']
    p.save('sb_science','\n'.join(src)+'\n')

if __name__=='__main__':east()
