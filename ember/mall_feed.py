"""Turn the two plate tails into six inputs at the south edge of the hall."""
from pathlib import Path
from spine_build import Parts

def compile_feed():
    p=Parts()
    p.row(233,233,60)
    p.col(234,60,61)
    p.under(234,62,67)
    p.col(234,68,189)
    p.col(233,63,63)
    p.under(233,64,67)
    p.col(233,68,197)
    for x,y,split,end in [(234,190,280,298),(233,198,288,292)]:
        p.row(x,split-1,y)
        p.put('splitter',split,y,'E')
        p.row(split+1,end,y)
    p.col(281,184,189,'N')
    for x,tail in [(289,197),(291,192)]:
        p.col(x,192,tail,'N')
        p.put('underground-belt',x,191,'N ug=in')
        p.put('underground-belt',x,188,'N ug=out')
        p.col(x,184,187,'N')
    for x in (283,293,295):p.col(x,184,184,'N')
    p.row(296,296,184,'W')
    p.row(284,286,184,'W')
    # Bring both mineral inputs past the stick press for later east-side delivery.
    p.col(297,184,184,'N')
    p.row(298,303,184,'W')
    p.row(300,303,183,'W')
    machines=[('feedB1','iron-gear-wheel',284,187),('feedD1','copper-cable',292,195),
              ('feedE0','pipe',294,187),('feedE1','iron-stick',297,187)]
    for tag,item,x,y in machines:
        p.put('assembling-machine-2',x,y,'recipe='+item)
        p.put('fast-inserter',x,y+2,'S')
        p.put('fast-inserter',x-1,y-2,'S')
    # The second gear machine shares the same outlet. Give both a second pickup.
    p.put('assembling-machine-2',287,187,'recipe=iron-gear-wheel')
    for x in (285,287,288):p.put('fast-inserter',x,189,'S')
    p.put('fast-inserter',286,185,'S')
    p.pole(286,189)
    p.pole(255,136)
    p.put('roboport',253,136)
    p.put('roboport',276,179)
    for y in (165,171,177,182):p.pole(273,y)
    for x,y in [(279,185),(282,187),(287,185),(292,185),(295,185),(296,189),(298,185),(295,191),(290,195)]:p.pole(x,y)
    p.save('sb_finish')

    # Keep the original six-input test as an independent control.
    arms=Path('lab_sb_mid.ent').read_text().splitlines()
    arms.extend(s for s in p.lines if not s.startswith('assembling-machine-2 ') or s.startswith('assembling-machine-2 287,187 '))
    Path('lab_kw_finish.ent').write_text('\n'.join(arms)+'\n')
    lab=Path('lab_sb_mid.fk').read_text().replace('lab_sb_mid.ent','lab_kw_finish.ent')
    lab=lab.replace('@(-19,183,s)','@(-67,60,w)').replace('@(-11,183,s)','@(-67,63,w)')
    lab=lab.replace('@(-3,183,s)','@(3,184,e)').replace('@(-1,183,s)','@(3,183,e)')
    for tag,item,x,y in machines:
        lab=lab.replace(tag+' ->',tag+'.take ->')
        old=next(line for line in lab.splitlines() if line.startswith('port '+tag+':'))
        lab=lab.replace(old,f'{tag} = Assembler<entity=assembling-machine-2,recipe={item}> @({x-300},{y})')
    lab=lab.replace('feedB0 -> ','feedB0 -> feedB1.feed, feedE0.feed, feedE1.feed, ')
    lab=lab.replace('feedD0 -> ','feedD0 -> feedD1.feed, ')
    Path('lab_kw_finish.fk').write_text(lab)
if __name__=='__main__':compile_feed()
