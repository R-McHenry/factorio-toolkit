"""No game: every module conforms, wrong ones are refused by name, and conforming is enough to mate."""
import itertools
from library import *
LIB=[f(F) for F in (BUS4,SCIENCE) for f in (straight,right,left,split,merge)]+[road(),road_turn(),road_end(),junction(),junction('ESW')]
if __name__=='__main__':
    print('conform:',', '.join(m.name for m in LIB)); print('own mate:',{F.name:F.own_mate for F in (BUS4,SCIENCE,SUSHI)})
    good=bad=0
    for a,b in itertools.product(LIB,LIB):                       # every edge against every edge
        for x,y in itertools.product(a.edges,b.edges):
            A,B=a.edges[x],b.edges[y]
            try: n=Net().add('a',a).mate(f'a.{x}','b',b,y)
            except MateError as e:
                assert A.face!=B.face or not A.face.mates(A.role,B.role) or 'both stand' in str(e),e; bad+=1; continue
            o=STEP[A.side]; P={(c[0]+o[0],c[1]+o[1]):(w,i) for c,w,i in A.cells()}; Q={c:(w,i) for c,w,i in n.edge(f'b.{y}').cells()}
            assert P.keys()==Q.keys() and all(P[c][0]!=Q[c][0] and P[c][1]==Q[c][1] for c in P),(a.name,x,b.name,y); good+=1
    print(f'every edge against every edge: {good} pairs mate and all their lanes line up, flow through and carry the same items; {bad} refused by name')
    def no(what,f):
        try: f()
        except MateError as e: print(' refused',what,'->',e); return
        raise SystemExit('ALLOWED '+what)
    def wrong(change):
        m=Module('mine'); 
        for i in range(4): m.path([(x,i) for x in range(3)],E)
        F=BUS4; at=(2,0)
        if change=='missing': del m.cells[2,2]
        if change=='backwards':
            for x in range(3): m.cells[x,1]=('belt',W)
        m.edge('i',F,'socket',(0,3),W); m.edge('o',F,'plug',at,E)
        if change=='swapped':
            m=Module('mine'); m.path([(0,0),(1,0),(1,1),(2,1)],E); m.path([(0,1),(0,2),(1,2),(2,2)],E); m.path([(0,3),(1,3),(2,3)],E); m.path([(2,0)],E); m.edge('o',F,'plug',at,E)
        return m.check()
    for c in ('missing','backwards','swapped'): no('a bus with a lane '+c,lambda:wrong(c))
    no('plug to plug',lambda:Net().add('a',straight(BUS4)).mate('a.o','b',straight(BUS4),'o'))
    no('science to bus',lambda:Net().add('a',straight(BUS4)).mate('a.o','b',straight(SCIENCE),'i'))
