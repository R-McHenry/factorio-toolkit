"""sites the spider builds out of its trunk alone, piece by piece as `pieces.py` cut them: the northern copper,
the eastern iron, and beyond them iron and copper (ew), steam (pw), the second science district (d2)"""
import json
from fk.api import *
from scripts.bill import bill_of
def bill(name):
    l=read_layout(f'out/{name}.fkp'); l=l._replace(entities={k:e for k,e in l.entities.items() if not k.startswith('+stands')},wires=())
    return {x.item:x.count for x in bill_of(l).lines}
def group(d,n=6):
    k=list(d.items()); return [k[i:i+n] for i in range(0,len(k),n)]
def total(names):
    o={}
    for n in names:
        for k,v in bill(n).items(): o[k]=o.get(k,0)+v
    return o
CLOCKS=[]
def site(tag,name=None,robots=20,load=None,ready=0.97,spare=1.05,wait=None,unless=None,parts=None,part_or=None,first=False,slack=.7,dock=(27,45),extra={},after={},sure=False,rockets=True,aboard=(),more={},via=(),base=40,sweep=(),start=''):
    """loads the whole bill at the mall once the stores hold it (or `unless` has come), walks the pieces in
    order, pastes each from where it is built (ground nobody has seen refuses a paste) and leaves when it
    stands. `extra`: more to carry than the bill; `after`: lines after a piece stands. `first`: asks before the stores hold it. `parts` takes a slice of the pieces; `part_or` is what else lets it walk on from a piece.
    `aboard`: what an earlier site's words already had brought; `rockets`: tubes filled as well, a hundred tiles from the mall"""
    Q=json.load(open(f'out/{tag}.pieces.json')); P=list(enumerate(Q,1))
    if parts: P=P[parts[0]:parts[1]]
    b=total([q[2] for _,q in P]); b.update(extra); n=sum(b.values())
    for k,v in more.items(): b[k]=b.get(k,0)+v
    load=load or int(25+n/12)
    o=[]; A=o.append; CL=[]; i0=P[0][0]
    A(f'  game --file spider.lua go {dock[0]},{dock[1]}')
    need=' and '.join(f'have {k} >= {int(v*ready)}' for k,v in b.items() if v>=8 and k not in ('firearm-magazine','gun-turret')+tuple(aboard))
    if wait: need+=f' and {wait}'
    if not first: A(f'  when arrived kit-spider') if not need else A(f'  when arrived kit-spider and {need}'+(f' or arrived kit-spider and {unless}' if unless else ''))
    # the few first and the belts last: the robots fill what was asked first, and at 54m the spider left with every belt and
    # none of its fifty furnaces; the sites stood with holes until their clocks ran out
    b=dict(sorted(b.items(),key=lambda q:q[1]))
    G=group({k:int(v*spare)+1 for k,v in b.items()})
    A(f"  game --file spider.lua requests clear trash=no construction-robot={robots} "+' '.join(f'{k}={v}' for k,v in G[0]))
    if rockets: G[-1:]=[G[-1]+[('rocket',200)]]        # (its launchers full wherever it goes: what is left of a raid's rockets, and more as they are made)
    for g in G[1:]: A('  game --file spider.lua requests '+' '.join(f'{k}={v}' for k,v in g))
    # (what its robots took up near the mall lies in its trunk for good: the tenth asking chest was there from 42m on, and the silo's
    # maker waited for it till the end; thirteen steel poles too)
    A('  game --file spider.lua trash '+' '.join(k for k in ('requester-chest','passive-provider-chest','medium-electric-pole') if k not in b))
    if first:
        # asked for at once, and taken as it is made: stores that grow again say that the trunk is full
        A('  at +60s')
        need=' and '.join(f'have {k} >= {n}' for k,n in (('transport-belt',40),('inserter',12),('electric-mining-drill',2),('stone-furnace',10),('small-electric-pole',10),('underground-belt',1),('splitter',1)) if k in b)
        A(f'  when arrived kit-spider and {need}'+(f' or arrived kit-spider and {unless}' if unless else ''))
    else:
        # it left with four hundred belts of six hundred, no undergrounds and no furnaces, by a clock that took the robots for
        # idle: now it goes when they are (its asks are filled then), or by a slower clock
        A(f'  {tag}ask{i0}: paste out/nil.fkp @0,0 ghosts\n  at +{int(load*.6)}s\n  when robots logistic idle >= 15 or built {tag}askt{i0}')
        # (idle for a moment is not done: it left for the steel with thirty-eight furnaces of ninety-eight, and stood six minutes over their ghosts)
        if sure: A(f'  at +12s\n  when robots logistic idle >= 34 or built {tag}askt{i0}')
        CL.append(f'[ when built {tag}ask{i0}\n  at +{int(load*3.2)}s\n  {tag}askt{i0}: paste out/nil.fkp @0,0 ghosts\n]')
    # each piece has a clock beside it: a paste of nothing (`out/nil.fkp`, built at once) when its time is up, so that
    # one missing splitter costs a minute and not the site. What it leaves stays ordered for whoever comes by
    A(f'  {tag}go{P[0][0]}: paste out/nil.fkp @0,0 ghosts')
    # `via`: stops on the way out, where an earlier trip ran out of belts: the ghosts lie there still. `more`: what those take, on top of the bill
    for x,y,t in via: A(f'  game --file spider.lua go {x},{y}\n  when arrived kit-spider\n  at +{t}s')
    prev=f'built {tag}go{P[0][0]}'; px,py=dock
    # `start`: a raid before the first piece, with a mark of its own for the clocks
    if start: A(start); A(f'  {tag}st{i0}: paste out/nil.fkp @0,0 ghosts'); prev=f'built {tag}st{i0}'
    for i,(x,y,f,c) in P:
        A(f'  game --file spider.lua go {x},{y}')
        A('  when arrived kit-spider')
        A(f'  {tag}{i}: paste out/{f}.fkp @0,0 ghosts')
        A(f'  game --file clear_g.lua {x-22},{y-22},{x+22},{y+22}')
        done=f'built {tag}{i} or built {tag}{i}t'+(f' or {part_or}' if part_or else '')
        A(f'  when {done}')
        walk=((x-px)**2+(y-py)**2)**.5/6; px,py=x,y
        CL.append(f'[ when {prev}\n  at +{int(base+walk+c*slack)}s\n  {tag}{i}t: paste out/nil.fkp @0,0 ghosts\n]'); prev=done
        # (what comes between has a clock of its own: the guns and the raid ate the next piece's, and the spider walked on from thirty-six ghosts
        # with a hundred and forty belts aboard. The copper came fifteen minutes later for it)
        if after.get(i): A(after[i]); A(f'  {tag}on{i}: paste out/nil.fkp @0,0 ghosts'); prev=f'built {tag}on{i}'
    # (the robots come aboard before it walks on. It outran them on every long walk, with their charge gone they fly at a fifth of their
    # speed: the western guns and seven pieces of the eastern iron's road were never set down at all)
    # `sweep`: stops on the way home along the road, a few seconds over each stretch: a belt with one hole carries nothing
    for x,y,t in sweep: A(f'  game --file spider.lua go {x},{y}\n  when arrived kit-spider\n  at +{t}s')
    A('  at +14s')
    CLOCKS.extend(CL)
    return '\n'.join(o)
