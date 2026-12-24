"""power east: 28 boilers and 56 engines (50 MW) on the plain between the eastern coal and the lake"""
from roads import *
N=14; X0=346
w=lambda n,l: write('pw_'+n,l)
# three coal columns onto one trunk, a lane from either side; one splitter, a belt for each row of boilers
w('coal',path([(384,-164),(384,-167),(394,-167)])+path([(391,-164),(391,-166)],last='S' and 'N')+path([(398,-164),(398,-167),(396,-167)])
  +path([(395,-167),(395,-183)])+['splitter 395,-184 N']+path([(394,-185),(394,-186),(X0+3*N-1,-186)])+path([(395,-185),(395,-187),(X0-3,-187),(X0-3,-188),(X0-2,-188)]))
