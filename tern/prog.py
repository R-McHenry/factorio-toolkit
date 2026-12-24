import json,sys  # the brackets: construction robots [busy, idle], then logistic robots [busy, idle]
a,b=int(sys.argv[1]),int(sys.argv[2])
for l in open('C:/fk/.game/tern/plays/'+(sys.argv[3] if len(sys.argv)>3 else 'ts')+'.jsonl'):
    r=json.loads(l)
    if r.get('row')=='interval' and a*3600<=int(r['tick'])<=b*3600 and int(r['tick'])%3600==0:
        s=r['stock'] or {}; m=r['made']; q=r.get('research') or ['-',0]
        print(int(r['tick'])//3600,'std',sum(r['stands'].values()),'gh',sum(r['ghosts'].values()),' '.join(f'{k[:9]}={v}' for k,v in sorted(r['ghosts'].items(),key=lambda q:-q[1])[:5]),
          '| Fe',m.get('iron-plate'),'Cu',m.get('copper-plate'),'r',m.get('automation-science-pack'),'g',m.get('logistic-science-pack'),'b',m.get('chemical-science-pack',0),'mil',m.get('military-science-pack',0),'mine',f"{m.get('land-mine',0)}/{s.get('land-mine',0)}",'| blt',s.get('transport-belt'),'drl',s.get('electric-mining-drill'),'|',str(q[0])[:16],round(float(q[1] or 0),2),r['robots'],r['logistic'])
