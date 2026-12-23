import nets, model, game, random, statistics as st
G=model.Graph(nets.hybrid(3).finish()); s=model.Sim(G,(0,1,3,4),greedy=False); S,_=s.explore(); dead,doomed,stuck=s.judge(S); r=random.Random(8)
moving=lambda x:sum(t[0]!='s' for t in x)
D=r.sample(sorted(dead,key=str),12); L=r.sample(sorted((x for x in S if x not in doomed and moving(x)>=3 and any(t[0]!='s' and t[2]>0 for t in x)),key=str),24)
game.clear()
for i,x in enumerate(D+L): game.place(G.T,G,('dead' if i<12 else 'live')+f'#{i}',x)
game.play('2m'); W=game.where(); assert not any(a=='no_path' for w in W.values() for a,_ in w), 'no path'; ok=collections=0; res={'dead':[0,0],'live':[0,0]}
for i,x in enumerate(D+L):
    k='dead' if i<12 else 'live'; w=W[f'{k}#{i}']; stuckn=sum(a!='wait_station' for a,_ in w); res[k][0]+=stuckn>0; res[k][1]+=1
    if (stuckn>0)!=(k=='dead'): print('differs',k,s.show(x),w)
print('states set up in the game: called dead by the model and still locked after 2 minutes',res['dead'],'; called live and locked',res['live'])
