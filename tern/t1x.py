import sys,time
from fk.api import *
from tern import show
force(research="none")
d=elaborate(sys.argv[1]); 
for f in d.findings: print('ELAB',f.code,f.where,f.msg[:300])
t=asks(d); b=standing_layout(d); s=time.time(); r=route(d,b,t,options=Options(effort=Scoped(Effort(ground=True)))); j=judge(d,r.layout,t,routed=r); show(j,40); print(round(time.time()-s,1)); write_layout(r.layout,'out/t1x.fkp')
for f in j.findings: print('--',f.code,f.where,f.msg[:900])
