"""Compile the seven belted midgame departments and a production-matched lab."""
from collections import defaultdict
from pathlib import Path
import json
from fk.api import Catalog
from spine_build import Parts

# Each tuple names the north and south belt pairs from outside to inside.
# Product, network stock target, optional direct input from the previous bin.
ROWS=[
 ('Power',30,'DACE',[
 ('medium-electric-pole',80),('big-electric-pole',32),('substation',16),
 ('solar-panel',64),('heat-pipe',60),('heat-exchanger',12),('beacon',12),
 ('space-platform-foundation',180),('space-platform-foundation',180),('pump',16)]),
 ('Production',20,'BCAF',[
 ('steel-furnace',96),('electric-furnace',48),('roboport',12),('repair-pack',100),
 ('radar',6),('centrifuge',8)]),
 ('Logistics',6,'BACI',[
 ('steel-chest',40),('storage-chest',64),('passive-provider-chest',32),
 ('requester-chest',32),('active-provider-chest',8),('buffer-chest',12),
 ('construction-robot',80),('logistic-robot',50),('accumulator',40)]),
 ('Machines',-4,'BCAJ',[
 ('assembling-machine-2',48),('long-handed-inserter',60),('fast-inserter',120),
 ('bulk-inserter',24,'fast-inserter')]),
 ('Steam',-14,'EBDC',[
 ('offshore-pump',12),('steam-engine',24),('steam-turbine',24),
 ('gun-turret',24),('small-lamp',40),('firearm-magazine',200),('boiler',8)]),
 ('Transport',-28,'ECBK',[
 ('underground-belt',100),('fast-underground-belt',40,'underground-belt'),
 ('splitter',48),('fast-splitter',20,'splitter'),('fast-transport-belt',300)]),
 ('Space',-38,'GSFH',[
 ('space-platform-foundation',180),('space-platform-starter-pack',1,'space-platform-foundation'),
 ('cargo-landing-pad',1),('cargo-bay',4),('asteroid-collector',6),('crusher',6),
 ('thruster',2),('rocket-silo',2)])]
PAIRS=dict(A=('steel-plate','advanced-circuit'),B=('iron-plate','iron-gear-wheel'),
 C=('electronic-circuit',),D=('copper-plate','copper-cable'),
 E=('pipe','iron-stick'),F=('stone-brick','concrete'),
 I=('flying-robot-frame','battery'),J=('assembling-machine-1','inserter'),
 K=('transport-belt',),G=('processing-unit','electric-engine-unit'),
 S=('steel-plate',),H=('low-density-structure','copper-cable'))
TECH={'steel-chest':'steel-processing','storage-chest':'construction-robotics',
 'passive-provider-chest':'construction-robotics','construction-robot':'construction-robotics',
 'steam-turbine':'nuclear-power','heat-pipe':'nuclear-power','heat-exchanger':'nuclear-power',
 'iron-stick':'electric-energy-distribution-1'}
SOUTH=146
X={k:278+4*i for i,k in enumerate('ABCDEF')}
OFF=(-4,-3,3,4)
def cap(item,n):
    cond=dict(comparator='<',constant=n,first_signal=dict(name=item,type='item'))
    return " connect_to_logistic_network=true logistic_condition='"+json.dumps(cond,separators=(',',':'))+"'"

def build():
    cat=Catalog.load()
    tech=json.load(open('../fk/facts/data/research.json'))['technologies']
    unlock={r:k for k,t in tech.items() for r in t.get('unlocks',[])}
    unlock.update(TECH)
    class Hall(Parts):
        def put(self,name,x,y,d=''):
            super().put(name,x,y+SOUTH,d)
    p=Hall()
    branches=defaultdict(list)
    machines=defaultdict(Hall)
    source={}
    dest=defaultdict(list)
    lab=['import Assembler, Chest from "machines.fk"']
    def inlet(tag,item,x,y,d):
        lab.append(f'port {tag}: in {item} @({x-300},{y if x==252 else y+SOUTH},{d})')
        return tag
    for k,x in X.items():
        # Two side feeds place materials on independent lanes.
        pair=PAIRS[k]
        if k=='A':
            p.col(x,36,37,'N')
            source[k,pair[0]]=inlet('millsteel',pair[0],252,66,'w')
            source[k,pair[1]]=inlet('millred',pair[1],252,50,'w')
        elif k=='C':
            p.col(x,36,36,'N')
            source[k,pair[0]]=inlet('millgreen',pair[0],252,55,'w')
        else:
            for i,item in enumerate(pair):
                dx=2*i-1
                p.col(x+dx,37,37,'N')
                p.row(x+dx,x+dx,36,'W' if i else 'E')
                source[k,item]=inlet(f'feed{k}{i}',item,x+dx,37,'s')
            p.col(x,36,36,'N')
    for title,y,keys,items in ROWS:
        end=304+6*(len(items)-1)+6*(title in ('Space','Power','Steam'))
        for off,k in zip(OFF,keys):
            z=y+off
            if k=='S':
                p.row(298,end+1,z)
                source[k,'steel-plate']=inlet('launchsteel','steel-plate',298,z,'w')
                continue
            if k in X:
                x=X[k]
                branches[k].append(z)
                # Each eastbound branch dives under both tiles of every crossing.
                cur=x+1
                for cross in sorted(t for t in X.values() if t>x):
                    p.row(cur,cross-2,z)
                    p.put('underground-belt',cross-1,z,'E ug=in')
                    p.put('underground-belt',cross+2,z,'E ug=out')
                    cur=cross+3
                p.row(cur,end+1,z)
                continue
            # Local east-side pair enters the outer belt of this department.
            assert abs(off)==4
            p.row(303,end+4,z,'W')
            if k=='K':
                source[k,PAIRS[k][0]]=inlet('feedK',PAIRS[k][0],end+4,z,'e')
                continue
            for i,item in enumerate(PAIRS[k]):
                dx=2*i-1
                p.row(end+5,end+5,z+dx,'W')
                p.col(end+4,z+dx,z+dx,'N' if i else 'S')
                source[k,item]=inlet(f'feed{k}{i}',item,end+5,z+dx,'e')
        for i,(item,limit,*link) in enumerate(items):
            x=304+6*i
            side={'rocket-silo':'pipe','pump':'engine-unit','boiler':'stone-furnace'}.get(item)
            silo=bool(side)
            if silo:
                p.pole(x,y)
                x+=6
            s=-1 if silo else 1
            ident=f'm{abs(y)}{"n" if y<0 else "s"}x{i}'
            name='b'+ident
            lab.extend([f'{ident} = Assembler<entity=assembling-machine-2,recipe={item}> @({x-300},{y+SOUTH})',
                        f'{name} = Chest<entity=storage-chest> @({x+3*s-300},{y+SOUTH})',
                        f'net made{ident}: {ident}.take -> {name}.fill'])
            t=unlock.get(item,'base')
            m=machines[t]
            m.put('assembling-machine-2',x,y,'recipe='+item)
            m.put('storage-chest',x+3*s,y)
            cond=cap(item,limit)
            m.put('inserter',x+2*s,y,('W' if s==1 else 'E')+cond)
            p.pole(x-2,y-2)
            p.pole(x-2,y+2)
            p.pole(x+2,y-1)
            if item=='steel-chest':cond='' # also feeds the chest conversion row
            ingredients={r['name']:r['amount'] for r in cat.recipe(item)['ingredients']}
            if link:
                assert items[i-1][0]==link[0]
                ingredients.pop(link[0])
                m.put('inserter',x-2,y,'W'+cond)
                dest[prev+'.take'].append(ident+'.feed')
            if silo:
                p.row(x+3,x+5,y,'W')
                m.put('fast-inserter',x+2,y,'E'+cond)
                dest[inlet('extra'+ident,side,x+5,y,'e')].append(ident+'.feed')
                ingredients.pop(side)
            for off,k in zip(OFF,keys):
                available=PAIRS[k]+(('steel-chest',) if k=='C' and title=='Logistics' else ())
                used=set(available)&ingredients.keys()
                if not used:continue
                for part in used:
                    key=casebin+'.take' if part=='steel-chest' else source[k,part]
                    dest[key].append(ident+'.feed')
                far=abs(off)==4
                count=sum(ingredients.pop(part) for part in used)
                arm='long-handed-inserter' if far else 'fast-inserter' if count>=10 else 'inserter'
                if item=='steel-chest':
                    m.put('fast-inserter',x+1,y-2,'N')
                m.put(arm,x-int(far),y+(2 if off>0 else -2),('S' if off>0 else 'N')+cond)
            if ingredients:raise ValueError((item,ingredients))
            if item=='steel-chest':
                casebin=name
                # Put blanks onto the spare half of the green belt.
                m.put('inserter',x,y+2,'N')
            prev=name
    for k,x in X.items():
        for y in range(min(branches[k])+1,36):
            if y-1 in branches[k]:p.put('splitter',x+1,y,'N')
            else:p.col(x,y,y,'N')
    p.pole(354,-36)
    # Stock feed for space hardware. Use both regular pickup positions.
    for sign in (-1,1):
        machines['rocket-silo'].put('fast-inserter',353,-38+2*sign,('N' if sign<0 else 'S')+cap('rocket-silo',2))
    for y in (13,-21):
        for x in (310,351):
            p.put('roboport',x,y)
            p.pole(x-3,y)
        for x in (302,326,344):p.pole(x,y)
    for x in range(275,302,4):p.pole(x,13)
    for y in range(-14,11,6):p.pole(275,y)
    hall=p
    p=Parts()
    for y in range(91,133,6):p.pole(255,y)
    for x in (260,266,271):p.pole(x,132)
    p.put('roboport',276,100)
    for y in range(102,132,6):p.pole(273,y)
    # Bus junctions. Steel and red circuits share the first column.
    for x,a,b in ((254,65,61),(254,60,57),(254,56,51),(258,54,49),
                  (258,44,40),(258,39,36)):
        p.put('underground-belt',x,a,'N ug=in')
        p.put('underground-belt',x,b,'N ug=out')
    p.col(254,43,50,'N')
    p.row(254,255,42)
    p.col(261,43,49,'N')
    p.row(257,261,42,'W')
    p.col(256,38,42,'N')
    p.row(256,263,37)
    p.col(258,45,48,'N')
    p.row(258,264,35)
    # Two parallel drops leave crossings free for the six future launch lanes.
    for x,start,last in ((264,37,277),(265,35,276)):
        p.col(x,start,37,'S')
        p.under(x,38,40)
        p.under(x,41,45)
        p.col(x,46,48)
        p.under(x,49,51)
        p.col(x,52,53)
        p.under(x,54,56)
        p.col(x,57,64)
        p.under(x,65,67)
        p.col(x,68,start+SOUTH-1)
        hall.row(x,last,start)
    p.lines.extend(hall.lines)
    for x in (277,281):
        p.put('underground-belt',x,35+SOUTH,'E ug=in')
        p.put('underground-belt',x+3,35+SOUTH,'E ug=out')
    p.row(285,285,35+SOUTH)
    for i,(src,receivers) in enumerate(sorted(dest.items())):
        if src.endswith('.take'):
            # One product feeds both local storage and the upgrade machine.
            output=src[1:]
            j=next(j for j,line in enumerate(lab) if f': {output} ->' in line)
            lab[j]+=', '+', '.join(receivers)
            continue
        lab.append(f'net supply{i}: {src} -> '+', '.join(receivers))
    return p,machines,lab

def compile_mall():
    p,machines,lab=build()
    p.save('sb_midhall')
    arms=p.lines.copy()
    for tech,m in sorted(machines.items()):
        m.save('sb_mid_'+tech.replace('-','_'))
        arms.extend(s for s in m.lines if not s.startswith(('assembling-machine-2 ','storage-chest ')))
    for line in Path('sb_launch.ent').read_text().splitlines():
        x,y=map(int,line.split()[1].split(','))
        if 252<=x<=263 and y in (50,55,66):arms.append(line)
    Path('lab_sb_mid.ent').write_text('\n'.join(arms)+'\n')
    lab.insert(1,'building = Literal<file="lab_sb_mid.ent"> @(-300,0)')
    Path('lab_sb_mid.fk').write_text('\n'.join(lab)+'\n')

if __name__=='__main__':compile_mall()
