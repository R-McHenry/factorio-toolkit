"""Relative FK science modules. The purple rail and pack machines share a column."""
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
    def machine(name,recipe,x,y):
        lines.append(f'{name} = Assembler<entity=assembling-machine-2,recipe={recipe}> @({x},{y})')
    def source(name,item,x,y,targets,side='n'):
        lines.append(f'port {name}: in {item} @({x},{y},{side})')
        src=name
        feeds[src]=item
        lines.append(f'net use{name}: {src} -> '+', '.join(a+'.feed' for a in targets))
    users=[f'bench{i}' for i in range(4 if orbit else 3)]
    if purple:
        # Relative to (248,105). All seven machines are on the module shop axis.
        mid,first,last,dest=5,19,27,1
        machine('kiln','electric-furnace',mid,5)
        machine('rods','iron-stick',mid,8)
        # Sideload modules on the west lane, then add furnaces to the east.
        p.row(8,8,0,'W')
        p.col(7,0,2)
        p.row(7,7,3)
        p.col(8,2,last)
        p.col(9,0,15)
        p.col(1,2,4)
        p.col(2,0,5)
        p.put('long-handed-inserter',3,4,'W')
        p.put('fast-inserter',3,5,'W')
        p.put('long-handed-inserter',7,5,'E')
        p.put('inserter',7,6,'W')
        source('brick','stone-brick',1,2,['kiln'],'w')
        source('red','advanced-circuit',2,0,['kiln'])
        source('steel','steel-plate',9,0,['kiln','rail0','rail1'])
        source('moduleIn','productivity-module',8,0,users)
        lines.append('net furnaces: kiln.take -> '+', '.join(a+'.feed' for a in users))
        # The two side loads at (1,9) keep sticks and stone on opposite lanes.
        p.row(0,2,7)
        p.put('fast-inserter',3,7,'W')
        p.put('fast-inserter',3,8,'E')
        p.col(2,8,8)
        p.row(2,2,9,'W')
        p.row(0,0,9)
        p.col(1,9,16)
        p.col(2,11,last)
        for i,y in enumerate((11,15)):
            machine(f'rail{i}','rail',mid,y)
            for r in (y-1,y+1):p.put('long-handed-inserter',3,r,'W')
            p.put('fast-inserter',3,y,'E')
            p.put('long-handed-inserter',7,y,'E')
        source('rock','stone',0,9,['rail0','rail1'],'w')
        source('plate','iron-plate',0,7,['rods'],'w')
        lines.append('net useRod: rods.take -> rail0.feed, rail1.feed')
        lines.append('net track: rail0.take, rail1.take -> '+', '.join(a+'.feed' for a in users))
        p.col(1,18,last)
        for y in (3,6,9,13,17,21,25,28):p.pole(3,y)
        # The hall already owns the intervening poles on the right.
        for y in (8,13,20,26):p.pole(7,y)
    elif color=='yellow':
        mid,first,last,dest=3,2,10,6
        # The west and north feeds join on opposite sides of a single belt.
        p.col(0,1,last)
        p.col(6,2,last)
        p.col(7,0,last)
        lines.append('port frames, structures: in flying-robot-frame | low-density-structure @(0,1,n)')
        for name,item in [('frames','flying-robot-frame'),('structures','low-density-structure')]:
            feeds[name]=item
            lines.append(f'net use{name}: {name} -> '+', '.join(a+'.feed' for a in users))
        source('chips','processing-unit',7,0,users)
        p.pole(1,1)
    else:
        mid,first,last,dest=4,3,15,7
        for x,name,item in zip((0,1,8),('first','second','third'),('ice','iron-plate','carbon')):
            source(name,item,x,0,users)
        for x in (0,1,7,8):p.col(x,0,last)
    for i,name in enumerate(users):
        y=first+4*i
        machine(name,{'purple':'production','yellow':'utility','orbit':'space'}[color]+'-science-pack',mid,y)
        if purple:
            p.put('long-handed-inserter',mid-2,y-1,'E')
            p.put('fast-inserter',mid-2,y,'W')
            p.put('fast-inserter',mid+2,y,'E')
        elif color=='yellow':
            p.put('fast-inserter',mid-2,y,'W')
            p.put('long-handed-inserter',mid+2,y-1,'E')
            p.put('inserter',mid+2,y,'W')
            for x in (1,5):p.pole(x,y+1)
        else:
            p.put('long-handed-inserter',2,y-1,'W')
            p.put('inserter',2,y,'W')
            p.put('long-handed-inserter',6,y-1,'E')
            p.put('inserter',6,y,'W')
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
    Path(stem+'.ent').write_text('\n'.join(p.lines)+'\n')
    Path('lab_'+stem+'.fk').write_text(header+'\n'.join(lines)+'\n')
    Path(stem+'.fk').write_text(header+f'module Pack box (0,{-2 if orbit else 0}) ({9 if purple else 8 if orbit else 7},{last+2}) {{\n  '+'\n  '.join(lines)+f'\n}}\nrow = Pack @({origin[0]},{origin[1]})\n')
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
            o.supply(d,t,'.'+k,item=v,rate=5,paste=paste)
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
    for color,at in [('purple',(248,105)),('yellow',(236,122)),('orbit',(0,0))]:
        if len(sys.argv)==1 or '--check' in sys.argv or color in sys.argv:test(color,at)
