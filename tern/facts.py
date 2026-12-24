import sys
from fk.api import *
c=Catalog.load()
def rec(n):
    r=c.recipe(n) if hasattr(c,'recipe') else None
    return r
if __name__=='__main__':
    print([m for m in dir(c) if not m.startswith('_')])
