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
    p.put('splitter',238,55,'E')
    p.row(239,247,55)
    p.put('splitter',248,56,'E')
    p.col(249,56,67)
    p.col(245,47,49)
    p.row(245,248,50)
    p.put('splitter',249,51,'E')
    p.col(250,51,67)
    p.row(250,252,50)
    p.put('underground-belt',253,50,'E ug=in')
    p.put('underground-belt',255,50,'E ug=out')
    p.row(256,259,50)
    p.put('splitter',260,50,'E')
    p.row(261,263,50)
    for y,x in ((55,249),(66,248)):
        p.put('underground-belt',x,y,'E ug=in')
        p.put('underground-belt',251,y,'E ug=out')
        tap=257 if y==55 else 253
        p.row(252,tap-1,y)
        p.put('splitter',tap,y,'E')
        if y==66:
            # Preserve the steel through lane and drop a branch for science.
            p.row(tap+1,261,y)
            p.put('splitter',262,67,'E')
            p.row(263,263,66)
            p.col(263,67,67)
        else:p.row(tap+1,263,y)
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

def redworks():
    # Northern rib. The through copper line supplies the cable machine.
    p=Parts()
    p.col(236,22,23)
    p.put('splitter',236,24,'S')
    p.col(236,25,46)
    p.row(237,240,25)
    p.col(241,25,25)
    p.put('fast-inserter',241,26,'N')
    p.put('fast-inserter',243,28,'W')
    p.col(244,28,41)
    p.put('underground-belt',234,45,'E ug=in')
    p.put('underground-belt',237,45,'E ug=out')
    p.col(238,32,45,'N')
    p.col(239,49,54,'N')
    p.row(238,239,48,'W')
    p.col(237,48,48,'N')
    p.put('underground-belt',237,47,'N ug=in')
    p.put('underground-belt',237,43,'N ug=out')
    p.col(237,31,42,'N')
    p.col(245,31,46)
    p.pole(239,26)
    p.pole(248,42)
    p.put('roboport',251,42)
    for y in (29,33,36,39,42):
        for x in (239,243):p.pole(x,y)
    for y in (47,53,59,65):p.pole(246,y)
    for y in (32,35,38,41):
        p.put('inserter',239,y,'W')
        p.put('long-handed-inserter',239,y-1,'W')
        p.put('fast-inserter',243,y,'E')
        p.put('long-handed-inserter',243,y-1,'W')
    machines=['spool = Assembler<entity=assembling-machine-2,recipe=copper-cable> @(241,28)']
    for i in range(4):
        machines.append(f'chip{i} = Assembler<entity=assembling-machine-2,recipe=advanced-circuit> @(241,{32+i*3})')
    p.save('sb_redworks','import Assembler from "machines.fk"\n'+'\n'.join(machines)+
           '\nfactory = Literal<file="sb_redworks.ent"> @(0,0)\n')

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

def shared():
    """Mount both production layouts on one set of input belts."""
    lines=Path('lab_sb_east.fk').read_text().splitlines()
    lines.append('extension = Literal<file="sb_resin.ent"> @(-214,-68)')
    for line in Path('lab_sb_launch.fk').read_text().splitlines()[1:]:
        if line.startswith(('port resin:', 'port green:')):continue
        line=re.sub(r'@\((-?\d+),',lambda m:f'@({int(m[1])+21},',line)
        line=re.sub(r'\b(runs|bin|copper)\b(?!-)',r'bulk\1',line)
        if line.startswith('port steel:'):line='port steel: in steel-plate @(-7,-2,w)'
        if line.startswith(('net useresin:', 'net usegreen:')):
            target='net bars:' if 'resin' in line else 'net chips:'
            i=next(i for i,s in enumerate(lines) if s.startswith(target))
            lines[i]+=', '+line.split(' -> ')[1]
        else:lines.append(line)
    feeds=', '.join(f'chip{i}.feed' for i in range(4))
    for line in Path('sb_redworks.fk').read_text().splitlines()[1:]:
        lines.append(re.sub(r'@\((\d+),(\d+)\)',lambda m:f'@({int(m[1])-214},{int(m[2])-68})',line))
    lines=[s for s in lines if not s.startswith('port red:')]
    for i,s in enumerate(lines):
        if s.startswith('port bulkcopper:'):lines[i]='port bulkcopper: in copper-plate @(22,-46,n)'
        if s.startswith('net usecopper:'):lines[i]+=', spool.feed'
        if s.startswith(('net chips:','net bars:')):lines[i]+=', '+feeds
        if s.startswith('net usered:'):lines[i]=s.replace('red ->',', '.join(f'chip{k}.take' for k in range(4))+' ->')
    lines.append('net strands: spool.take -> '+feeds)
    Path('lab_sb_shared.fk').write_text('\n'.join(lines)+'\n')

    lines[0]=lines[0].replace('Assembler, Chest','Assembler, Chest, ChemPlant')
    lines=[s.replace('net bars: resin ->','net bars: pa.take, pb.take, pc.take ->')
           for s in lines if not s.startswith('port resin:')]
    lines.extend(['poly = Literal<file="kw_poly.ent"> @(-118,26)',
                  'port coal: in coal @(-118,31,w)',
                  'port gas: in petroleum-gas @(-100,31,e)',
                  'pa = ChemPlant<recipe=plastic-bar> @(-116,28)',
                  'pb = ChemPlant<recipe=plastic-bar> @(-112,28)',
                  'pc = ChemPlant<recipe=plastic-bar> @(-108,28)',
                  'net raw: coal -> pa.feed, pb.feed, pc.feed',
                  'net petroleum: gas rate=45/s -> pa.in1, pb.in1, pc.in1'])
    Path('lab_sb_factory.fk').write_text('\n'.join(lines)+'\n')

    arms=[s for s in Path('sb_upgrade.ent').read_text().splitlines()
          if 'inserter ' in s or 'pole ' in s]
    Path('lab_sb_upgrade.ent').write_text('\n'.join(arms)+'\n')
    lines.extend(['arms = Literal<file="lab_sb_upgrade.ent"> @(-214,-68)',
                  'base = Chest<entity=requester-chest> @(45,6)',
                  'top = Assembler<entity=assembling-machine-2,recipe=assembling-machine-3> @(45,3)',
                  'finished = Chest<entity=storage-chest> @(48,3)',
                  'net upgradeparts: base.take -> top.feed',
                  'net speedparts: b0.take -> top.feed',
                  'net topmachines: top.take -> finished.fill'])
    Path('lab_sb_upgrade.fk').write_text('\n'.join(lines)+'\n')

if __name__=='__main__':
    structures()
    modules()
    trunk()
    redworks()
    fixture()
    shared()
