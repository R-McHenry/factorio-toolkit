import sys; sys.path.insert(0,'/home/user/work/matekit')
from t_compiled_sushi import load
S='/tmp/claude-0/s/776719653131/scratchpad/loop/o_'; PAL=['#3f7fb5','#d07a3f','#3f9b57']
def comp(m):
    par={c:c for c in m.cells}
    def f(a):
        while par[a]!=a: a=par[a]
        return a
    for a,b in m.pair.items(): par[f(a)]=f(b)
    for c,src in m.links().items():
        for a,_ in src: par[f(a)]=f(c)
    r={}; [r.setdefault(f(c),[]).append(c) for c in m.cells]; r=sorted(r.values(),key=len,reverse=True)
    return {c:i for i,g in enumerate(r) for c in g}
def svg(n,t,sub,s=13):
    m=load(f'{S}{n}/{n}.fkp'); g=comp(m); xs=[c[0] for c in m.cells]; ys=[c[1] for c in m.cells]; x0,y0=min(xs),min(ys); W=max((max(xs)-x0+3)*s,330); o=[]
    for (x,y),(k,h) in m.cells.items():
        e=' stroke="#111" stroke-width="1.5"' if k=='split' else ''
        o.append(f'<g transform="translate({(x-x0+1.5)*s},{(y-y0+1.5)*s+44}) rotate({h*90})"><rect x="{-s/2+.5}" y="{-s/2+.5}" width="{s-1}" height="{s-1}" fill="{PAL[g[x,y]]}"{e}/><path d="M-2.8 1.8 L0 -2.3 L2.8 1.8" fill="none" stroke="#fff" stroke-width="1.5"/></g>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{(max(ys)-y0+3)*s+48}" style="vertical-align:top;margin-right:26px" font-family="sans-serif" fill="#1b1f24"><text x="13" y="17" font-size="16" font-weight="600">{t}</text><text x="13" y="36" font-size="13">{sub}</text>'+''.join(o)+'</svg>'
open('/home/user/work/loops.html','w').write('<body style="margin:14px;background:#fff;width:max-content">'+svg('loop','Branching roads','No splitters: one giant loop')+svg('block','A closed block','No splitters: two loops that never mix')+svg('block2','The same block, one splitter intersection','Outlined tiles: splitters. All one system again')+'</body>')
