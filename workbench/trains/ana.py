import collections,glob,re,sys
S={}
for f in glob.glob('s*.txt'):
    L=open(f).read().split('\n');t=int(L[0].split()[1])
    S[t]={tuple(l.split('|')[:2]):l.split('|')[2:] for l in L[1:] if '|' in l}
T=sorted(S);last=S[T[-1]];R=collections.defaultdict(lambda:collections.defaultdict(list))
for k in last:R[k[0].split('#')[0]][k[0]].append(k)
print(f'{len(T)} samples to {T[-1]/3600:.0f} min')
for v,runs in R.items():
    out=[]
    for s,ks in sorted(runs.items()):
        stop=None
        for a,b in zip(T,T[1:]):                       # a copy is stuck from the first minute after which nothing ever moved
            if all(abs(float(S[a][k][2])-float(last[k][2]))<.05 and S[a][k][1]==last[k][1] for k in ks): stop=a/3600;break
        out.append((stop,sum(float(last[k][2]) for k in ks),[last[k][0] for k in ks]))
    print(f"{v:22} stuck {sum(o[0] is not None for o in out)}/{len(out)}  at min {[round(o[0],1) if o[0] else '-' for o in out]}  fuel MJ {[round(o[1]) for o in out]}")
    for o in out[:1]:
        if o[0]:print('      e.g.',o[2])
print('single trains that never moved in the last stretch while others did:')
a,b=T[-4] if len(T)>3 else T[0],T[-1]
c=collections.Counter()
for k in last:
    c[k[0].split('#')[0]]+=abs(float(S[a][k][2])-float(last[k][2]))<.05
print('  ',dict(c), f'over {(b-a)/3600:.0f} min')
