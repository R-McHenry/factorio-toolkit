from fk.api import *
import sys
force(research="none")
d=elaborate(sys.argv[1])
for f in d.findings: print('ELAB',f.code,f.where,f.msg[:200])
t=asks(d); r=route(d,standing_layout(d),t,options=Options(effort=Scoped(Effort(ground=True,lanes=True)))); j=judge(d,r.layout,t,routed=r); print(j.verdict)
for f in j.findings: print(f.code,f.where,f.msg[:300])
