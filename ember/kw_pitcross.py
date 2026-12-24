"""Move the west coal supply to its own belt as soon as ore goes underground."""
from dataclasses import replace
from pathlib import Path
import sys

from fk.api import Catalog, force, read_reading, read_layout, write_layout
from kw_nets_test import compiled, interrupt
from kw_firstshift import signatures


def crossing(build=False):
    force(research='none')
    cat=Catalog.load()
    d,t,l=compiled('pitcross')
    interrupt(d,t,l,[(-1,70),(-1,68),(-1,69),(-2,69),(-13,69),(-14,70)])
    def part(name):
        return l.with_entities(remove=[k for k in l.entities if not k.startswith('crossing/'+name+'/')])
    assert signatures(part('tunnel'))==signatures(read_layout('kw_pressore_cross.fkp'))
    seed=read_reading('history90_layout.json').layout
    assert not signatures(part('approach'))-signatures(seed)
    name='kw_pitcross'
    patch=replace(part('coal'),name=name)
    assert len(patch.entities)==2
    if build:write_layout(patch,name+'.fkp',catalog=cat)
    assert signatures(patch)==signatures(read_layout(name+'.fkp'))
    print('Separate coal and ore paths through the starter crossing. Two replacements, six cuts.')
    return l


if __name__=='__main__':crossing('--build' in sys.argv)
