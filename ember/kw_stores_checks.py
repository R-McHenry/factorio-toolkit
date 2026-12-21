"""Check that all shared output stamps match their FK sources and total bill."""
from collections import Counter
from pathlib import Path
from fk.api import Catalog,read_layout
from fk.circuits.copper import wires_of
from dataclasses import replace
from kw_stores import NEW,variant

def signature(l):
    def key(e):
        return (l.xy(e),e.name,l.dir(e) or 0,tuple(sorted((k,str(v)) for k,v in e.attrs)))
    layout=Counter(key(e) for e in l.entities.values())
    wires=Counter((wire.colour,tuple(sorted(l.xy(l.entities[i])for i in (wire.a,wire.b))))for wire in l.wires)
    return layout,wires

def check():
    plan=Path('kilnway.plan').read_text()
    cat=Catalog.load()
    delta=Counter()
    for old,new in NEW.items():
        actual=read_layout(new+'.fkp')
        # Match write_layout's canonical copper pass before comparing wires.
        source=variant(old)
        manual=tuple(w for w in source.wires if w.colour!='copper')
        expected=replace(source,wires=manual+tuple(wires_of(source,cat)))
        assert signature(actual)==signature(expected),new
        if old=='kw_sprint_red' and 'paste kw_redpower_bank.fkp ' in plan:
            from kw_redpower import bank
            assert 'paste '+new+'.fkp ' not in plan
            new='kw_redpower_bank'
            actual=read_layout(new+'.fkp')
            assert signature(actual)==signature(bank()),new
        count=plan.count('paste '+new+'.fkp ')
        assert count>0,new
        if old=='kw_stocktap':
            # Only the eastern post shares a chest. The reserve stays independent.
            assert 'reserveIron: paste kw_stocktap.fkp @0,0' in plan
            assert 'extraBin: paste kw_stores_post.fkp @87,-8' in plan
        else:
            assert 'paste '+old+'.fkp ' not in plan,old
        for _ in range(count):
            delta.update(e.name for e in actual.entities.values())
            delta.subtract(e.name for e in read_layout(old+'.fkp').entities.values())
    print('Matched',len(NEW),'active FK variants. Net material changes',dict(sorted((k,n)for k,n in delta.items()if n)))
    return delta

if __name__=='__main__':check()
