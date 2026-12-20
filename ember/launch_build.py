"""Eastern extension. Compile in ember with PYTHONPATH=C:/fk."""
from pathlib import Path
from spine_build import Parts
import re

def module(name,kind,x,width,height,p,lines):
    body='\n'.join([f'runs = Literal<file="sb_{name}.ent"> @(0,0)',*lines])
    head='import Assembler, Chest from "machines.fk"\n'
    Path(f'lab_sb_{name}.fk').write_text(head+body+'\n')
    p.save('sb_'+name,head+f'module {kind} box (0,0) ({width},{height}) {{\n  '+
           body.replace('\n','\n  ')+f'\n}}\nrow = {kind} @({x},68)\n')

def structures():
    p=Parts()
    for x in (0,1,7):p.col(x,0,25)
    p.col(8,2,25,'N')
    p.put('inserter',8,1,'S')
    lines=['port resin: in plastic-bar @(0,0,n)','port copper: in copper-plate @(1,0,n)',
           'port steel: in steel-plate @(7,0,n)','bin = Chest<entity=storage-chest> @(8,0)']
    for i in range(8):
        y=3+i*3
        lines.append(f'press{i} = Assembler<entity=assembling-machine-2,recipe=low-density-structure> @(4,{y})')
        p.put('fast-inserter',2,y,'W')
        p.put('long-handed-inserter',2,y-1,'W')
        p.put('inserter',6,y,'E')
        p.put('long-handed-inserter',6,y+1,'W')
        p.pole(2,y+1)
        p.pole(6,y-1)
    def ends(name):return ', '.join(f'press{i}.{name}' for i in range(8))
    for item in ('copper','resin','steel'):lines.append(f'net use{item}: {item} -> '+ends('feed'))
    lines.append('net collect: '+ends('take')+' -> bin.fill')
    module('structures','Structures',235,8,25,p,lines)

def modules():
    p=Parts()
    for x in (0,1):p.col(x,0,7)
    lines=['port green: in electronic-circuit @(0,0,n)','port red: in advanced-circuit @(1,0,n)']
    for i,recipe in enumerate(('speed-module','productivity-module')):
        y=3+4*i
        lines.extend([f'm{i} = Assembler<entity=assembling-machine-2,recipe={recipe}> @(4,{y})',
                      f'b{i} = Chest<entity=storage-chest> @(7,{y})',
                      f'net collect{i}: m{i}.take -> b{i}.fill'])
        p.put('inserter',2,y,'W')
        p.put('long-handed-inserter',2,y-1,'W')
        p.put('inserter',6,y,'W')
        for x in (2,6):p.pole(x,y+1)
    for item in ('red','green'):lines.append(f'net use{item}: {item} -> m0.feed, m1.feed')
    module('modules','Modules',249,7,8,p,lines)

def trunk():
    p=Parts()
    # Two bulk inputs drop across the spine together. Leave unused through
    # rows clear under the drops for an eastbound underground pair.
    for x in (235,236):p.col(x,47,67)
    for y in (55,66):
        p.row(233,233,y)
        p.put('underground-belt',234,y,'E ug=in')
        p.put('underground-belt',237,y,'E ug=out')
    p.row(238,240,66)
    p.put('splitter',241,67,'E output_priority=right')
    p.col(242,67,67)
    p.row(242,247,66)
    p.row(238,247,55)
    p.put('splitter',248,56,'E')
    p.col(249,56,67)
    p.col(245,47,49)
    p.row(245,248,50)
    p.put('splitter',249,51,'E')
    p.col(250,51,67)
    p.row(250,263,50)
    for y,x in ((55,249),(66,248)):
        p.put('underground-belt',x,y,'E ug=in')
        p.put('underground-belt',251,y,'E ug=out')
        p.row(252,263,y)
    for x,y in [(232,71),(238,67),(244,67),(246,71),(247,76),(251,82),(251,86)]:p.pole(x,y)
    p.put('roboport',251,89)
    p.save('sb_launch')
    p=Parts()
    p.put('inserter',257,71,'''W connect_to_logistic_network=true logistic_condition='{"comparator":"<","constant":8,"first_signal":{"type":"item","name":"assembling-machine-3"}}' ''')
    p.put('assembling-machine-2',259,71,'recipe=assembling-machine-3')
    p.put('requester-chest',259,74)
    p.put('inserter',259,73,'S')
    p.put('inserter',261,71,'W')
    p.put('storage-chest',262,71)
    for x in (257,261):p.pole(x,73)
    p.save('sb_upgrade')

def fixture():
    # Combine both native fixtures at their production offsets.
    lines=['import Assembler, Chest from "machines.fk"',
           'trunk = Literal<file="sb_launch.ent"> @(-235,-68)']
    ports={'steel':'-2,-2,w','green':'-2,-13,w','red':'10,-21,n',
           'copper':'1,-21,n','resin':'0,-21,n'}
    for name,dx in [('structures',0),('modules',14)]:
        for line in Path(f'lab_sb_{name}.fk').read_text().splitlines()[1:]:
            if line.startswith('port '):
                line=line.split('@')[0]+'@('+ports[line.split()[1][:-1]]+')'
            elif dx:
                line=re.sub(r'@\((\d+),',lambda m:f'@({int(m[1])+dx},',line)
                line=line.replace('runs =','shop =')
            lines.append(line)
    Path('lab_sb_launch.fk').write_text('\n'.join(lines)+'\n')

if __name__=='__main__':
    structures()
    modules()
    trunk()
    fixture()
