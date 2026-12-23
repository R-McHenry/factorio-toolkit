"""Audit construction, research and defense from recorded branch plays.

Use python -B kw_advancement.py with optional record names. Use --oil to compare the two oil field defenses at matching times. No live game needed.
"""
from collections import Counter
import json
import sys

from kw_window import read, record, structures

RUNS = 'inlet326a campus340a basin361a exchange380a casting400a copper420a lake442b ascent460c freight475a deck485a rim497a oilguard522c triplet525a'.split()
PRODUCTS = ('production-science-pack utility-science-pack chemical-science-pack '
            'processing-unit low-density-structure rocket-fuel concrete '
            'space-platform-foundation space-platform-starter-pack rocket-silo rocket-part cargo-landing-pad '
            'asteroid-collector crusher uranium-fuel-cell advanced-circuit plastic-bar space-science-pack').split()


def report(name):
    snapshots = read(name)
    a, b = snapshots[min(snapshots)], snapshots[max(snapshots)]
    latest = None
    platform = None
    deck = None
    saved = []
    waves = Counter()
    faults = Counter()
    with record(name, '.jsonl').open(encoding='utf8') as inp:
        for line in inp:
            if '"seen"' in line and ' on platform-' in line:
                view = json.loads(line)
                if view.get('row') == 'view' and ' on platform-' in view.get('words', ''):
                    deck = view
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
    packs = ('production-science-pack', 'utility-science-pack', 'space-science-pack')
    print('Packs made and consumed to date',
          {k: (b['made'].get(k, 0), b['used'].get(k, 0)) for k in packs})
    grid = [p['power']['0']['met'] for p in snapshots.values() if '0' in p.get('power', {})]
    if grid:
        print('Grid met at last sample and minimum', *(round(q * 100, 1) for q in (grid[-1], min(grid))))
    print('Made', {k: production[k] for k in PRODUCTS if production[k]})
    print('Losses', dict(lost), 'assault orders', dict(waves), 'findings', dict(faults))
    if platform:
        print('Orbit', {k: platform.get(k) for k in ('name','surface','at','weight','hub_stock')})
    if deck:
        present, waiting = Counter(), Counter()
        for key, site in deck['result']['seen'].items():
            kind = key.rsplit(',', 1)[-1].split('#')[0]
            group = waiting if site['state'] == 'ghost' else present
            group[kind] += 1
        print('Orbital view', round(deck['tick']/3600, 2), dict(present), 'pending', dict(waiting))
    if latest:
        print('Survey time', round(latest['tick']/3600, 2), 'minutes. Window [-380..570, -218..265]')
        print('Enemy groups (x, y, state, count)', latest.get('groups', []))
        for kind in ['nests', 'worms']:
            inside = [(x,y) for x,y,_ in latest[kind] if -380<=x<=570 and -218<=y<=265]
            print('Survey', kind, inside)

    return a, b


def oil_comparison():
    """Compare cumulative counters across the same time window on both branches."""
    exposed = {**read('kw_mount513b'), **read('kw_catch522a')}
    guarded = read('kw_oilguard522c')
    start, end = min(guarded), max(guarded)
    if start != min(exposed) or end > max(exposed):
        raise ValueError('The selected records do not share a starting point and observation window')
    if guarded[start]['alerts']['lost'] != exposed[start]['alerts']['lost']:
        raise ValueError('The branches have different initial loss counters')
    print('Minutes', round(start / 3600, 2), 'to', round(end / 3600, 2))
    print('Branch       Active   Spare  Lost mines   Other losses   Rocket parts made')
    for label, records in [('Exposed', exposed), ('Guarded', guarded)]:
        first, last = records[start], records[end]
        losses = Counter(last['alerts']['lost']) - Counter(first['alerts']['lost'])
        mines = losses.pop('land-mine', 0)
        parts = last['made']['rocket-part'] - first['made']['rocket-part']
        print(f"{label:<11} {last['stands']['land-mine']:7} {last['stock']['land-mine']:7}"
              f" {mines:11} {sum(losses.values()):14} {parts:19}")
        if losses:
            print(dict(losses))


if __name__ == '__main__':
    if sys.argv[1:] == ['--oil']:
        oil_comparison()
        raise SystemExit
    launch = None
    for item in sys.argv[1:] or RUNS:
        start, end = report(item if item.startswith('kw_') else 'kw_' + item)
        if not sys.argv[1:] and item == 'ascent460c':
            launch = start
    if launch:
        # Named saves precede final samples by five seconds. Use the two
        # endpoints, since back-to-back records share that small interval.
        losses = Counter(end['alerts']['lost']) - Counter(launch['alerts']['lost'])
        kills = Counter(end['alerts']['kills']) - Counter(launch['alerts']['kills'])
        print('From the lake save to the last sample', dict(losses), 'lost,',
              sum(v for k, v in kills.items() if k.endswith(('-biter', '-spitter'))),
              'biters and spitters killed')
