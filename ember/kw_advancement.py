"""Audit construction, research and defense from recorded branch plays.

Use python -B kw_advancement.py with optional record names. Use --oil to compare the two oil field defenses at matching times. Use --south to compare the two coal defenses. Use --flight to check the orbital saves and the defense since the collector delivery.
Use --home to check the full route through the western outposts. Use --coal to compare western coal defenses on the courier runs.
Use --crossings for the two outbound runs. Use --courier with the branch records
after shield709b for a round trip, including save and outcome checks.
No live game needed.
"""
from collections import Counter
import json
import sys

from kw_window import read, record, structures

RUNS = 'inlet326a campus340a basin361a exchange380a casting400a copper420a lake442b ascent460c freight475a deck485a rim497a oilguard522c triplet525a white539a lab550a wing559a jets572a return578a guns593a escort605a discovery621a chests641a refit657a south673b ice691a shield709b passage715b'.split()
PRODUCTS = ('production-science-pack utility-science-pack chemical-science-pack '
            'processing-unit low-density-structure rocket-fuel concrete '
            'space-platform-foundation space-platform-starter-pack rocket-silo rocket-part cargo-landing-pad '
            'asteroid-collector crusher uranium-fuel-cell advanced-circuit plastic-bar space-science-pack piercing-rounds-magazine '
            'thruster requester-chest buffer-chest active-provider-chest').split()


def report(name):
    snapshots = read(name)
    a, b = snapshots[min(snapshots)], snapshots[max(snapshots)]
    latest = None
    platform = None
    deck = None
    white = []
    guns = None
    pad = None
    foundation = None
    propulsion = None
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
            if any(tool in action for tool in (
                    'kw_threat.lua', 'kw_assault.lua', 'kw_whitefloor.lua',
                    'kw_armament.lua', 'kw_flightboard.lua', 'kw_ballast.lua', 'kw_cargo.lua', 'platform.lua')):
                for item in result.get('lines', []):
                    if not item.startswith('{'):
                        continue
                    q = json.loads(item)
                    if 'kw_cargo.lua depart' in action:
                        propulsion = q
                    if 'kw_armament.lua' in action and 'guns' in q:
                        guns = q
                    if 'kw_ballast.lua' in action and 'stock' in q:
                        pad = q
                    if 'kw_flightboard.lua' in action and 'needs' in q:
                        foundation = q['needs'].get('space-platform-foundation', 0)
                    if 'machines' in q and 'kw_whitefloor.lua' in action:
                        # products_finished is completed crafts. The orbital recipe
                        # makes five packs, with no productivity in this build.
                        white.append((q['tick'], 5 * q['machines'].get('space-science-pack', 0)))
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
    made = dict(b['made'])
    retired = RUNS[RUNS.index('refit657a') + 1:] + [
        'tanker673a', 'burn709a', 'cross714a', 'supply729a', 'cargo750a', 'courier772a', 'west772b', 'haven779a', 'headland787a', 'steam793a', 'berth801a',
    ]
    if not white and name.removeprefix('kw_') in retired:
        # The machines were recovered at refit. Use the scan just before
        # deconstruction as the lifetime output of the retired deck.
        with record('kw_refit657a', '.jsonl').open(encoding='utf8') as history:
            for line in history:
                if 'kw_whitefloor.lua' in line and 'changed' in line:
                    for t in (json.loads(line).get('changed') or {}).get('lines', []):
                        if t.startswith('{'):
                            q = json.loads(t)
                            white = [(q['tick'], 5 * q['machines']['space-science-pack'])]
    if white:
        # The planet's production counters omit the platform. Observe the
        # same four assemblers throughout the life of the science line.
        made['space-science-pack'] = white[-1][1]
        print('Orbital pack scans (minutes and total)',
              [(round(tick / 3600, 2), total) for tick, total in dict.fromkeys((white[0], white[-1]))])
    print('Packs made and consumed to date',
          {k: (made.get(k, 0), b['used'].get(k, 0)) for k in packs})
    grid = [p['power']['0']['met'] for p in snapshots.values() if '0' in p.get('power', {})]
    if grid:
        print('Grid met at last sample and minimum', *(round(q * 100, 1) for q in (grid[-1], min(grid))))
    print('Made on Nauvis', {k: production[k] for k in PRODUCTS if production[k]})
    print('Losses', dict(lost), 'assault orders', dict(waves), 'findings', dict(faults))
    if platform:
        print('Orbit', {k: platform.get(k) for k in ('name','surface','at','weight','hub_stock')})
    if propulsion:
        print('Departure check', propulsion)
    if guns:
        print('Guns, loaded guns, magazines in guns, reserve',
              *(guns[k] for k in ('guns', 'armed', 'inGuns', 'reserve')))
    if pad:
        print('Free hub slots', pad['free'], 'of', pad['slots'],
              'free landing pad slots', pad.get('padFree', 'unmeasured'))
    if foundation is not None:
        print('Outstanding tiles', foundation)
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


def defense_comparison(open_run, guarded_run):
    """Same start and interval. Enemy routes can diverge after building."""
    exposed, guarded = (read(name) for name in (open_run, guarded_run))
    start, end = min(guarded), max(guarded)
    assert (start, end) == (min(exposed), max(exposed))
    assert exposed[start]['alerts']['lost'] == guarded[start]['alerts']['lost']
    print('Time in minutes', start / 3600, 'to', end / 3600)
    for name, data in (('Open', exposed), ('Relays', guarded)):
        a, b = data[start], data[end]
        losses = Counter(b['alerts']['lost']) - Counter(a['alerts']['lost'])
        mines = losses.pop('land-mine', 0)
        kills = Counter(b['alerts']['kills']) - Counter(a['alerts']['kills'])
        print(name, 'mines lost', mines, 'other losses', sum(losses.values()),
              'bots lost', losses['construction-robot'], 'ports at end', b['stands']['roboport'],
              'enemies killed', sum(v for k, v in kills.items() if k.endswith(('-biter', '-spitter'))))
        print(dict(losses))


def crossings():
    """Use the hub and turret inventories separately and report automatic rebuild jobs."""
    for prior, journey in [('burn709a', 'cross714a'), ('shield709b', 'passage715b')]:
        dispatch = None
        arrival = None
        max_speed = 0
        armed = platform = request = None
        for tag in (prior, journey):
            with record('kw_' + tag, '.jsonl').open(encoding='utf8') as rows:
                for line in rows:
                    if 'changed' not in line:
                        continue
                    event = json.loads(line)
                    if not event.get('words', '').startswith('game --file '):
                        continue
                    for text in (event.get('changed') or {}).get('lines', []):
                        if not text.startswith('{'):
                            continue
                        v = json.loads(text)
                        if v.get('scheduled'):
                            dispatch = event['done']
                            print('Departure', prior, round(dispatch/3600, 2), 'minutes',
                                  v['ammo'], 'magazines in reserve, propellants',
                                  int(v['reserve']), int(v['oxygen']))
                        if 'kw_fueltrim.lua' in event['words']:
                            max_speed = max(max_speed, v.get('speed', 0))
                            if v.get('at') == 'vulcanus' and arrival is None:
                                arrival = v['tick']
                        if 'inGuns' in v:
                            armed = v
                        if 'platform' in v:
                            platform = v['platform']
                        if 'kw_flightboard.lua' in event['words']:
                            request = v
        print(journey, 'first observed at Vulcanus (minutes)', arrival and round(arrival/3600, 2),
              'last location', platform.get('at'), 'peak sampled km/s', round(60*max_speed, 1))
        print('Loaded guns, magazines in guns, reserve, repair packs',
              armed['armed'], armed['inGuns'], armed['reserve'], platform['hub_stock'].get('repair-pack', 0))
        print('Unfilled orders', request['needs'])


def courier(tags):
    """Report in-game actions and exact orbit samples. All travel uses normal schedules."""
    from zipfile import ZipFile
    start = read('kw_shield709b')
    expected = max(start) - 300
    first = None
    seen_outbound = seen_return = False
    previous = None
    for tag in tags:
        name = 'kw_' + tag
        save = 'kilnway_' + tag
        path = record(name, '.jsonl')
        data = read(name)
        assert min(data) == expected, (min(data), expected)
        if first is None:
            first = data[min(data)]
        expected = max(data) - 300
        with ZipFile(path.parents[1] / 'planner' / 'write' / 'saves' / (save + '.zip')) as z:
            assert z.testzip() is None, save
        saved = False
        with path.open(encoding='utf8') as rows:
            for line in rows:
                if 'changed' not in line and 'save ' + save not in line:
                    continue
                event = json.loads(line)
                if event.get('row') != 'action':
                    continue
                action = event['words']
                if action == 'save ' + save:
                    saved = event.get('done') == expected
                if not action.startswith('game --file '):
                    continue
                for text in (event.get('changed') or {}).get('lines', []):
                    if not text.startswith('{'):
                        continue
                    q = json.loads(text)
                    if 'kw_fueltrim.lua' in action and previous != q['at']:
                        previous = q['at']
                        print(round(q['tick']/3600, 2), previous, q['fuel'], q['oxygen'])
                    if q.get('scheduled') or q.get('homebound'):
                        if q.get('scheduled'):
                            assert not seen_outbound
                            seen_outbound = True
                        if q.get('homebound'):
                            assert seen_outbound and not seen_return
                            seen_return = True
                        print(round(event['done']/3600, 2), 'to Nauvis' if q.get('homebound')
                              else 'to Vulcanus', q['ammo'], 'magazines in reserve')
                    if 'inGuns' in q:
                        armed = q
                    if 'platform' in q:
                        platform = q['platform']
                    if 'kw_flightboard.lua' in action:
                        jobs = q['needs']
        assert saved, save
        last = data[max(data)]
        print(tag, platform.get('at'), 'loaded', armed['armed'], 'in guns', armed['inGuns'],
              'reserve', armed['reserve'], 'outstanding orders', jobs)
    print('Losses', dict(Counter(last['alerts']['lost']) - Counter(first['alerts']['lost'])))
    print('Round trip verified', seen_outbound and seen_return and previous == 'nauvis'
          and platform.get('at') == 'nauvis')


def flight():
    """Check save times, zip integrity and actual turret loads across this leg."""
    from zipfile import ZipFile

    first = None
    packs = 0  # The last orbital counter survives dismantling the line.
    print('Minutes | White made/used | Guns loaded/installed | Reserve | Tech and progress | Save')
    for tag in RUNS[RUNS.index('white539a'):]:
        name = 'kw_' + tag
        data = read(name)
        if first is None:
            first = data[min(data)]
        end = data[max(data)]
        path = record(name, '.jsonl')
        save = 'kilnway_' + tag
        with ZipFile(path.parents[1] / 'planner' / 'write' / 'saves' / (save + '.zip')) as z:
            assert z.testzip() is None, save
        armed = {}
        tick = None
        with path.open(encoding='utf8') as inp:
            for line in inp:
                if not any(w in line for w in ('kw_whitefloor.lua', 'kw_armament.lua', 'save ' + save)):
                    continue
                event = json.loads(line)
                if event.get('row') != 'action':
                    continue
                if event.get('words') == 'save ' + save and event.get('done'):
                    tick = event['done']
                for t in (event.get('changed') or {}).get('lines', []):
                    if not t.startswith('{'):
                        continue
                    q = json.loads(t)
                    if 'machines' in q:
                        packs = 5 * q['machines'].get('space-science-pack', 0)
                    if 'inGuns' in q:
                        armed = q
        assert tick == max(data) - 300, (save, tick, max(data))
        spent = end['used'].get('space-science-pack', 0)
        assert packs >= spent, (save, packs, spent)
        guns = f"{armed['armed']}/{armed['guns']}" if armed else 'unmeasured'
        tech, pct = end['research'][:2]
        print(f"{max(data)//3600:>7} | {packs:>5}/{spent:<5} | {guns:>21} | "
              f"{armed.get('reserve', '-'):>7} | {tech} {pct:.1%} | {save}")
    for kind in ('lost', 'kills'):
        delta = Counter(end['alerts'][kind]) - Counter(first['alerts'][kind])
        print(kind, dict(delta))
        if kind == 'kills':
            print('Biters and spitters', sum(v for k, v in delta.items()
                                            if k.endswith(('-biter', '-spitter'))))
    changes = Counter(end['made']) - Counter(first['made'])
    print('Nauvis production', {k: changes[k] for k in PRODUCTS if changes[k]})


if __name__ == '__main__':
    if sys.argv[1:] == ['--home']:
        courier(['supply729a', 'cargo750a', 'west772b', 'haven779a', 'headland787a', 'steam793a', 'berth801a'])
        report('kw_berth801a')
        raise SystemExit
    if sys.argv[1:] == ['--haven']:
        courier(['supply729a', 'cargo750a', 'west772b', 'haven779a'])
        report('kw_haven779a')
        raise SystemExit
    if sys.argv[1:2] == ['--courier']:
        courier(sys.argv[2:] or ['supply729a', 'cargo750a', 'courier772a'])
        raise SystemExit
    if sys.argv[1:] == ['--crossings']:
        crossings()
        raise SystemExit
    if sys.argv[1:] == ['--south']:
        defense_comparison('kw_tanker673a', 'kw_south673b')
        raise SystemExit
    if sys.argv[1:] == ['--coal']:
        defense_comparison('kw_courier772a', 'kw_west772b')
        raise SystemExit
    if sys.argv[1:] == ['--flight']:
        flight()
        raise SystemExit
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
