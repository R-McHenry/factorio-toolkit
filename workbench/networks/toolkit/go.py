import sys, time, collections
sys.path.insert(0,'/home/user/work/railport/fk-rail')
from fk import api
from fk.rail.lay import lay_tracks
from fk.facts.catalog import Catalog
from fk.judge.calls import judge
from fk.asks.step import asks
CAT=Catalog.load()
def make(f):
    from fk.lang import parser; d=api.elaborate(f); r=lay_tracks(d,d.layout)
    return d, r
if __name__=='__main__':
    t=time.time(); d,r=make(sys.argv[1])
    print('\n'.join(f.text()[:400] for f in d.findings if f.code!='open-port')[:3000]); print('\n'.join(r.lines)[:5000]); v=judge(d,r.layout,asks(d)); print(v.verdict); print(collections.Counter(e.name for e in r.layout.entities.values()), '%.1fs'%(time.time()-t))
