"""Build matched metal-fed green circuit blocks and an integrated FK load test."""
from pathlib import Path
import re
from spine_build import Parts,build,exports

def bank():
    p=Parts()
    # x10 iron crosses the two-way copper header; x11 returns boards south.
    p.col(11,0,0)
    p.put('splitter',11,1,'S')
    p.row(1,11,2,'W')
    p.row(12,21,2)
    p.under(10,0,4)
    p.put('splitter',10,5,'S')
    p.row(11,11,6)
    for x in (0,22):p.col(x,2,25)
    for x in (10,12):p.col(x,6,25)
    p.col(11,10,30)
    p.under(11,31,35)
    p.col(11,36,40)
    p.row(11,11,41)
    lines=['belts = Literal<file="sb_bank.ent"> @(0,0)',
           'port iron: in iron-plate @(10,0,n)','port copper: in copper-plate @(11,0,n)',
           'port boards: out electronic-circuit @(11,41,e)']
    cable=[]
    chips=[]
    for side,d in enumerate(('W','E')):
        def x(k):return 22-k if side else k
        for i in range(5):
            y=11+3*i
            a='coil'+str(side*5+i)
            b='pcb'+str(side*5+i)
            lines.extend([f'{a} = Assembler<entity=assembling-machine-2,recipe=copper-cable> @({x(3)},{y})',
                          f'{b} = Assembler<entity=assembling-machine-2,recipe=electronic-circuit> @({x(7)},{y})',
                          f'net direct{side*5+i}: {a}.take -> {b}.feed duty=0.6666667'])
            cable.append(a)
            chips.append(b)
            p.put('fast-inserter',x(1),y,d)
            for dy in (-1,0):p.put('fast-inserter',x(5),y+dy,d)
            p.put('fast-inserter',x(9),y,'W' if side else 'E')
            p.put('long-handed-inserter',x(9),y-1,d)
            for k in (1,5,9):p.pole(x(k),y+1)
    lines+=['net metal: copper -> '+', '.join(k+'.feed' for k in cable),
            'net sheet: iron -> '+', '.join(k+'.feed duty=0.6666667' for k in chips),
            'net finished: '+', '.join(k+'.take duty=0.6666667' for k in chips)+' -> boards']
    head='import Assembler from "machines.fk"\n'
    source=head+'module Bank box (0,0) (22,41) {\n  '+'\n  '.join(lines)+'\n}\n'
    p.save('sb_bank',source+'west = Bank @(143,13)\n')
    Path('sb_bank2.fk').write_text('import Bank from "sb_bank.fk"\neast = Bank @(178,13)\n')
    build('sb_bank2')
    Path('lab_sb_bank.fk').write_text(head+'\n'.join(lines)+'\n')
    p=Parts()
    p.row(191,219,54)
    for a,b,y in ((220,223,54),(234,237,52),(238,240,52),(249,251,52)):
        p.put('underground-belt',a,y,'E ug=in')
        p.put('underground-belt',b,y,'E ug=out')
    p.row(224,230,54)
    p.col(231,53,54,'N')
    p.row(231,233,52)
    p.row(241,248,52)
    p.row(252,263,52)
    p.save('sb_surplus')

def stress():
    # Test at the actual trunk, with the southern green assemblers disabled.
    rows=Path('lab_sb_upgrade.fk').read_text().splitlines()
    rows=[s for s in rows if not s.startswith('port greens:')]
    header=[s for s in Path('sb_green_return.ent').read_text().splitlines()
            if s.split()[1].endswith(',55')]
    Path('lab_sb_header.ent').write_text('\n'.join(header)+'\n')
    rows+=['header = Literal<file="lab_sb_header.ent"> @(-214,-68)',
           'extra = Literal<file="sb_surplus.ent"> @(-214,-68)',
           'port reserve: out electronic-circuit @(49,-16,e)']
    sources=[]
    for prefix,dx in [('west',-71),('eastbank',-36)]:
        for s in Path('lab_sb_bank.fk').read_text().splitlines()[1:]:
            if s.startswith('port boards:'):continue
            if s.startswith('net finished:'):
                sources.extend(f'{prefix}pcb{i}.take' for i in range(10))
                continue
            s=re.sub(r'@\((\d+),(\d+)',lambda m:f'@({int(m[1])+dx},{int(m[2])-55}',s)
            s=re.sub(r'\b(iron|copper|metal|sheet|direct\d+|coil\d+|pcb\d+)\b(?![-.a-z])',prefix+r'\1',s)
            if s.startswith('belts ='):s=prefix+s
            s=re.sub(r'\b(coil\d+|pcb\d+)\.',prefix+r'\1.',s)
            rows.append(s)
    i=next(i for i,s in enumerate(rows) if s.startswith('net chips:'))
    rows[i]=rows[i].replace('greens ->',', '.join(sources)+' ->')+', reserve'
    Path('lab_sb_stress.fk').write_text('\n'.join(rows)+'\n')

if __name__=='__main__':
    exports()
    bank()
    stress()
