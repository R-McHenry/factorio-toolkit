from tern import *
import tern, time, sys
src=open('b_efe.fk').read()
V={'near':src.replace('@(58, 101, rot 2)','@(200, 40, rot 2)').replace('@(74, 101, rot 2)','@(216, 40, rot 2)'),
 'norot':src.replace('@(58, 101, rot 2)','@(58, 73)').replace('@(74, 101, rot 2)','@(74, 73)'),
 'far101':src.replace('@(58, 101, rot 2)','@(158, 101, rot 2)').replace('@(74, 101, rot 2)','@(174, 101, rot 2)')}
force(research="none")
for k,s in V.items():
    open('t_efe.fk','w').write(s); W=load_world('b13h'); t=time.time(); print('==',k)
    import io,contextlib; b=io.StringIO()
    with contextlib.redirect_stdout(b): W.part('t_efe','t_efe.fk',pole='small-electric-pole',free=W.reserved,effort=Effort(ground=True))
    print([l[:200] for l in b.getvalue().split('\n') if 'unrouted' in l or 'verdict' in l], round(time.time()-t))
