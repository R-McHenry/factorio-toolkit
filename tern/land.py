"""the landing on another planet: what goes up, in how many rockets, and the plan lines that bring it down. Used by make_plan.py and, on the
bench, by itself"""
import math
W={l.split()[0]:(float(l.split()[1]),int(l.split()[2])) for l in open('C:/fk/tern/out/weights.txt') if len(l.split())==3}
def D(**k): return {a.replace('_','-'):v for a,v in k.items()}
def tonnes(S): return sum(W[k][0]*v for k,v in S.items())/1e6
def loads(S,slots=10,cap=1e6):
    """the load in rockets (cap a million, ten slots) or pods (cap None): [(item, count)] each"""
    out=[]; cur=[]; n=0; m=0.0
    for k,v in S.items():
        w,st=W[k]
        while v>0:
            room=(slots-n)*st if cap is None else min((slots-n)*st,int((cap-m)/w+1e-6))
            if room<=0: out.append(cur); cur=[]; n=0; m=0.0; continue
            t=min(v,room); cur.append((k,t)); n+=math.ceil(t/st); m+=t*w; v-=t
    if cur: out.append(cur)
    return out
def down(S,platform,surface,x,y,robots=45,first=(),label='kit-spider'):
    """the spider in the first pod with its robots, the rest after it, a pod every four seconds"""
    L=[f'  game --file spider.lua drop platform={platform} x={x} y={y} spiders=1 construction-robot={robots}','  at +25s',
       f'  game --file spider.lua deploy surface={surface} x={x} y={y} radius=6 label={label}']
    for i,p in enumerate(loads({k:v for k,v in S.items() if k!='construction-robot'},cap=None)):
        L+=[f'  game --file spider.lua drop platform={platform} x={x-6+4*(i%4)} y={y+4+4*(i//4)} spiders=0 '+' '.join(f'{k}={v}' for k,v in p),'  at +4s']
    L+=['  at +22s',f'  game --file spider.lua empty x={x} y={y+4} radius=14',f'  at +{int(12+sum(v for k,v in S.items() if k!="construction-robot")*.2)}s']
    return L
# the first landing on Vulcanus: what is built out of the trunk, and what the port's robots unload into its chests. (A robot takes one thing
# a trip out of a pod: eleven hundred things were four minutes, and the spider walked off with a tenth of them)
V1=D(construction_robot=45,logistic_robot=20,assembling_machine_2=6,chemical_plant=1,electric_mining_drill=2,fast_inserter=17,long_handed_inserter=4,medium_electric_pole=30,offshore_pump=1,passive_provider_chest=8,
     pipe=70,pipe_to_ground=32,pumpjack=2,requester_chest=6,roboport=1,solar_panel=6,steam_turbine=4,transport_belt=42,underground_belt=2,storage_chest=4)
V1B=D(steel_plate=250,electronic_circuit=500,refined_concrete=80,lubricant_barrel=4)
def walk(pts,t=9): return [q for x,y in pts for q in (f'  game --file spider.lua go {x},{y}','  when arrived kit-spider',f'  at +{t}s')]
def rocks(pts,t=20):
    """the rocks about each stop ordered out, for the tungsten in them; what the spider's robots leave, the home port's fetch"""
    return [q for x,y in pts for q in (f'  game --file spider.lua go {x},{y}','  when arrived kit-spider',f'  game --file spider.lua clear x={x} y={y} radius=19',f'  at +{t}s')]
def home(x=142,y=36,t=20):
    """back beside the port: its robots unload the trunk into the chests, all but twenty robots"""
    return [f'  game --file spider.lua go {x},{y}','  when arrived kit-spider','  game --file spider.lua requests clear construction-robot=20:20 trash=yes',f'  at +{t}s','  game --file spider.lua state']
CLOCKS=[]
def walker(tag,on,slack=1.0,gap=6):
    """a part's pieces (pieces.py), each pasted from where it is built and left when it stands, or when its clock is out"""
    import json
    o=[]
    for i,(x,y,f,c) in enumerate(json.load(open(f'C:/fk/tern/out/{tag}.pieces.json')),1):
        o+=[f'  game --file spider.lua go {x},{y}','  when arrived kit-spider',f'  {tag}{i}: paste out/{f}.fkp @0,0 ghosts on {on}',f'  {tag}{i}c: paste out/nil.fkp @0,0 ghosts',f'  when built {tag}{i} or built {tag}{i}t']
        CLOCKS.append(f'[ when built {tag}{i}c\n  at +{int(45+c*slack)}s\n  {tag}{i}t: paste out/nil.fkp @0,0 ghosts\n]')
        o+=[f'  at +{gap}s']
    return o
def v_first(P='vulcanus',plat='S1',bulk={}):
    """the first works piece by piece, the port's robots in it as soon as it stands; then the ground's rocks for tungsten"""
    L=['  game --file spider.lua requests clear trash=no']+walker('v1',P)
    # the port's logistic robots by hand; its builders out of the trunk into the chests, and a chest and a hand of the design's put them in
    L+=['  game --file spider.lua go 140,38','  when arrived kit-spider',f'  carry logistic-robot 20 in @138,30 --name roboport --inventory roboport_robot on {P}','  at +8s','  game --file spider.lua requests clear construction-robot=20:20 trash=yes','  at +18s']
    L+=[q for i,p in enumerate(loads(bulk,cap=None)) for q in (f'  game --file spider.lua drop platform={plat} x={134+4*i} y=46 spiders=0 '+' '.join(f'{k}={v}' for k,v in p),'  at +4s')]+['  at +22s','  game --file spider.lua empty x=138 y=46 radius=14']
    L+=[f'  v1f: paste out/v1f.fkp @0,0 ghosts on {P}']
    L+=rocks([(165,-22)])+home()+rocks([(125,65)])+home()
    return L
if __name__=='__main__':
    T=dict(V1,**V1B); print('tonnes',tonnes(T),'rockets',len(loads(T)))
    K=dict(V1B,carbon=200); S=dict(V1,**K)
    open('C:/fk/tern/vland.plan','w').write("from d0\n[ at +1s\n  game --file mkplan.lua\n  game --file vtech.lua\n  game --file vhub.lua S1 "+' '.join(f'{k}={v}' for k,v in S.items())+"\n"+'\n'.join(down(V1,'S1','vulcanus',140,42)+v_first(bulk=K))+"""
]
"""+'\n'.join(CLOCKS)+"""
end +19m
""")
