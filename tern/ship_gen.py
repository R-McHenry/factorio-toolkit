"""the ship: everything stands round the hub (cells -4..3 both ways) and is handed in and out of it; two belts
carry its rounds up the wings to the guns; the engines hang south, their fuel made of what it catches"""
import json
from tern import *
force(research="none")
L=[]; W=[]
def cc(item,op,n): return f"""circuit_enabled=true circuit_condition='{{"first_signal":{{"type":"item","name":"{item}"}},"comparator":"{op}","constant":{n}}}'"""
def filt(*items): return "use_filters=true filters='"+json.dumps([{"index":i+1,"name":n,"quality":"normal","comparator":"="} for i,n in enumerate(items)],separators=(',',':'))+"'"
def hand(x,y,d,extra='',kind='inserter'):
    L.append(f'{kind} {x},{y} {d} {extra}'.rstrip())
    if 'circuit' in extra: W.append((x,y,kind))
def P(*c):
    for x,y in c: L.append(f'pipe {x},{y}')
AMMO='firearm-magazine'
# two collectors on the bow, open space ahead of each, three hands each
for cx in (-3,2):
    L.append(f'asteroid-collector {cx},-7 N')
    for i,k in enumerate(('metallic','carbonic','oxide')): hand(cx-1+i,-5,'N',cc(f'{k}-asteroid-chunk','<',8)+' '+filt(f'{k}-asteroid-chunk'))
# three crushers under the stern face, in and out by hand
for x,kind,prod,n in ((-4,'metallic','iron-ore',200),(-1,'carbonic','carbon',200),(2,'oxide','ice',200)):
    L.append(f'crusher {x},6 E recipe={kind}-asteroid-crushing')
    hand(x,4,'N',cc(prod,'<',n)+' '+filt(f'{kind}-asteroid-chunk')); hand(x+1,4,'S')
# the flanks: an ice melter over the fuel plant to port, over the oxidizer plant to starboard
# (starboard a cell further out, on long hands: the first pipe mouth is the western one on both sides)
for s,cx,hx,what,item in ((-1,-7,-5,'thruster-fuel','carbon'),(1,7,4,'thruster-oxidizer','iron-ore')):
    L.append(f'chemical-plant {cx},-3 N recipe=ice-melting'); L.append(f'chemical-plant {cx},2 N recipe={what}')
    d='E' if s<0 else 'W'
    kd='inserter' if s<0 else 'long-handed-inserter'
    hand(hx,-3,d,filt('ice'),kd); hand(hx,2,d,filt(item),kd)
    P((cx-1,-1),(cx-1,0))
# fuel down the port side to the first engine's upper port corner; oxidizer down the other to both
P(*[(-8,y) for y in range(4,9)],(-7,8),(-6,8),(-5,8))
P(*[(6,y) for y in range(4,9)],(5,8),(4,8),(3,8),(2,8),(1,8),(0,8),(4,9),(4,10))
L.append('thruster -2,10 N'); L.append('thruster 2,12 N')
# rounds: out of the hub under the pipes, up a belt on each wing, guns either side of it
for s,hx,ux,vx,bx in ((-1,-5,-6,-11,0),(1,4,5,10,0)):
    d='E' if s<0 else 'W'; o='W' if s<0 else 'E'
    hand(hx,0,d,filt(AMMO)); L.append(f'underground-belt {ux},0 {o} ug=in'); L.append(f'underground-belt {vx},0 {o} ug=out')
    bx=vx+s if s<0 else vx+2
    if s>0: L.append('transport-belt 11,0 E')
    L+= [f'transport-belt {bx},{y} N' for y in range(0,-13,-1)]
    for y in (-3,-7,-11):
        # a gun on each side of the belt
        for side in (-1,1):
            hand(bx+side,y,'W' if side>0 else 'E'); gx=bx+side*2+(1 if side>0 else 0)
            L.append(f'gun-turret {gx},{y}')
for x,y in ((-7,-6),(6,-6)): pass
for x,y in ((-5,-5),(4,-5),(-5,4),(4,4),(-10,-5),(10,-5),(-10,-9),(10,-9),(-10,-1),(10,-1),(-5,-1),(4,-1),(-9,5),(8,4)): L.append(f'medium-electric-pole {x},{y}')
for x,y in ((-14,4),(-11,4),(10,4),(13,4),(-14,7),(-11,7),(10,7),(13,7),(-11,10),(10,10)): L.append(f'solar-panel {x},{y}')
def holes(lines):
    """cells that the ship's own ground would close in: a platform may not enclose space, so they get ground too,
    each under a belt that carries nothing"""
    open('ents/ship.ent','w').write('\n'.join(lines)+'\n'); open('b_ship.fk','w').write('l = Literal<file="ents/ship.ent"> @(0, 0)\n')
    G=set(cells(standing_layout(elaborate('b_ship.fk'))))|{(x,y) for x in range(-5,5) for y in range(-5,5)}
    # a collector's own front row is open space
    for cx in (-3,2): G-={(cx+i,-8) for i in (-1,0,1)}
    X=range(min(x for x,_ in G)-2,max(x for x,_ in G)+3); Y=range(min(y for _,y in G)-2,max(y for _,y in G)+3)
    out={(X[0],Y[0])}; todo=[(X[0],Y[0])]
    while todo:
        x,y=todo.pop()
        for q in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if q[0] in X and q[1] in Y and q not in G and q not in out: out.add(q); todo.append(q)
    return sorted((x,y) for x in X for y in Y if (x,y) not in G and (x,y) not in out)
# (an underground belt joins only over ground)
P_=[f'transport-belt {x},0 N' for x in (-10,-9,9)]; L+=P_
H=holes(L); print('filled',len(H)); L+=[f'transport-belt {x},{y} N' for x,y in H]
open('ents/ship.ent','w').write('\n'.join(L)+'\n')
open('b_ship.fk','w').write('# the ship (ship_gen.py): round the hub at the origin\nl = Literal<file="ents/ship.ent"> @(0, 0)\n')
if __name__=='__main__':
    d=elaborate('b_ship.fk'); print([(f.code,f.msg[:160]) for f in d.findings if not f.warning][:12])
    l=standing_layout(d); write_layout(l,'out/b_ship.fkp'); print(bill(l))
    open('ship_wires.txt','w').write('\n'.join(f'  wire @0,0 space-platform-hub @{x},{y} {k} red on SHIP' for x,y,k in W)+'\n')
