"""waiting.py MIN: the statements of ts.plan each block stood at in minute MIN (label or line, and the condition it waited for)"""
import json,sys,re
M=float(sys.argv[1])*3600
done={}
for l in open('C:/fk/.game/tern/plays/ts.jsonl'):
    try: r=json.loads(l)
    except: continue
    if r.get('tick',0)<=M and r.get('kind')=='act' or 'text' in r: pass
ran=set()
for l in open('ts.txt',encoding='utf-8',errors='replace'):
    m=re.match(r'\[ *\d+\] +(?:(\d+)h)?(\d+)m(?:(\d+)s)? +tick +(\d+)  (.*)',l)
    if m and int(m[4])<=M: ran.add(m[5].strip())
L=open('tern.plan').read().split('\n'); i=0
while i<len(L):
    if L[i].startswith('['):
        j=i
        while L[j]!=']': j+=1
        wait=[]; n=0; st=None
        for k in range(i,j):
            t=re.sub(r'^\s*(\[\s*)?','',L[k]).strip()
            if not t or t.startswith('#'): continue
            if t.startswith(('when ','at ')): wait.append(t); continue
            t2=re.sub(r'^\w+: ','',t)
            if any(t2[:60]==r[:60] for r in ran): wait=[]; n+=1; continue
            st=(k+1,t); break
        if st and not re.search(r'99h|nil\.fkp',' '.join(wait)+st[1]): print(st[0],n,'done;',' / '.join(w[:230] for w in wait),'->',st[1][:60])
        i=j
    i+=1
