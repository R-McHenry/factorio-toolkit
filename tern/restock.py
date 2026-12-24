"""only the mall's stocks of make_opening.py: its restock lines, without compiling the opening again"""
import re
from tern import *
force(research="none")
s=open('make_opening.py').read(); i=s.index('def restock('); exec(s[i:s.index("save_world(W,'opening')")])
