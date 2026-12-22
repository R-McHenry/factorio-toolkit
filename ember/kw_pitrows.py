"""Give the spider a single continuous ore line before opening the other ten drills.

The surveyed pit stays the reference. Generate two FK modules with separate
ore nets, the first carrying the entire pole grid for both mining rows.
"""
from collections import Counter
from pathlib import Path
import sys
from fk.api import Catalog,read_layout
from kw_westbelts import compile_site

PIT='kw_westmill_pit'
LOW='kw_pit_south'
HIGH='kw_pit_north'


def split():
    lines={LOW:[],HIGH:[]}
    pads={LOW:[],HIGH:[]}
    for line in Path(PIT+'.ent').read_text().splitlines():
        if not line:continue
        kind,pos,*_=line.split()
        x,y=map(int,pos.split(','))
        if kind=='electric-mining-drill':
            f=LOW if y>=82 else HIGH
            pads[f].append((x,y))
        elif kind=='small-electric-pole':f=LOW
        else:
            assert kind=='transport-belt'
            f=LOW if y>=77 or (x>=-138 and y>=60) else HIGH
        lines[f].append(line)
    for f,y in ((LOW,60),(HIGH,58)):
        assert len(pads[f])==10
        literal='\n'.join(lines[f])+'\n'
        code=[f'module OreRow box (-160,58) (-117,88) {{',
              f'  row = Literal<file="{f}.ent"> @(0,0)']
        code.extend(f'  port drill{i}: out iron-ore @cells ({x},{j})'
                    for i,(x,j) in enumerate(pads[f]))
        code.extend([f'  port mill: out iron-ore @(-117,{y},e)',
                     '  net ore: '+', '.join(f'drill{i}' for i in range(10))+' -> mill',
                     '}', 'pit = OreRow @(0,0)'])
        yield f,literal,'\n'.join(code)+'\n'


def verify(save=False):
    cat=Catalog.load()
    def parts(l):
        return Counter((l.xy(e),l.dir(e) or 0,e.name,e.attrs) for e in l.entities.values())
    def ties(l):
        return Counter((w.colour,tuple(sorted((l.xy(l.entities[w.a]),l.xy(l.entities[w.b]))))) for w in l.wires)
    base=read_layout(PIT+'.fkp')
    all_parts=Counter()
    all_ties=Counter()
    for f,literal,code in split():
        for ext,body in [('.ent',literal),('.fk',code)]:
            path=Path(f+ext)
            if save:path.write_text(body,encoding='utf8')
            assert path.read_text()==body
        l=compile_site(cat,save,f)
        all_parts.update(parts(l))
        all_ties.update(ties(l))
        print(f,dict(Counter(e.name for e in l.entities.values())))
    assert parts(base)==all_parts and ties(base)==all_ties
    print('All',sum(all_parts.values()),'sites and',sum(all_ties.values()),'electrical links retained.')


if __name__=='__main__':verify('--build' in sys.argv)
