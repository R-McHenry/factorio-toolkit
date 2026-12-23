import nets, game, model
from kit import *
def grid():
    N=Net().add('c',cross2())
    for a in 'NESW':
        N.mate(f'c.{a}',f'r{a}',straight2(14),'W').mate(f'r{a}.E',f's{a}',split(),'E').mate(f's{a}.W',f'st{a}',stub('AB'['NESW'.index(a)%2]),'P')
    return N
def loop():
    """Four T junctions in a ring of two-track road, a station off each: it closes on itself by its ports."""
    N=Net().add('t0',cross2('NES'))
    N.mate('t0.E','a',straight2(14),'W').mate('a.E','t1',cross2('NWS'),'W').mate('t1.S','b',straight2(14),'W').mate('b.E','t2',cross2('NWS'),'N')
    N.mate('t2.W','c',straight2(14),'W').mate('c.E','t3',cross2('NES'),'E').mate('t3.N','d',straight2(14),'W')
    for i,(t,p) in enumerate((('t0','N'),('t1','N'),('t2','S'),('t3','S'))): N.mate(f'{t}.{p}',f'r{i}',straight2(14),'W').mate(f'r{i}.E',f's{i}',split(),'E').mate(f's{i}.W',f'st{i}',stub('AB'[i%2]),'P')
    return N
if __name__=='__main__':
    game.clear()
    for nm,N in (('tree',nets.tree()),('hybrid',nets.hybrid()),('cross',grid()),('loop',loop())):
        T=N.finish(); G=model.Graph(T); r=game.build(T,nm+'#1')
        a,b,ok=game.agree(G,nm+'#1')
        P=game.paths(T,G,nm+'#p'); M={(G.names[i],G.names[j]) for i,j in G.path}
        print(f'{nm:8} {len(T.pieces)} rails, {len(T.signals)} signals, open ports {N.open}; game: {r}; blocks game {a} model {b} same partition: {ok}; too-short waits {len(G.short)}; paths game {len(P)} model {len(M)} same: {P==M}')
