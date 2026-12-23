"""Audit construction, research and defense from recorded branch plays.

Use python -B kw_advancement.py with optional record names. No live game needed.
"""
from collections import Counter
import json
import sys

from kw_window import read, record, structures

RUNS = 'inlet326a campus340a basin361a exchange380a casting400a copper420a lake442b ascent460c'.split()
PRODUCTS = ('production-science-pack utility-science-pack chemical-science-pack '
            'processing-unit low-density-structure rocket-fuel concrete '
            'space-platform-foundation space-platform-starter-pack rocket-silo rocket-part cargo-landing-pad').split()


def report(name):
    snapshots = read(name)
    a, b = snapshots[min(snapshots)], snapshots[max(snapshots)]
    latest = None
    platform = None
    saved = []
    waves = Counter()
    faults = Counter()
    with record(name, '.jsonl').open(encoding='utf8') as inp:
        for line in inp:
            if 'changed' not in line:
                continue
            event = json.loads(line)
            if event.get('row') != 'action':
                continue
            action = event['words']
            result = event.get('changed') or {}
            for fault in result.get('findings', []):
                faults[fault['code']] += 1
            if action.startswith('save ') and event.get('done'):
                saved.append(action.split()[-1])
            if any(tool in action for tool in ('kw_threat.lua', 'kw_assault.lua', 'platform.lua')):
                for item in result.get('lines', []):
                    if not item.startswith('{'):
                        continue
                    q = json.loads(item)
                    if q.get('platform', {}).get('surface'):
                        platform = q['platform']
                    if 'nests' in q:
                        latest = q
                    if q.get('volley'):
                        waves[q['sector']] += q['volley']
    built = b['stands']
    production = Counter(b['made']) - Counter(a['made'])
    lost = Counter(b['alerts']['lost']) - Counter(a['alerts']['lost'])
    print(name, round(max(snapshots) / 3600, 2), 'minutes', saved)
    print('Structures', structures(b) - built.get('land-mine', 0),
          'mines', built.get('land-mine', 0), 'ports', built.get('roboport', 0),
          'construction', sum(b['robots']), 'logistic', sum(b['logistic']))
    print('Research', b['research'][:2], 'jobs', b['ghosts'])
    print('Made', {k: production[k] for k in PRODUCTS if production[k]})
    print('Losses', dict(lost), 'assault orders', dict(waves), 'findings', dict(faults))
    if platform:
        print('Orbit', {k: platform.get(k) for k in ('name','surface','at','weight','hub_stock')})
    if latest:
        print('Survey time', round(latest['tick']/3600, 2), 'minutes. Window [-380..570, -218..265]')
        for kind in ['nests', 'worms']:
            inside = [(x,y) for x,y,_ in latest[kind] if -380<=x<=570 and -218<=y<=265]
            print('Survey', kind, inside)


if __name__ == '__main__':
    for item in sys.argv[1:] or RUNS:
        report(item if item.startswith('kw_') else 'kw_' + item)
