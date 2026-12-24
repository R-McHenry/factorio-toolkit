from tern import *
import glob
open('b_nil.fk','w').write('# nothing: a mark that a clock has run out (a paste of it is built at once)\nl = Literal<file="ents/nil.ent"> @(0, 0)\n')
open('ents/nil.ent','w').write('')
d=elaborate('b_nil.fk'); print([(f.code,f.msg[:160]) for f in d.findings][:5]); write_layout(standing_layout(d),'out/nil.fkp')
