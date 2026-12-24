import sys
from fk.api import *
c=Catalog.load()
if __name__=='__main__':
    for r in sys.argv[1:]:
        x=c.recipe(r)
        if isinstance(x,dict):
            f=lambda L:' + '.join(f"{i.get('amount',i.get('amount_min','?'))} {i['name']}" for i in (L if isinstance(L,list) else L.values()))
            print(f"{r}: {x.get('energy_required',x.get('energy'))}s  {f(x.get('ingredients',[]))} -> {f(x.get('results',x.get('products',[])))} [{x.get('category')}]")
        else: print(r,x)
