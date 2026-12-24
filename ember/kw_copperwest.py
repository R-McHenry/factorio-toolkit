"""Route two connected copper nets on the measured factory. Run from Ember."""
import json
from collections import Counter
from fk.api import Catalog, Effort, Options, Scoped, force, judge, route, write_layout
from kw_nets_test import compiled, interrupt
from kw_rim import terrain
from kw_window import record

def field():
    for line in record('kw_casting400a','.jsonl').open(encoding='utf8'):
        if '"seen"' not in line:
            continue
        r=json.loads(line)
        if r.get('row')=='view' and len(r['result']['seen'])>18000:
            return r['result']['seen']
    raise ValueError('Missing end-of-play survey')

def build():
    force(research='none')
    cat=Catalog.load()
    chunks,blocked,_=terrain()
    ports=[]
    for key in field():
        x,y,n=key.split('/')[-1].split(',')
        x,y=int(x),int(y)
        n=n.split('#')[0]
        if n=='roboport':ports.append((x,y))
        if not 144<=x<=320 or not -96<=y<=13:continue
        try:w,h=cat.size(n)
        except KeyError:w,h=1,1
        if n.endswith('splitter'):w=h=2
        blocked.update((i,j) for i in range(x-w//2,x+(w+1)//2) for j in range(y-h//2,y+(h+1)//2))
    for x in range(151,316):
        for y in range(-89,8):
            if not any(-55<=x-a<55 and -55<=y-b<55 for a,b in ports):
                blocked.add((x,y))
    # Reserve the two reachable ends for the crossing retrofit.
    link,need,start=compiled('burrow')
    span=frozenset((167,y) for y in range(-59,-55))
    under=route(link,start,need,options=Options(keep_off=span,work=4000,effort=Scoped(Effort(ground=True))))
    interrupt(link,need,under.layout,[(167,-60),(167,-55)])
    assert [e.name for e in under.layout.entities.values()]==['underground-belt']*2
    write_layout(under.layout,'kw_burrow.fkp')
    # Only the straight piece under the splitter changes on the old mill.
    blocked.remove((311,-88))
    d,t,l=compiled('coppertee')
    verdict=judge(d,l,t).verdict
    assert verdict.complete,verdict
    assert not set().union(*(l.cells(cat,e) for e in l.entities.values())) & blocked
    write_layout(l,'kw_coppertee.fkp')
    # Compile each abutting module in its own local box, including local
    # keep-outs. FK joins the output to the next input when pasted.
    for mod,a,b,w,h in [('Ridge',212,-89,99,1),('Header',151,-24,1,32),('Crossing',151,-89,61,65)]:
        design,t,l=compiled('copperwest',module=mod)
        off=frozenset((x-a,y-b) for x,y in blocked if a<=x<a+w and b<=y<b+h)
        r=route(design,l,t,options=Options(keep_off=off,work=26000,effort=Scoped(Effort(ground=True))))
        v=judge(design,r.layout,t,routed=r)
        print(mod,v.verdict,Counter(e.name for e in r.layout.entities.values()),flush=True)
        assert v.verdict.complete,str(v.findings)[:340]
        cells={(x+a,y+b) for e in r.layout.entities.values() for x,y in r.layout.cells(cat,e)}
        assert not cells & blocked,cells & blocked
        blocked.update(cells)
        middle=sorted(r.layout.entities)[len(r.layout.entities)//2]
        interrupt(design,t,r.layout,[r.layout.xy(r.layout.entities[middle])])
        write_layout(r.layout,'kw_copperwest_'+mod.lower()+'.fkp')

if __name__=='__main__':build()
