"""Reproducible, isolated FK tests. Run from ember with PYTHONPATH=C:/fk."""
import argparse
from collections import Counter
from fk.api import Oracle, force, read_layout, elaborate, asks, standing_layout

# Production file base, placement, half-turn, feed allowances in items per minute.
CASES = {
    'bank': ('sb_bank',143,13,False,dict(copper=900,iron=600)),
    'launch': ('sb_launch',235,68,False,dict(copper=480,resin=120,steel=48,green=30,red=30)),
    'structures': ('sb_structures',235,68,False,dict(copper=480,resin=120,steel=48)),
    'modules': ('sb_modules',249,68,False,dict(green=30,red=30)),
    'science': ('sb_science',214,68,False,dict(copper=90,greens=90,plastic=90,sulfur=15,motors=30)),
    'boards': ('sb_boards',144,68,False,dict(iron=90,copper=135)),
    'engines': ('sb_engines',172,103,True,dict(iron=153,steel=38.25)),
    'mall': ('sb_mall',132,69,False,dict(iron=450,copper=135)),
    'oil': ('sb_oil',194,98,True,dict(steel=90,cu=120,iron=180,sheet2=180)),
}

CASES['east']=(*CASES['science'][:4],dict(copper=90,greens=90,motors=30,**{'resin':90,'yellowBin.take':15}))

CASES['shared']=('sb_science',214,68,False,dict(copper=90,bulkcopper=540,greens=180,
    motors=30,steel=48,**{'resin':270,'yellowBin.take':15}))

CASES['factory']=(*CASES['shared'][:4],dict(coal=135,gas=2700,
    **{k:v for k,v in CASES['shared'][4].items() if k!='resin'}))

CASES['upgrade']=(*CASES['factory'][:4],dict(CASES['factory'][4],**{'base.take':1.5}))

CASES['stress']=(*CASES['upgrade'][:4],dict(westiron=600,westcopper=900,
    eastbankiron=600,eastbankcopper=900,
    **{k:v for k,v in CASES['upgrade'][4].items() if k!='greens'}))

def prepare(name):
    prod,x,y,turned,rates=CASES[name]
    d=elaborate('lab_sb_'+name+'.fk')
    layout=standing_layout(d)
    # A single empty roboport supplies the network required by stock-limited arms.
    def entities(l,local):
        for e in l.entities.values():
            if local and name not in ('launch','shared','factory','upgrade','stress') and e.name=='roboport': continue
            a,b=e.piece.xy(l.node)
            r=e.piece.dir(l.node) or 0
            if local:
                if turned:a,b,r=-a,-b,(r+8)%16
                a,b=x+a,y+b
            yield (e.name,a,b,r,tuple(sorted(e.attrs)))
    expected=Counter(entities(read_layout(prod+'.fkp'),False))
    if name=='launch':
        for f in ('sb_modules','sb_structures'):
            expected.update(entities(read_layout(f+'.fkp'),False))
    if name=='stress':
        for f in ('sb_bank','sb_bank2','sb_surplus'):
            expected.update(entities(read_layout(f+'.fkp'),False))
        expected.update(e for e in entities(read_layout('sb_green_return.fkp'),False) if e[2]==55)
    if name in ('upgrade','stress'):expected.update(entities(read_layout('sb_upgrade.fkp'),False))
    if name in ('factory','upgrade','stress'):expected.update(entities(read_layout('kw_poly.fkp'),False))
    if name in ('shared','factory','upgrade','stress'):
        for f in ('sb_redworks','sb_resin','sb_launch','sb_structures','sb_modules'):
            expected.update(entities(read_layout(f+'.fkp'),False))
    if name in ('east','shared','factory','upgrade','stress'):
        for f in ('sb_east','sb_chemfeed','sb_sulfur_in'):
            expected.update(entities(read_layout(f+'.fkp'),False))
    if Counter(entities(layout,True))!=expected:
        raise ValueError(name+' fixture does not match current build')
    t=asks(d)
    assert {r.port[1:] for r in t.rows if r.port.startswith('.') and r.port not in ('.boards','.reserve')}=={k for k in rates if '.' not in k}
    return d,layout,t,rates

# Controlled demand lets intermediate buffers back up in the two shops.
DEMAND={'transport-belt':12,'electric-mining-drill':3,'inserter':8,
        'assembling-machine-1':2,'pipe':8,'storage-tank':2,'pipe-to-ground':4}

def run(name,minutes,warm,windows,scale,stocked,inspect):
    d,l,t,rates=prepare(name)
    with Oracle(research='none') as o:
        p=o.paste(l,rot=2 if CASES[name][3] else 0,design=d,table=t)
        print(name,o.version,'feed/min',rates,'x',scale,'warmup',warm,'minutes',flush=True)
        outputs={}
        for r in t.rows:
            if r.port.lstrip('.') in rates:
                item={'base.take':'assembling-machine-2','yellowBin.take':'sulfur'}.get(r.port)
                o.supply(d,t,r.port,item=item,rate=scale*rates[r.port.lstrip('.')]/60,paste=p)
            elif name in ('upgrade','stress') and r.port=='b0.fill':continue
            elif r.port.endswith('.fill') or r.port in ('.boards','.reserve'):
                draw=DEMAND.get(r.items[0],900)/60 if stocked else 15
                o.sink(d,t,r.port,rate=draw,intermittent=False,paste=p)
                outputs[r.port]=r.items[0]
        assert outputs
        o.advance(warm*3600,warmup=True)
        totals=Counter()
        for i in range(windows):
            o.advance(minutes*3600)
            m=o.measured(d,t,paste=p)
            values={r.port:r.got*60 for r in m.rows if r.port in outputs or r.port.lstrip('.') in rates}
            actual=Counter()
            for port,item in outputs.items():actual[item]+=values[port]
            totals.update(actual)
            print(i+1,'in',*(f'{k.lstrip(chr(46))}={v:.2f}' for k,v in values.items() if k not in outputs),
                  'out',*(f'{k}={v:.2f}' for k,v in actual.items()),flush=True)
        if inspect:
            seen=o.reading(None)
            for k,e in seen.layout.entities.items():
                x,y=e.piece.xy(seen.layout.node)
                if e.name=='chemical-plant' or 'assembling' in e.name or (x+214,y+68) in [(209,70),(222,74),(228,68),(222,88),(221,98),(223,92),(229,79),(215,81),(222,53),(209,53),(235,46),(210,51)]:
                    s=seen.seen[k]
                    print(x,y,e.name,s.doing,s.holds)
        print(name,'mean/min',*(f'{k}={v/windows:.2f}' for k,v in totals.items()),flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('names',nargs='*')
    a.add_argument('--minutes',type=int,default=2)
    a.add_argument('--warm',type=int,default=3)
    a.add_argument('--windows',type=int,default=3)
    a.add_argument('--scale',type=float,default=1.0)
    a.add_argument('--stocked',action='store_true')
    a.add_argument('--inspect',action='store_true')
    a.add_argument('--check',action='store_true')
    args=a.parse_args()
    if args.warm<0 or min(args.minutes,args.windows,args.scale)<=0:
        a.error('Expected nonnegative warmup and positive window length, window count and supply multiplier')
    force(research='none')
    for name in args.names or CASES:
        if args.check:print(name,len(prepare(name)[1].entities),'OK')
        else:run(name,args.minutes,args.warm,args.windows,args.scale,args.stocked,args.inspect)
