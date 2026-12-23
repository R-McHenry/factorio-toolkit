import nets, model, random, time, sys
from multiprocessing import Pool
from t_blocks import grid, loop
CASES=[('tree, 4 trains',lambda:nets.tree(),(0,1,2,3)),('tree, 5 trains',lambda:nets.tree(),(0,1,2,3,4)),
 ('hybrid wait on link, 3',lambda:nets.hybrid(3),(0,1,3)),('hybrid wait on link, 4',lambda:nets.hybrid(3),(0,1,3,4)),('hybrid wait on link, 5',lambda:nets.hybrid(3),(0,1,2,3,4)),
 ('hybrid no wait, 4',lambda:nets.hybrid(3,hold=False),(0,1,3,4)),('hybrid no wait, 5',lambda:nets.hybrid(3,hold=False),(0,1,2,3,4)),
 ('loop of 4 stations, 3',loop,(0,1,2)),('cross of 4 stations, 3',grid,(0,1,2))]
def job(i):
    nm,f,tr=CASES[i]; t=time.time(); G=model.Graph(f().finish()); out=[]
    s=model.Sim(G,tr,greedy=False); S,full=s.explore(400000)
    if not full: return i,f'{nm:26} more than {len(S)} states'
    dead,doomed,stuck=s.judge(S); ex=''
    if dead:
        import collections
        d=min(stuck or dead,key=lambda x:sum(a[0]!='s' for a in x)); ex='\n      e.g. '+s.show(d)
    r=random.Random(3); lost=sum(s.roll(r,3000,dead=dead)[1] is not None for _ in range(60)) if dead else 0
    return i,f'{nm:26} {len(S):6} states  dead {len(dead):5}  doomed {len(doomed):5}  random play locked up {lost}/60 in 3000 events  ({time.time()-t:.0f}s){ex}'
if __name__=='__main__':
    with Pool(4) as p:
        for i,l in sorted(p.imap_unordered(job,range(len(CASES)))): print(l)
