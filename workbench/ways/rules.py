"""The rules, as a formula. Figures from static.json (asked of the game); the way they combine is checked by combos.py."""
import json, os
R = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static.json'))); QS = ('normal', 'uncommon', 'rare', 'epic', 'legendary'); LV = dict(zip(QS, (0, 1, 2, 3, 5)))
B = R['beacon']; PROFILE = B['profile']; EFF = {q: B['eff'] + B['per'] * LV[q] for q in QS}; KEYS = ('speed', 'productivity', 'consumption', 'quality')
def effects(machine, mods, beacons):
    """The four bonuses of a machine. mods: [(module, quality)]; beacons: [(beacon quality, [(module, quality)])]. Every beacon counts for the falling-off,
    whatever its quality and whatever is in it."""
    e = dict.fromkeys(KEYS, 0.0); base = (R['machines'][machine].get('rc') or {}).get('base_effect') or {}
    for k, v in base.items(): e[k] = e.get(k, 0) + v
    for m, q in mods:
        for k, v in R['modules'][m][q].items(): e[k] = e.get(k, 0) + v
    f = PROFILE[len(beacons) - 1] if beacons else 0
    for bq, ms in beacons:
        for m, q in ms:
            for k, v in R['modules'][m][q].items(): e[k] = e.get(k, 0) + v * EFF[bq] * f
    al = R['machines'][machine].get('allowed') or {}
    return {'speed': max(-.8, e['speed']), 'consumption': max(-.8, e['consumption']), 'productivity': max(-.8, e['productivity']), 'quality': max(0, e['quality'])}
def speed(machine, q, e): return R['machines'][machine][q]['speed'] * (1 + e['speed'])
def power(machine, q, e): return R['machines'][machine][q]['usage'] * (1 + e['consumption']) + R['machines'][machine]['drain']
