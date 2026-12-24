"""Nauvis in Space Age with quality: the same World, with every solid thing that a machine or module is made of also in uncommon and rare, machines and
modules in all three, quality modules, and recycling. Fulgora is a stand-in (see README)."""
from world import *
QS = ('', '|uncommon', '|rare'); QN = ('normal', 'uncommon', 'rare')
FAR = ('space-science-pack', 'metallurgic-science-pack', 'agricultural-science-pack', 'electromagnetic-science-pack', 'cryogenic-science-pack', 'promethium-science-pack', 'space-platform', 'space-platform-thruster', 'planet-discovery-vulcanus', 'planet-discovery-gleba', 'planet-discovery-fulgora', 'planet-discovery-aquilo')
class QWorld(World):
    def __init__(self, goal, trip=250, plate=0.05, wait=40, level=2, fulgora=True, **kw):
        self.level = level; self.trip = trip; self.plate = plate; self.wait = wait; self.fulgora = fulgora; super().__init__(goal, game='sa', **kw)
    def settle(self, extras):
        D = self.D; T = D['technology']; R = self.ingame; K = self.kinds; ST = json.load(open(W + 'ways/static.json')); self.delay = []
        for k in FAR: T.pop(k, None)
        bad = set(); ch = True
        while ch:                                                             # what needs another planet or a platform is out of reach, but for the stand-in below
            ch = False
            for k, t in list(T.items()):
                if k not in bad and (any(p not in T or p in bad for p in L(t.get('prerequisites'))) or any(x in FAR for x in self.packs(k))): bad.add(k); ch = True
        for k in bad: T.pop(k)
        for r, v in list(R.items()):
            if v['tech']:
                v['tech'] = [k for k in v['tech'] if k in T]
                if not v['tech']: R.pop(r)
        for k in [k for k in K if (ITEM.get(k, k) not in R and k not in self.goal)]: K.pop(k)
        def new(n, i, o, sec, cats, tech, prod=False): R[n] = dict(i=i, o=o, o0={}, sec=sec, cats=set(cats), tech=tech, prod=prod, hand=False)
        if self.fulgora:                                                      # stand-in: rockets, a wait, then holmium plates at a price; recycler and EM plant are known
            T['fulgora trip'] = dict(prerequisites=['rocket-silo'], unit=dict(count=1, time=60, ingredients=[['rocket-part', self.trip]]), effects=[]); T['fulgora back'] = dict(prerequisites=['fulgora trip'], unit=dict(count=1, time=1, ingredients=[['rocket-part', 1]]), effects=[]); self.delay = [('fulgora trip', 'fulgora back', self.wait)]; F = ['fulgora back']
            q = lambda n: {x['name']: x['amount'] for x in D['recipe'][n]['ingredients']}
            new('buy holmium', {'rocket-part': self.plate}, {'holmium-plate': 1}, .1, ('trade',), F); new('recycler', q('recycler'), {'recycler': 1}, 3, ('crafting',), F); new('electromagnetic-plant', q('electromagnetic-plant'), {'electromagnetic-plant': 1}, 10, ('electromagnetics', 'advanced-crafting'), F)
            K['trade'] = dict(speed=1, W=0, burn=0, cats={'trade'}, slots=0, allow=set(), base=0., w=3, put={}); R['trade'] = dict(i={}, o={'trade': 1}, o0={}, sec=1, cats={'trade'}, tech=F, prod=False, hand=True)
            for n in ('recycler', 'electromagnetic-plant'):
                m = D['furnace' if n == 'recycler' else 'assembling-machine'][n]; K[n] = dict(speed=m['crafting_speed'], W=watts(m['energy_usage']) * 31 / 30, burn=0, cats=set(m['crafting_categories']), slots=m['module_slots'], allow=set(m['allowed_effects']), base=((m.get('effect_receiver') or {}).get('base_effect') or {}).get('productivity', 0.), w=SIZE[n], put={'inserter': 2, 'transport-belt': 4, 'small-electric-pole': .5})
        self.modules = [m for m in self.modules if m in K]
        if self.level:                                                        # better modules and machines are kinds of their own
            up = ['quality-module']; mods = list(self.modules); self.mq = {m: (m, 0) for m in mods}; good = [k for k in K if K[k]['slots'] and k not in ('rocket-silo', 'electric-mining-drill', 'pumpjack')]         # a better drill is no faster (measured)
            G = set(mods) | set(good) | set(self.goal)
            grown = set(); st = list(G)
            while st:
                x = st.pop(); x = x.split('|')[0]
                if x in grown or x in D['fluid'] or x.startswith('T:'): continue
                grown.add(x)
                for r, v in R.items():
                    if x in v['o'] and r != 'trade': st += list(v['i'])
            grown -= {'wood', 'rocket-part', 'coal'} | {f'mine {x}' for x in ()}; self.grown = grown; fl = D['fluid']
            for r, v in list(R.items()):
                o = [x for x in v['o'] if x in grown]
                if len(v['o']) != 1 or not o or v['cats'] & {'oil', 'water'}: continue
                v['roll'] = 0; solid = [x for x in v['i'] if x not in fl]
                if not solid or not all(x in grown for x in solid) or v['cats'] & {'mine', 'mine-fluid', 'trade'}: continue
                for q in (1, 2): R[r + QS[q]] = dict(v, i={(x + QS[q] if x not in fl else x): a for x, a in v['i'].items()}, o={o[0] + QS[q]: v['o'][o[0]]}, tech=up, hand=False, roll=q, both=v['tech'])
            if 'recycler' in K:
                for x in sorted(G | {'processing-unit', 'advanced-circuit', 'electronic-circuit', 'low-density-structure'}):
                    r = D['recipe'].get(x + '-recycling')
                    if not r or x not in grown: continue
                    o = {y['name']: y.get('amount', 0) + y.get('extra_count_fraction', 0) for y in r['results']}
                    if not all(y in grown or y == x for y in o): continue
                    for q in (0, 1, 2): R[f'recycle {x}' + QS[q]] = dict(i={x + QS[q]: 1}, o={y + QS[q]: a for y, a in o.items()}, o0={}, sec=r['energy_required'], cats={'recycling'}, tech=['fulgora back'], prod=False, hand=False, roll=q)
            for k in good:
                for q in (1, 2): K[k + QS[q]] = dict(K[k], speed=K[k]['speed'] * (1 + .3 * q))
            for m in mods:
                for q in (1, 2): K[m + QS[q]] = dict(K[m]); self.modules.append(m + QS[q]); self.mq[m + QS[q]] = (m, q)
            for m in self.modules: b, q = self.mq[m]; D['module'][m] = dict(category=D['module'][b]['category'], effect={a: z for a, z in ST['modules'][b][QN[q]].items() if a != 'cat' and a != 'tier'})
        super().settle(extras)
        for r in ('T:fulgora trip', 'T:fulgora back'):
            if r in self.R: self.R[r]['prod'] = False                             # productivity modules in the labs must not make the journey cheaper
        for r, v in self.R.items():
            if v.get('both'): v['also'] = v['both']
            if v.get('roll') is not None and not all(i.split('|')[0] + s in self.row for i in v['o'] for s in QS[1:]): v['roll'] = None       # better ones are of no use to anybody
        self.need = {k: (T[k]['unit']['count'] if T[k].get('unit') else 0) for k in self.techs}
    def fills(self, r, k):
        v = self.R[r]; q = self.kinds[k]; al = q['allow']; return self.table2(q['slots'] if al else 0, v['prod'] and 'productivity' in al, v.get('roll') is not None and v['roll'] < 2 and 'quality' in al, q['w'], self.beacons)
    @functools.lru_cache(None)
    def table2(self, slots, prod, quality, w, beacons):
        """As World.table, with modules of three qualities and quality modules; a fill mixes at most two sorts."""
        M = self.modules; E = {m: self.D['module'][m]['effect'] for m in M}; cat = {m: self.D['module'][m]['category'] for m in M}; ok = [m for m in M if (prod or cat[m] != 'productivity') and (quality or cat[m] != 'quality')]; F = [np.zeros(len(M))]; key = ('speed', 'consumption', 'productivity', 'quality')
        if slots:
            for m in ok: f = np.zeros(len(M)); f[M.index(m)] = slots; F.append(f)
            for a in ok:
                for b in ok:
                    if cat[a] < cat[b]:
                        for i in range(1, slots): f = np.zeros(len(M)); f[M.index(a)] = i; f[M.index(b)] = slots - i; F.append(f)
        F = np.array(F); fe = F @ np.array([[E[m].get(q, 0) for q in key] for m in M]) if M else np.zeros((1, 4)); B = [(0, 0., np.zeros(len(M)), np.zeros(4), 0.)]; P = self.beacon['profile']
        if beacons and slots:
            l = self.lay.get(f'{w}x{w}') or self.lay['3x3']; prof = lambda n: P[min(int(n), len(P)) - 1] + (n - int(n)) * (P[min(int(n) + 1, len(P)) - 1] - P[min(int(n), len(P)) - 1])
            for seen, share in ((1, 1 / l['star']), (l['row'] / 2, w / 6), (l['row'], w / 3), (l['alone'], l['alone'])):
                for m in M:
                    if cat[m] in ('speed', 'efficiency'): c = np.zeros(len(M)); c[M.index(m)] = 2 * share; B.append((seen, share, c, 2 * seen * prof(seen) * 1.5 * np.array([E[m].get(q, 0) for q in key]), share * 480e3))
        return self.cross(F, fe, B)
