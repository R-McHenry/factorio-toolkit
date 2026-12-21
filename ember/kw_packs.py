"""Relative FK science modules. The three science rows use the same four belt positions."""
from pathlib import Path
from collections import Counter
import sys
from fk.api import Oracle,asks,elaborate,standing_layout,read_layout,force
from spine_build import Parts
from make_kilnway import build
force(research='none')

def pack(color,origin):
    purple=color=='purple'
    orbit=color=='orbit'
    p=Parts()
    lines=['line = Literal<file="kw_'+color+'.ent"> @(0,0)']
    feeds={}
    types=[]
    def machine(name,recipe,x,y):
        lines.append(f'{name} = Assembler<entity=assembling-machine-2,recipe={recipe}> @({x},{y})')
    def source(name,item,x,y,targets):
        if orbit:
            lines.append(f'port {name}: in {item} @({x},{y},n)')
            src=name
        else:
            types.append(f'module Bin{name} box (0,0) (0,0) {{\n  b = Literal<file="kw_packbin.ent"> @(0,0)\n  port take: out {item} @cells (0,0)\n}}\n')
            lines.append(f'{name} = Bin{name} @({x},{y-2})')
            p.put('fast-inserter',x,y-1,'N')
            src=name+'.take'
        feeds[src]=item
        lines.append(f'net use{name}: {src} -> '+', '.join(a+'.feed' for a in targets))
    start=13 if purple else 0
    count=4 if orbit else 3
    last=start+4*count-1
    users=[f'bench{i}' for i in range(count)]
    if purple:
        # Two rail machines share a local stick press. Rails remain on the right belt.
        for x in (0,1):p.col(x,0,8)
        p.col(8,2,8)
        for i,y in enumerate((3,7)):
            machine(f'rail{i}','rail',4,y)
            p.put('long-handed-inserter',2,y-1,'W')
            p.put('fast-inserter',2,y,'W')
            p.put('long-handed-inserter',6,y-1,'E')
            p.put('fast-inserter',6,y,'W')
            for a in (2,6):p.pole(a,y+1)
        source('rock','stone',0,0,['rail0','rail1'])
        source('steel','steel-plate',1,0,['rail0','rail1'])
        machine('rods','iron-stick',11,2)
        lines.append('plate = Chest<entity=steel-chest> @(14,2)')
        feeds['plate.take']='iron-plate'
        lines+=['net raw: plate.take -> rods.feed','net useRod: rods.take -> rail0.feed, rail1.feed']
        p.put('fast-inserter',13,2,'E')
        p.put('fast-inserter',9,2,'E')
        p.pole(13,3)
        p.pole(9,3)
        lines.append('net track: rail0.take, rail1.take -> '+', '.join(a+'.feed' for a in users))
        source('moduleIn','productivity-module',0,start,users)
        source('kiln','electric-furnace',1,start,users)
        for x in (2,6):p.pole(x,11)
    else:
        for x,name,item in zip((0,1,8),('first','second','third'),
                ('ice','iron-plate','carbon') if orbit else ('flying-robot-frame','low-density-structure','processing-unit')):
            source(name,item,x,0,users)
    for x in (0,1):p.col(x,start,last)
    p.col(7,3 if purple else 0,last)
    p.col(8,start if purple else 0,last)
    for i,name in enumerate(users):
        y=start+3+4*i
        machine(name,{'purple':'production','yellow':'utility','orbit':'space'}[color]+'-science-pack',4,y)
        p.put('long-handed-inserter',2,y-1,'W')
        p.put('inserter',2,y,'W')
        if purple:
            p.put('fast-inserter',6,y,'E')
            p.put('long-handed-inserter',6,y-1,'W')
        else:
            p.put('long-handed-inserter',6,y-1,'E')
            p.put('inserter',6,y,'W')
        if not orbit:
            for x in (2,6):p.pole(x,y+1)
    if not orbit:
        for x in (2,6):p.pole(x,0)
    dest=8 if purple else 7
    if orbit:
        lines.append(f'port white: out space-science-pack @(7,{last},s)')
        out='white'
    else:
        p.put('fast-inserter',dest,last+1,'N')
        lines.append(f'finished = Chest<entity=storage-chest> @({dest},{last+2})')
        out='finished.fill'
    lines.append('net science: '+', '.join(a+'.take' for a in users)+' -> '+out)
    stem='kw_'+color
    header='import Assembler, Chest from "machines.fk"\n'
    if purple:
        # Each pair of rail machines serves one 18/min science row.
        import re
        lines=[re.sub(r'((?:rail[01]|rods)\.(?:take|feed))',r'\1 duty=0.525',l) if l.startswith('net ') else l for l in lines]
    header+=''.join(types)
    Path(stem+'.ent').write_text('\n'.join(p.lines)+'\n')
    Path('lab_'+stem+'.fk').write_text(header+'\n'.join(lines)+'\n')
    Path(stem+'.fk').write_text(header+f'module Pack box (0,-2) ({14 if purple else 8},{last+2}) {{\n  '+'\n  '.join(lines)+f'\n}}\nrow = Pack @({origin[0]},{origin[1]})\n')
    build(stem)
    return feeds,out

def test(color,at):
    feeds,out=pack(color,at)
    d=elaborate('lab_kw_'+color+'.fk')
    t=asks(d)
    l=standing_layout(d)
    def signature(a,dx,dy):
        for e in a.entities.values():
            x,y=e.piece.xy(a.node)
            yield e.name,x-dx,y-dy,e.piece.dir(a.node) or 0,tuple(sorted(e.attrs))
    assert Counter(signature(l,0,0))==Counter(signature(read_layout('kw_'+color+'.fkp'),*at))
    if '--check' in sys.argv:return
    with Oracle(research='none') as o:
        if color=='orbit':
            # Only the disposable Oracle surface has orbital conditions. Keep the real recipes.
            o._send("local s=game.get_surface('oracle');s.set_property('gravity',0);s.set_property('pressure',0)")
        paste=o.paste(l,design=d,table=t)
        for k,v in feeds.items():
            o.supply(d,t,('.' if color=='orbit' else '')+k,item=v,rate=5,paste=paste)
        port='.white' if color=='orbit' else out
        o.sink(d,t,port,rate=15,intermittent=False,paste=paste)
        o.advance(3600*2)
        o.measured(d,t,paste=paste)
        o.advance(3600*4)
        result=o.measured(d,t,paste=paste)
        rate=next(r.got*60 for r in result.rows if r.port==port)
        print(color,rate,'packs/min',flush=True)
        if rate<17:print([(e.piece.xy(a.layout.node),a.seen[k].doing,a.seen[k].holds) for a in [o.reading(None)] for k,e in a.layout.entities.items() if 'assembling' in e.name])

if __name__=='__main__':
    for color,at in [('purple',(120,116)),('yellow',(140,116)),('orbit',(0,0))]:
        if len(sys.argv)==1 or '--check' in sys.argv or color in sys.argv:test(color,at)
