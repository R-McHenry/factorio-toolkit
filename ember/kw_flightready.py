"""Split the existing FK launch mall into independently orderable placements.

Run python -B kw_flightready.py --build after rebuilding sb_mid_rocket_silo.
Without --build the script checks the four files and the campaign fragments.
No game is started.
"""
from collections import Counter, defaultdict
from dataclasses import replace
import json
from pathlib import Path
import re
import sys

from fk.api import Catalog, read_layout, write_layout
from fk.layout.text import dumps
from fk.planner import plan as parser


GROUPS = {
    'silo': ('midRocketSilo', {(352,108):'rocket-silo'}, 9),
    'starter': ('midStarter', {(304,108):'space-platform-foundation',
                               (310,108):'space-platform-starter-pack'}, 11),
    'pad': ('midLandingPad', {(316,108):'cargo-landing-pad'}, 6),
    'foundations': ('midFoundations', {(346,176):'space-platform-foundation',
                                       (352,176):'space-platform-foundation'}, 10),
}
OLD = '  midRocketSilo: paste sb_mid_rocket_silo.fkp @0,0 ghosts strict'
MARKER = '# Each steel chest takes one material.'
END = '# Automatic silo resupply'


def split():
    layout = read_layout('sb_mid_rocket_silo.fkp')
    assert not (layout.wires or layout.nets or layout.covers)
    groups = defaultdict(dict)
    for key,e in layout.entities.items():
        x,y = layout.xy(e)
        if y >= 170:
            section = 'foundations'
        elif x >= 349:
            section = 'silo'
        elif x >= 315:
            section = 'pad'
        else:
            section = 'starter'
        groups[section][key] = e
    assert groups.keys() == GROUPS.keys()
    answer = {}
    for section,(_,machines,count) in GROUPS.items():
        cells = groups[section]
        assert len(cells) == count, section
        assert {layout.xy(e):dict(e.attrs)['recipe'] for e in cells.values()
                if e.name=='assembling-machine-2'} == machines
        name = 'kw_flightready_' + section
        answer[name] = replace(layout, name=name, entities=cells)
    return answer


def stamps():
    return ''.join(f'  {label}: paste kw_flightready_{section}.fkp @0,0 ghosts strict\n'
                   for section,(label,_,_) in GROUPS.items())


def integrated(text):
    """Preview the two literal substitutions in either launch plan."""
    if OLD in text:
        assert text.count(OLD)==1
        text = text.replace(OLD+'\n',stamps())
    start = text.index(MARKER if MARKER in text else '# The four feed bins')
    end = text.index(END,start)
    text = text[:start]+Path('kw_flightready.plan').read_text()+text[end:]
    return text


def check(build=False):
    original = read_layout('sb_mid_rocket_silo.fkp')
    actual = {}
    origins = {}
    for name,layout in split().items():
        path = Path(name+'.fkp')
        if build:
            write_layout(layout,str(path))
        assert path.read_text()==dumps(layout), name
        saved = read_layout(str(path))
        for key,e in saved.entities.items():
            assert key not in actual and saved.xy(e) not in origins, key
            actual[key] = (saved.xy(e),e.name,saved.dir(e),dict(e.attrs))
            origins[saved.xy(e)] = name
        print(name,len(saved.entities))
    assert actual == {key:(original.xy(e),e.name,original.dir(e),dict(e.attrs))
                      for key,e in original.entities.items()}
    assert Path('kw_flightready_stamps.plan').read_text()==stamps()
    deliveries = Path('kw_flightready.plan').read_text()
    assert deliveries.startswith(MARKER)
    for file in ('kilnway.plan','kilnway-open.plan'):
        plan = integrated(Path(file).read_text())
        parsed = parser.parse(plan)
        parser.check(parsed)
        parser.check_names(parsed)
        assert OLD not in plan
        for order in stamps().splitlines():
            assert plan.count(order)==1, (file,order)
        assert deliveries in plan
        assert 'when built dockBins' not in plan
        print(file,'launch orders and labels checked')
    # One charge per destination before the first silo. Steel chests accept
    # several stacks. Each ghost receives a single material.
    catalog=Catalog.load()
    docks=read_layout('kw_flightpath_docks.fkp')
    supplies={docks.xy(e) for e in docks.entities.values() if e.name=='steel-chest'}
    orders=re.findall(r'carry ([\w-]+) (\d+) in @(\d+),(\d+)',deliveries)
    first=deliveries[:deliveries.index('when made rocket-silo >= 1')]
    def bill(text,targets):
        loads = Counter()
        for name,n,x,y in re.findall(r'carry ([\w-]+) (\d+) in @(\d+),(\d+)',text):
            if (int(x),int(y)) in targets:
                loads[name] += int(n)
        return loads
    supplied = {p:set() for p in supplies}
    for material,_,x,y in orders:
        p = int(x),int(y)
        if p in supplies:
            supplied[p].add(material)
    assert len(supplies)==4 and all(len(items)==1 for items in supplied.values())
    def recipe(item):
        return {i['name']:i['amount'] for i in catalog.recipe(item)['ingredients']}
    for item,n in recipe('rocket-silo').items():
        if item in ('steel-plate','concrete'):
            continue
        assert bill(first,supplies)[item]==n, item
        assert bill(deliveries,supplies)[item]==2*n, item
    for machine,p in [('space-platform-starter-pack',(310,108)),('cargo-landing-pad',(316,108))]:
        required = recipe(machine)
        explicit = {k:n for k,n in required.items() if k not in ('steel-plate','concrete')}
        assert bill(deliveries,{p})==explicit,(machine,bill(deliveries,{p}),explicit)
    # Local foundation transfer lies inside the starter group. Cargo landing
    # and the far foundation benches can be missing during the first launch.
    assert len({origins[p] for p in [(304,108),(307,108),(308,108),(310,108)]})==1
    assert origins[310,108] != origins[316,108] != origins[352,108]
    assert 'when built midFoundations' not in deliveries
    assert 'when built midStarter and research rocket-silo' in deliveries
    assert 'when built midLandingPad and research rocket-silo' in deliveries
    # The two lanes run west. A gap one tile beyond the only pickup keeps
    # every processor and electric engine in range instead of storing them
    # in the downstream belt. Restore the belt after the second silo.
    hall=read_layout('sb_midhall.fkp')
    row={hall.xy(e):(e.name,hall.dir(e) or 0) for e in hall.entities.values()}
    for x in range(303,357):
        assert row[x,104]==('transport-belt',12),x
    assert row[356,103]==('transport-belt',8)
    assert row[356,105]==('transport-belt',0)
    pick=next(e for e in original.entities.values() if original.xy(e)==(351,106))
    assert pick.name=='long-handed-inserter' and not original.dir(pick)
    assert 'siloStop: decon 350,104,350,104' in first
    assert first.index('when built siloStop') < first.index('carry processing-unit 200')
    assert 'when made rocket-silo >= 2\n  paste transport-belt @350,104 W' in deliveries
    for item,location,count in [('cargo-bay',(322,108),4),('asteroid-collector',(328,108),3),
                                ('crusher',(334,108),3),('thruster',(340,108),1)]:
        for material,amount in recipe(item).items():
            if material in ('processing-unit','electric-engine-unit'):
                assert bill(deliveries,{location})[material] == count*amount, (location,item,material)
    print('All 36 entities, two silo charges, belt stop and independent flight bills verified.')


if __name__=='__main__':
    check('--build' in sys.argv)
