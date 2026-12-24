"""What can be made, by what, and with which modules and beacons: read from a dump of the game's data. Used by lp.py.

A *way* is one machine running one recipe with one fill of modules and one layout of beacons. World.way() gives its flows a second and what it holds.
Pseudo-items that cannot be stored: `elec`, `heat` (MJ), `hand` (items a second moved by inserters beyond the machine's own), `carry` (item tiles)."""
import functools, json, math, os, sys
import numpy as np
W = '/home/user/work/'; DUMP = {'base': W + 'overhaul/van/write/script-output/data-raw-dump.json', 'sa': W + 'timeplan/sa/write/script-output/data-raw-dump.json'}
L = lambda v: v if isinstance(v, list) else list(v.values()) if isinstance(v, dict) else []
def watts(s): return float(s[:-2]) * {'k': 1e3, 'M': 1e6, 'G': 1e9}[s[-2]] if s[-2] in 'kMG' else float(s[:-1])
FLOWS = ('elec', 'heat', 'hand', 'carry'); FUEL = {'coal': 4., 'wood': 2., 'solid-fuel': 12.}
#: what goes down with a machine: one inserter for each input or output it does not handle itself, belts shared by two rows (as timeplan's `lean`)
LEAN = {'burner-mining-drill': {'transport-belt': 1, 'inserter': 1}, 'electric-mining-drill': {'transport-belt': 1.5, 'small-electric-pole': .5}, 'stone-furnace': {'inserter': 2, 'transport-belt': 2, 'small-electric-pole': .33},
        'steel-furnace': {'inserter': 2, 'transport-belt': 2, 'small-electric-pole': .33}, 'electric-furnace': {'inserter': 2, 'transport-belt': 3, 'small-electric-pole': .5}, 'assembling-machine-1': {'inserter': 2, 'transport-belt': 3, 'small-electric-pole': .5},
        'assembling-machine-2': {'inserter': 2, 'transport-belt': 3, 'small-electric-pole': .5}, 'assembling-machine-3': {'inserter': 2, 'transport-belt': 3, 'small-electric-pole': .5}, 'chemical-plant': {'inserter': 2, 'transport-belt': 3, 'pipe': 2, 'small-electric-pole': .5},
        'oil-refinery': {'pipe': 10, 'small-electric-pole': .5}, 'pumpjack': {'pipe': 10, 'small-electric-pole': 1}, 'lab': {'inserter': 1, 'transport-belt': 1.5, 'small-electric-pole': .33}, 'steam-engine': {'boiler': .5, 'offshore-pump': .05, 'inserter': .5, 'transport-belt': .75},
        'centrifuge': {'inserter': 2, 'transport-belt': 3, 'small-electric-pole': .5}, 'solar-panel': {'accumulator': .84, 'small-electric-pole': .3}, 'beacon': {'small-electric-pole': .5}, 'rocket-silo': {'inserter': 3, 'transport-belt': 9, 'small-electric-pole': 1},
        'nuclear-reactor': {'heat-exchanger': 4, 'steam-turbine': 6.9, 'heat-pipe': 12, 'offshore-pump': .4, 'pipe': 12, 'inserter': 2}, 'boiler': {'pipe': 1, 'inserter': 1}}
ITEM = {'hand-fed drill': 'burner-mining-drill', 'hand-fed furnace': 'stone-furnace'}          # fed and emptied by the player
SIZE = {'oil-refinery': 5, 'rocket-silo': 9, 'electric-mining-drill': 3, 'foundry': 5, 'electromagnetic-plant': 4, 'cryogenic-plant': 5, 'recycler': 3, 'big-mining-drill': 5}
class World:
    def __init__(self, goal, game='base', modules=True, beacons=True, am3=True, ban=(), extras=(), oil=20.0, recipes_out=()):
        D = json.load(open(DUMP[game])); self.D = D; T = D['technology']; self.goal = goal; self.game = game; self.oil = oil
        lay = json.load(open(W + 'ways/layouts.json')); self.lay = lay; b = D['beacon']['beacon']; self.beacon = b; ban = set(ban)
        kinds = {}
        def add(n, speed, W_, burn, cats, slots=0, allow=(), base=0.): kinds[n] = dict(speed=speed, W=W_, burn=burn, cats=set(cats), slots=slots, allow=set(allow), base=base, w=SIZE.get(n, 3), put=dict(LEAN.get(n, {'inserter': 2, 'transport-belt': 3, 'small-electric-pole': .5})))
        for c in ('assembling-machine', 'furnace', 'rocket-silo'):
            for n, m in D[c].items():
                if m.get('hidden') or n not in D['item'] or n in ('biochamber', 'crusher', 'captive-biter-spawner'): continue
                u = watts(m['energy_usage']); el = m['energy_source']['type'] == 'electric'; u = 3.99e6 if n == 'rocket-silo' else u * 31 / 30 if el else u
                add(n, m['crafting_speed'], u if el else 0, 0 if el else u, m['crafting_categories'], m.get('module_slots') or 0, m.get('allowed_effects') or (), ((m.get('effect_receiver') or {}).get('base_effect') or {}).get('productivity', 0.))
        for n, m in D['mining-drill'].items():
            el = m['energy_source']['type'] == 'electric'; u = watts(m['energy_usage']); add(n, m['mining_speed'], u if el else 0, 0 if el else u, ('oil',) if n == 'pumpjack' else ('mine',) if not el else ('mine', 'mine-fluid'), m.get('module_slots') or 0, ('speed', 'productivity', 'consumption', 'quality') if m.get('module_slots') else ())
        for n, m in D['lab'].items():
            if n in D['item']: add(n, m['researching_speed'], watts(m['energy_usage']) * 31 / 30, 0, ('lab',), m.get('module_slots') or 0, ('speed', 'productivity', 'consumption'))
        for n, i in ITEM.items(): kinds[n] = dict(kinds[i], put={}, tend=0.1)
        add('offshore-pump', 1, 0, 0, ('water',)); kinds['offshore-pump']['put'] = {}; add('steam-engine', 1, 0, 0, ('steam-engine',)); add('solar-panel', 1, 0, 0, ('sun',)); add('nuclear-reactor', 1, 0, 0, ('nuclear',)); add('boiler', 1, 0, 0, ('boil',))
        for n in ('inserter', 'fast-inserter'): add(n, 1, {'inserter': 13.6e3, 'fast-inserter': 46.7e3}[n], 0, ('move-' + n,)); kinds[n]['put'] = {'small-electric-pole': .1}
        add('transport-belt', 1, 0, 0, ('belt',)); kinds['transport-belt']['put'] = {}
        if not am3: kinds.pop('assembling-machine-3')
        for k in ban: kinds.pop(k, None)
        self.modules = [m for m in D['module'] if modules and m not in ban and (game == 'sa' or 'quality' not in m)]
        for m in self.modules: add(m, 0, 0, 0, ()); kinds[m]['put'] = {}
        if beacons and modules and 'beacon' not in ban: add('beacon', 0, 0, 0, ())
        self.beacons = 'beacon' in kinds
        # recipes, and the technologies that open them
        opens = {}
        for k in T:
            if T[k].get('hidden') or T[k].get('enabled') is False: continue
            for e in L(T[k].get('effects')):
                if e.get('type') == 'unlock-recipe': opens.setdefault(e['recipe'], []).append(k)
        R = {}
        def rec(n, i, o, sec, cats, tech=None, prod=False, hand=False, plain=None): R[n] = dict(i=i, o=o, o0=plain or {}, sec=sec, cats=set(cats), tech=tech, prod=prod, hand=hand)
        for n, r in D['recipe'].items():
            if r.get('hidden') or r.get('parameter') or 'barrel' in n or n in ban or n in recipes_out or (r.get('enabled') is False and n not in opens): continue
            cats = r.get('categories') or [r.get('category', 'crafting')]; i = {}; o = {}; plain = {}
            for x in L(r.get('ingredients')): i[x['name']] = i.get(x['name'], 0) + x['amount']
            for x in L(r.get('results')):
                s = x.get('shared_probability') or {'min': 0, 'max': 1}; a = x.get('amount', (x.get('amount_min', 0) + x.get('amount_max', 0)) / 2) * x.get('probability', 1) * x.get('independent_probability', 1) * (s['max'] - s['min']); z = min(a, x.get('ignored_by_productivity', 0)); o[x['name']] = o.get(x['name'], 0) + a - z
                if z: plain[x['name']] = z
            tech = None if r.get('enabled') is not False else opens[n]
            rec(n, i, o, r.get('energy_required', .5), cats, tech, bool(r.get('allow_productivity')), bool({'crafting'} & set(cats)) and not r.get('hide_from_player_crafting') and not any(x in D['fluid'] for x in i), plain)
        for x in ('iron-ore', 'copper-ore', 'coal', 'stone'): rec('mine ' + x, {}, {x: 1}, 1, ('mine',), None, True)
        rec('mine uranium-ore', {'sulfuric-acid': 1}, {'uranium-ore': 1}, 2, ('mine-fluid',), ['uranium-mining'], True); rec('pump oil', {}, {'crude-oil': oil}, 1, ('oil',), None, True); rec('pump water', {}, {'water': 1200}, 1, ('water',))
        rec('steam power', {'heat': .9}, {'elec': .9}, 1, ('steam-engine',)); rec('sun', {}, {'elec': .042}, 1, ('sun',)); rec('nuclear power', {'uranium-fuel-cell': .005}, {'elec': 40, 'depleted-uranium-fuel-cell': .005}, 1, ('nuclear',), ['nuclear-power']); rec('boil', {'water': 6, 'heat': 1.8}, {'steam': 60}, 1, ('boil',))
        rec('basic hand', {}, {'hand': 60 / 72}, 1, ('move-inserter',)); rec('fast hand', {}, {'hand': 60 / 26}, 1, ('move-fast-inserter',)); rec('belt', {}, {'carry': 15}, 1, ('belt',))
        self.kinds = kinds; self.opens = opens; self.ingame = R; self.settle(extras)
    def settle(self, extras):
        """The recipes, items and technologies that can matter for the goal: grown until nothing is added."""
        T = self.D['technology']; R = self.ingame; K = self.kinds; want = set(self.goal) | {ITEM.get(k, k) for k in K} | {'coal', 'wood', 'solid-fuel', *FLOWS}; techs = set(); use = {}; bonus = {}
        for k in K.values(): want |= set(k['put'])
        for k, t in T.items():
            if t.get('hidden') or t.get('enabled') is False or t.get('max_level') == 'infinite': continue
            for e in L(t.get('effects')):
                if e['type'] in ('laboratory-speed', 'mining-drill-productivity-bonus', 'character-mining-speed'): bonus.setdefault(k, {})[e['type']] = e['modifier']
        self.missing = set()
        def tech(k, seen=()):
            if k in techs: return True
            t = T[k]; ok = all(tech(p) for p in L(t.get('prerequisites'))); g = t.get('research_trigger')
            if g and not (g.get('item') or g.get('entities')) or g and g['type'] == 'send-item-to-orbit': ok = False
            if not ok: self.missing.add(k); return False
            techs.add(k); u = t.get('unit')
            if u: want.update(self.packs(k))
            elif g.get('item'): want.add(g['item'])
            else: want.update(g['entities'])
            return True
        for k in list(bonus):
            if any(x in ('space-science-pack',) for x in self.packs(k)) or not tech(k): bonus.pop(k)
        while True:
            n = len(use), len(want), len(techs)
            for r, v in R.items():
                if r in use or not (set(v['o']) | set(v['o0'])) & want or not (any(v['cats'] & k['cats'] for k in K.values()) or v['hand']): continue
                if v['tech'] and not any([tech(k) for k in v['tech']]): continue
                use[r] = v; want |= set(v['i'])
            if n == (len(use), len(want), len(techs)): break
        for k in sorted(techs):
            u = T[k].get('unit')
            if u: use['T:' + k] = dict(i=self.packs(k), o={'T:' + k: 1.}, o0={}, sec=u['time'], cats={'lab'}, tech=None, prod=True, hand=False)
        self.R = use; self.techs = sorted(techs); self.bonus = {k: v for k, v in bonus.items() if k in techs}; self.items = sorted(i for i in want | {o for v in use.values() for o in (*v['o'], *v['o0'])} if i not in FLOWS and not i.startswith('T:'))
        self.K = sorted(K); self.need = {k: (self.D['technology'][k]['unit']['count'] if T[k].get('unit') else 0) for k in self.techs}; self.trig = {k: ((g.get('item') or g['entities'][0]), g.get('count', 1)) for k in self.techs if (g := T[k].get('research_trigger'))}
        self.pre = {k: L(T[k].get('prerequisites')) for k in self.techs}; self.row = {x: i for i, x in enumerate((*self.items, *FLOWS, *(('N', k) for k in self.K), 'player', 'craft'))}; self.pairs = [(r, k) for r, v in use.items() for k in self.K if v['cats'] & K[k]['cats']]
        #: technologies opened by digging something that needs a machine of the technology before
        self.after = {k: [p for p in self.pre[k]] for k in self.techs if (T[k].get('research_trigger') or {}).get('type') == 'mine-entity'}
        self.reg = {}; self.cols = []; self.names = []; self.tcol = []
    def packs(self, k): u = self.D['technology'][k].get('unit'); return {(x['name'] if isinstance(x, dict) else x[0]): (x['amount'] if isinstance(x, dict) else x[1]) for x in u['ingredients']} if u else {}
    @functools.lru_cache(None)
    def table(self, slots, prod, quality, w, beacons):
        """Every fill and beacon layout for a machine: arrays speed, energy, productivity (bonuses), counts of each module, beacons it pays for, beacon power (W)."""
        M = self.modules; E = {m: self.D['module'][m]['effect'] for m in M}; by = [[None] + [m for m in M if self.D['module'][m]['category'] == c and (prod or c != 'productivity')] for c in ('speed', 'productivity', 'efficiency')]; F = [np.zeros(len(M))]
        for a in by[0]:
            for b in by[1]:
                for c in by[2]:
                    ms = [m for m in (a, b, c) if m]
                    if not ms or not slots: continue
                    for i in range(1, slots + 1):
                        for j in range(1, slots + 1) if len(ms) > 1 else (0,):
                            k = slots - i - j; ns = (i, j, k) if len(ms) == 3 else (i, j) if len(ms) == 2 else (i,)
                            if sum(ns) != slots or min(ns) < 1: continue
                            f = np.zeros(len(M)); [f.__setitem__(M.index(m), n) for m, n in zip(ms, ns)]; F.append(f)
        F = np.array(F); ef = np.array([[E[m].get(q, 0) for q in ('speed', 'consumption', 'productivity', 'quality')] for m in M]) if M else np.zeros((0, 4)); fe = F @ ef; B = [(0, 0., np.zeros(len(M)), np.zeros(4), 0.)]; P = self.beacon['profile']; eff = self.beacon['distribution_effectivity']
        if beacons and self.beacons and slots:
            l = self.lay.get(f'{w}x{w}') or self.lay['3x3']; prof = lambda n: P[min(int(n), len(P)) - 1] + (n - int(n)) * (P[min(int(n) + 1, len(P)) - 1] - P[min(int(n), len(P)) - 1])
            for seen, share in ((1, 1 / l['star']), (l['row'] / 2, w / 6), (l['row'], w / 3), (l['alone'], l['alone']))[1 if getattr(self, 'nostar', False) else 0:]:
                for m in M:
                    if self.D['module'][m]['category'] in ('speed', 'efficiency'): c = np.zeros(len(M)); c[M.index(m)] = 2 * share; v = 2 * seen * prof(seen) * eff * np.array([E[m].get(q, 0) for q in ('speed', 'consumption', 'productivity', 'quality')]); B.append((seen, share, c, v, share * 480e3))
        return self.cross(F, fe, B)
    def cross(self, F, fe, B):
        n, m = len(F), len(B); e = np.repeat(fe, m, 0) + np.tile(np.array([x[3] for x in B]), (n, 1)); cnt = np.repeat(F, m, 0) + np.tile(np.array([x[2] for x in B]).reshape(m, -1), (n, 1))
        return dict(sp=e[:, 0], en=e[:, 1], pr=e[:, 2], qu=e[:, 3], cnt=cnt, share=np.tile([x[1] for x in B], n), seen=np.tile([float(x[0]) for x in B], n), bw=np.tile([x[4] for x in B], n), first=np.repeat(F, m, 0))
    def fills(self, r, k): v = self.R[r]; q = self.kinds[k]; al = q['allow']; return self.table(q['slots'] if al else 0, v['prod'] and 'productivity' in al, False, q['w'], True)
    def rates(self, r, k, bonus=0.0):
        """For recipe and machine, over the whole table: crafts a second, product factor, W electric, W burned, extra hands (items/s), items/s moved."""
        v = self.R[r]; q = self.kinds[k]; al = q['allow']; t = self.fills(r, k); lab = 'lab' in q['cats']; mine = bool({'mine', 'oil', 'mine-fluid'} & q['cats'])
        fl = self.D['fluid']; si = sum(a for i, a in v['i'].items() if i not in fl and i not in FLOWS); so = sum(a for i, a in v['o'].items() if i not in fl and i not in FLOWS and i[:2] != 'T:'); s0 = sum(a for i, a in v['o0'].items() if i not in fl)
        rate = q['speed'] * np.maximum(.2, 1 + t['sp'] + (bonus if lab else 0)) / v['sec']; p = 1 + np.minimum(3, q['base'] + t['pr'] + (bonus if mine else 0))
        most = np.minimum(1, 2 * q['w'] * 60 / 26 / np.maximum(1e-12, rate * (si + s0 + so * p) * (0 if mine or k in ITEM else 1))) if si + so and not q['cats'] & {'steam-engine', 'nuclear', 'sun', 'boil'} else np.ones_like(rate)
        rate = rate * most; e = np.maximum(.2, 1 + t['en']); own = q['put'].get('inserter', 0) * 60 / 72; moved = rate * (si + s0 + so * p) if not v['cats'] & {'steam-engine', 'nuclear', 'sun', 'boil', 'belt'} else rate * 0
        extra = np.maximum(0, moved - own) if not mine and k not in ITEM else moved * 0
        return t, rate, p, q['W'] * e * most + t['bw'], q['burn'] * e, extra, moved
    def way(self, r, k, f=0, bonus=0.0):
        """Index of the column: recipe r in machine k with row f of its table. Column: ([row], [coefficient]) a second of one machine."""
        key = (r, k, f, round(bonus, 4))
        if key in self.reg: return self.reg[key]
        t, rate, p, el, bu, ex, mv = self.rates(r, k, bonus); v = self.R[r]; c = {}; a = float(rate[f]); q = self.kinds[k]
        def put(x, z): c[x] = c.get(x, 0) + z
        for i, n in v['i'].items(): put(i, -n * a)
        c0 = min(1., max(0., float(t['qu'][f]))) if v.get('roll') is not None else 0.
        for i, n in v['o'].items():
            for j, z in self.spread(i, c0): put(j, n * a * float(p[f]) * z)
        for i, n in v['o0'].items(): put(i, n * a)
        put('elec', -float(el[f]) / 1e6); put('heat', -float(bu[f]) / 1e6); put('hand', -float(ex[f])); put('carry', -float(mv[f])); put(('N', k), -1.)
        for m, n in zip(self.modules, t['cnt'][f]): put(('N', m), -float(n))
        if t['share'][f]: put(('N', 'beacon'), -float(t['share'][f]))
        if q.get('tend'): put('player', -q['tend'])                                    # times the seconds for a thing placed, in lp.py
        tc = c.pop(next(iter(v['o'])), 0) if r[:2] == 'T:' else 0.; self.reg[key] = len(self.cols); self.cols.append([(self.row[x], z) for x, z in c.items() if z]); self.names.append(key); self.tcol.append((r[2:], tc) if tc else None); return self.reg[key]
    def spread(self, i, c):
        """What comes out for an item made with chance c of the next quality: a tenth of it goes one further, and nothing above rare."""
        if c <= 0: return [(i, 1.)]
        b, _, q = i.partition('|')
        if q == 'rare': return [(i, 1.)]
        if q == 'uncommon': return [(i, 1 - c), (b + '|rare', c)]
        return [(i, 1 - c), (b + '|uncommon', c * .9), (b + '|rare', c * .1)]
    def up(self, v):
        """For pricing: what a unit of chance is worth, as (item, share, item, share, from), amount."""
        for i, a in v['o'].items(): b = i.split('|')[0]; yield ((b + '|uncommon', .9, b + '|rare', .1, i), a) if '|' not in i else ((b + '|rare', 1., b + '|rare', 0., i), a)
    def say(self, w):
        r, k, f, b = self.names[w]; t = self.rates(r, k, b)[0]; own = t['first'][f]; bm = t['cnt'][f] - own
        return f'{r} in {k}' + (' with ' + '+'.join(f'{n:.0f} {m}' for m, n in zip(self.modules, own) if n) if own.sum() else '') + (f', {t["seen"][f]:.0f} beacons ({t["share"][f]:.2f} each) of ' + '+'.join(m for m, n in zip(self.modules, bm) if n) if t['share'][f] else '')
if __name__ == '__main__':
    w = World({'rocket-part': 100}); print(len(w.items), 'items', len(w.R), 'recipes', len(w.techs), 'techs', len(w.pairs), 'pairs'); print('techs', w.techs); print('left out', w.missing, 'bonus', w.bonus); print('kinds', w.K); print('trigger', w.trig)
    print(sorted(r for r in w.R if r[:2] != 'T:')); t = w.table(4, True, False, 3, True); print('ways for a machine with 4 slots', len(t['sp']))
