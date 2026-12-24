N=[33+3*k for k in range(9) if k!=1]; S=[33+3*k for k in range(6)]     # (a pole of the first grid stands at 35,-11)
open('ents/labs3.ent','w').write('\n'.join([f'lab {x},-12' for x in N]+[f'inserter {x},-10 S' for x in N]+[f'lab {x},3' for x in S]+[f'inserter {x},1 N' for x in S])+'\n')
