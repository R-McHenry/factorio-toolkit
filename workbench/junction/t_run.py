"""Normal running from the stations, in the game: does it drift into the lock-up the model lists?"""
import nets, model, game, collections
G4=model.Graph(nets.hybrid(3).finish()); G0=model.Graph(nets.hybrid(3,hold=False).finish()); game.clear()
for i in range(14): game.build(G4.T,f'wait4#{i}',(0,1,3,4),(30,300),i+1); game.build(G4.T,f'wait3#{i}',(0,1,3),(30,300),i+40) if i<5 else None; game.build(G0.T,f'nowait4#{i}',(0,1,3,4),(30,300),i+80) if i<5 else None
STAT=open('stat.lua').read()
def snap():
    return {tuple(l.split('|')[:2]):l.split('|')[2:] for l in game.lua(STAT,'stat').split('\n')[1:]}
game.play('10m'); m0=snap(); game.play('9m'); a=snap(); game.play('1m'); b=snap()
c=collections.defaultdict(lambda:[0,set(),0.])
for k in b:
    v=k[0].split('#')[0]; c[v][1].add(k[0]); c[v][2]+=float(b[k][2])
for v in c:
    lock=[s for s in c[v][1] if sum(a[k][1]==b[k][1] and b[k][0]=='wait_signal' for k in b if k[0]==s)>=2]
    print(v,'locked',len(lock),'of',len(c[v][1]),'after 20 min; energy per copy',round(c[v][2]/len(c[v][1])),'MJ')
assert not any(x[0]=='no_path' for x in b.values())
