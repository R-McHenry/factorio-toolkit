import sys
from tern import *
force(research="none")
for n in sys.argv[1:]: write_layout(standing_layout(elaborate(f'{n}.fk')),f'out/{n}.fkp'); print(n, open(f'out/{n}.fkp').read()[-120:])
