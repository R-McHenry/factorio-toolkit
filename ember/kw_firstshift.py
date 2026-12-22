"""Prioritize copper and both handoffs at the starter's second inserter press.

Use the native FK stamp hierarchy so each edit to either source follows its
pieces into the campaign. Run with --build to regenerate the three stamps.
"""
from collections import Counter
from dataclasses import replace
from pathlib import Path
import sys

from fk.api import Catalog, place_into, read_layout, read_reading, write_layout
from fk.geom.transform import Node
from fk.layout.record import Layout, InstRec
from fk.layout.text import dumps

FIRST = 'kw_firstshift'
CUTS = (
    ('sideLanes', 'kw_sprint_bypass', 'kw_sprint_north', lambda q: q[0] < -30),
    ('foundryArms', 'kw_foundryarms_link', 'kw_foundryarms_bench',
     lambda q: q in {(-9,43), (-10,43)}),
)


def signatures(layout):
    return Counter((layout.xy(e),layout.dir(e) or 0,e.name,repr(sorted(e.attrs)))
                   for e in layout.entities.values())


def partition(build=False):
    cat = Catalog.load()
    group = Layout(FIRST, Node(FIRST),
                   insts={tag:InstRec(tag,'module',0,0,0) for tag,*_ in CUTS})
    before = Counter()
    pieces = {}
    for tag,old,new,choose in CUTS:
        original = read_layout(old+'.fkp')
        before.update(signatures(original))
        early = {k:e for k,e in original.entities.items() if choose(original.xy(e))}
        assert not any(w.a in early or w.b in early for w in original.wires)
        group = place_into(group, replace(original,entities=early,wires=()),0,0,prefix=tag)
        pieces[new] = replace(original,name=new,
                              entities={k:e for k,e in original.entities.items() if k not in early})
    pieces[FIRST] = group
    start = read_reading('history90_layout.json').layout
    old_cells = {q for e in start.entities.values() for q in start.cells(cat,e)}
    press = read_layout('kw_portworks.fkp')
    for site in (group,press):
        assert not old_cells.intersection(q for e in site.entities.values() for q in site.cells(cat,e))
    assert Counter(e.name for e in group.entities.values()) == {
        'transport-belt':16, 'long-handed-inserter':2, 'underground-belt':2}
    actual = Counter()
    for name,draft in pieces.items():
        path = name+'.fkp'
        if build:
            write_layout(draft,path,catalog=cat)
        site = read_layout(path)
        assert Counter(dumps(site).splitlines())==Counter(dumps(draft).splitlines()),path
        actual.update(signatures(site))
    assert actual == before, (before-actual,actual-before)
    print('First shift verified. 20 priority placements, 30 remaining. All orientations, filters and wiring preserved.')


def orders(expect,plan):
    """Substitute the exact split into the district verifier's reference list."""
    partition()
    assert '[\n  firstShift: paste kw_firstshift.fkp @0,0 ghosts strict\n]' in plan
    expect['firstShift: paste kw_firstshift.fkp @0,0 ghosts strict'] += 1
    for tag,old,new,_ in CUTS:
        original = f'{tag}: paste {old}.fkp @0,0 ghosts strict'
        assert expect.pop(original)==1
        expect[original.replace(old,new)] += 1


if __name__=='__main__':
    partition('--build' in sys.argv)
