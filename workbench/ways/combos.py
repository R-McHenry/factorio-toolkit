"""Random machines, qualities, modules and beacons, built in the game; its figures against the formula."""
import random, sys, json, time
from g import lua, play
from rules import *
REC = {'assembling-machine-2': 'electronic-circuit', 'assembling-machine-3': 'electronic-circuit', 'electromagnetic-plant': 'electronic-circuit', 'foundry': 'casting-low-density-structure', 'cryogenic-plant': 'sulfuric-acid', 'biochamber': 'nutrients-from-yumako-mash', 'chemical-plant': 'plastic-bar', 'centrifuge': 'uranium-processing', 'oil-refinery': 'basic-oil-processing', 'electric-furnace': None, 'recycler': None, 'rocket-silo': None}
def ring(w, h, r):
    """A random set of places for 3x3 beacons that reach a machine of w x h centred at 0,0, as centres."""
    X = [x / 2 for x in range(-2 * (w // 2 + 5), 2 * (w // 2 + 5) + 1)]; out = []; C = []
    for x in X:
        for y in X:
            l, t = x - 1.5, y - 1.5
            if (x - 1.5 - w / 2) % 1 or (y - 1.5 - h / 2) % 1: continue
            gx = max(abs(x) - w / 2 - 1.5, 0); gy = max(abs(y) - h / 2 - 1.5, 0); over = abs(x) < w / 2 + 1.5 and abs(y) < h / 2 + 1.5
            if not over and gx < 3 and gy < 3 and abs(x) < w / 2 + 5: C.append((x, y))
    r.shuffle(C)
    for x, y in C:
        if all(abs(x - a) >= 3 or abs(y - b) >= 3 for a, b in out): out.append((x, y))
    return out
def cases(seed, n):
    r = random.Random(seed); K = list(REC); M = R['modules']; out = []
    for i in range(n):
        m = K[i % len(K)]; q = r.choice(QS); mm = R['machines'][m]; al = mm['allowed']; ok = [x for x in M if M[x]['cat'] != 'productivity' or al.get('productivity')]; ok = [x for x in ok if M[x]['cat'] != 'quality' or al.get('quality')]
        mods = [(r.choice(ok), r.choice(QS)) for _ in range(r.randint(0, mm['slots']))]; w, h = (mm['w'], mm['h']); P = ring(w if w % 2 else w, h, r); P = [(x, y) for x, y in P]
        k = r.choice((0, 0, 1, 1, 2, 3, 4, 5, 6, 8, 10, 12)); BM = [x for x in M if M[x]['cat'] in ('speed', 'efficiency')]
        out.append((m, q, mods, [(r.choice(QS), [(r.choice(BM), r.choice(QS)) for _ in range(r.randint(0, 2))], xy) for xy in P[:k]]))
    return out
def build(cs, surf):
    L = ['{' + f'"{m}","{q}",{{{",".join(f"""{{"{a}","{b}"}}""" for a, b in mods)}}},{{{",".join("{" + f"""{x},{y},"{bq}",{{{",".join(f"""{{"{a}","{b}"}}""" for a, b in bm)}}}""" + "}" for bq, bm, (x, y) in bs)}}},{f"""\"{REC[m]}\"""" if REC[m] else "false"}' + '}' for m, q, mods, bs in cs]
    out = []
    for a in range(0, len(L), 60):
        lua(f'''local s=game.surfaces["{surf}"]; if not s then s=game.create_surface("{surf}",{{width=2000,height=2000}}); s.generate_with_lab_tiles=true end local bad=0
for i,c in ipairs{{{",".join(L[a:a+60])}}} do local n=i-1+{a}; local X,Y=(n%20)*45-450,math.floor(n/20)*45-450; s.request_to_generate_chunks({{X,Y}},2); s.force_generate_chunk_requests()
 local p=prototypes.entity[c[1]]; local ox=p.tile_width%2==1 and 0.5 or 0; local oy=p.tile_height%2==1 and 0.5 or 0
 local e=s.create_entity{{name=c[1],position={{X+ox,Y+oy}},force="player",quality=c[2]}}; if c[5] then e.set_recipe(c[5]) end
 for _,m in ipairs(c[3]) do if e.get_module_inventory().insert{{name=m[1],quality=m[2],count=1}}==0 then bad=bad+1 end end
 for _,b in ipairs(c[4]) do local z=s.create_entity{{name="beacon",position={{X+ox+b[1],Y+oy+b[2]}},force="player",quality=b[3]}}; if not z then bad=bad+1 else for _,m in ipairs(b[4]) do if z.get_module_inventory().insert{{name=m[1],quality=m[2],count=1}}==0 then bad=bad+1 end end end end
 s.create_entity{{name="substation",position={{X+11,Y}},force="player",quality="legendary"}}; s.create_entity{{name="substation",position={{X-11,Y}},force="player",quality="legendary"}}; local i=s.create_entity{{name="electric-energy-interface",position={{X+14,Y}},force="player"}}; i.electric_buffer_size=1e12; i.power_production=1e10; i.energy=1e12 end rcon.print("bad "..bad)''')
def read(cs, surf):
    o = lua(f'''local s=game.surfaces["{surf}"]; local o={{}} for n=0,{len(cs)-1} do local X,Y=(n%20)*45-450,math.floor(n/20)*45-450; local e=s.find_entities_filtered{{area={{{{X-3,Y-3}},{{X+3,Y+3}}}},type={{"assembling-machine","furnace","rocket-silo"}}}}[1]
 o[#o+1]=table.concat({{e.crafting_speed,e.speed_bonus,e.productivity_bonus,e.consumption_bonus,(e.effects or {{}}).quality or 0,e.beacons_count or 0,e.name}},"|") end rcon.print(table.concat(o,"\\n"))'''); return [l.split('|') for l in o.split('\n')]
if __name__ == '__main__':
    n = int(sys.argv[1]); cs = cases(int(sys.argv[2]), n); surf = f'c{int(time.time())}'; build(cs, surf); play('2s'); G = read(cs, surf); worst = dict.fromkeys(('speed', 'speed_bonus', 'prod', 'consumption', 'quality'), 0); bad = 0; nb = 0
    for c, g in zip(cs, G):
        m, q, mods, bs = c; e = effects(m, mods, [b[:2] for b in bs]); f = (speed(m, q, e), e['speed'], e['productivity'], e['consumption'], e['quality']); v = list(map(float, g[:5])); d = [abs(a - b) for a, b in zip(f, v)]
        for k, x in zip(worst, d): worst[k] = max(worst[k], x)
        nb += int(g[5]) != len(bs)
        if max(d) > 0.004 or int(g[5]) != len(bs): bad += 1; bad <= 8 and print(m, q, mods, [b[:2] for b in bs], '\n   formula', [round(x, 4) for x in f], 'game', v, 'beacons', g[5])
    print(n, 'combinations,', bad, 'differ by more than 0.004; beacon counts wrong', nb, '; largest gap', {k: round(x, 5) for k, x in worst.items()})
