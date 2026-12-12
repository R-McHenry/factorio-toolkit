"""measure_copper: what the game does to copper wires when poles are pasted, built, removed and
killed (SPEC part 19, Y13 to Y17). Each round starts a private laptop server, measures, and
stops it.

    python tools/measure_copper.py            all three rounds
    python tools/measure_copper.py 1|2|3      one round

Round 1: pastes with and without listed wires, robots and script builds, cuts, removal, reach.
Round 2: a paste that also lists the poles in reach of the new ones.
Round 3: two nets in one space; poles die and robots rebuild them.
The lines are read by a person: each says the poles, the wires and the number of networks.
"""

import base64, json, sys, time, zlib
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools.laptop_server import LaptopServer
from fkcore import link

POLE = "medium-electric-pole"


def bp(poles, wires=(), tags=None):
    ents = []
    for i, (x, y) in enumerate(poles, 1):
        e = {"entity_number": i, "name": POLE, "position": {"x": x + 0.5, "y": y + 0.5}}
        if tags and tags[i - 1] is not None:
            e["tags"] = {"fk_net": tags[i - 1]}
        ents.append(e)
    d = {"blueprint": {"item": "blueprint", "version": 562954248978435, "entities": ents,
                       "wires": [[a, 5, b, 5] for a, b in wires]}}
    return "0" + base64.b64encode(zlib.compress(json.dumps(d).encode(), 9)).decode()


SETUP = """
local s = game.surfaces['t'] or game.create_surface('t')
s.always_day = true
for i = 0, %d do s.request_to_generate_chunks({i * 200, 0}, 3) end
s.force_generate_chunk_requests()
for i = 0, %d do
  local x = i * 200
  local a = {{x - 60, -40}, {x + 60, 40}}
  for _, e in pairs(s.find_entities(a)) do if e.type ~= 'character' then e.destroy() end end
  local t = {}
  for tx = x - 60, x + 59 do for ty = -40, 39 do t[#t + 1] = {name = 'lab-dark-1', position = {tx, ty}} end end
  s.set_tiles(t)
  local f = 'player'
  local rp = s.create_entity{name = 'roboport', position = {x - 30, 0}, force = f}
  rp.insert{name = 'construction-robot', count = 10}
  local ei = s.create_entity{name = 'electric-energy-interface', position = {x - 30, 5}, force = f}
  s.create_entity{name = 'small-electric-pole', position = {x - 30.5, 2.5}, force = f}
  local ch = s.create_entity{name = 'passive-provider-chest', position = {x - 33.5, 0.5}, force = f}
  ch.insert{name = 'medium-electric-pole', count = 50}
  s.create_entity{name = 'storage-chest', position = {x - 33.5, 2.5}, force = f}
end
game.forces.player.chart(s, {{-100, -60}, {%d, 60}})
rcon.print(game.tick .. ' ' .. helpers.game_version)
"""

READ = """
local s = game.surfaces['t'] local o = {}
for _, e in pairs(s.find_entities_filtered{area = {{%d - 20, -20}, {%d + 25, 25}}}) do
  local pole = e.type == 'electric-pole' or (e.type == 'entity-ghost' and e.ghost_type == 'electric-pole')
  if pole then
    local c = e.get_wire_connector(defines.wire_connector_id.pole_copper, false)
    local n = {}
    if c then for _, k in pairs(c.connections) do local t = k.target.owner
      n[#n + 1] = {t.position.x, t.position.y, k.origin} end end
    o[#o + 1] = {e.type == 'entity-ghost' and 'ghost' or 'pole', e.position.x, e.position.y, n,
                 e.type == 'electric-pole' and e.electric_network_id or 0}
  end
end
rcon.print(helpers.table_to_json(o))
"""


class T:
    def __init__(self, r):
        self.r = r

    def lua(self, s):
        return self.r.lua(s).strip()

    def read(self, x):
        got = json.loads(self.lua(READ % (x, x)) or "[]")
        if isinstance(got, dict):
            got = []
        poles, edges = {}, set()
        for kind, px, py, ns, nid in got:
            a = (int(px - 0.5 - x), int(py - 0.5))
            poles[a] = (kind, nid)
            for n in (ns if isinstance(ns, list) else []):
                b = (int(n[0] - 0.5 - x), int(n[1] - 0.5))
                edges.add((min(a, b), max(a, b), n[2]))
        return poles, edges

    def show(self, x, label):
        poles, edges = self.read(x)
        p = " ".join(f"{k[0]},{k[1]}:{v[0][0]}{'' if v[0] == 'ghost' else '/n' + str(v[1])}"
                     for k, v in sorted(poles.items()))
        e = " ".join(f"{a[0]},{a[1]}~{b[0]},{b[1]}(o{o})" for a, b, o in sorted(edges)) or "none"
        nets = len({v[1] for v in poles.values() if v[0] == "pole"})
        print(f"  {label}: poles[{p}] wires[{e}] networks={nets}")
        return poles, edges

    def paste(self, x, poles, wires=(), tags=None):
        # the blueprint's centre lands on `at`; put the bounding box centre where the cells say
        xs, ys = [p[0] for p in poles], [p[1] for p in poles]
        cx, cy = (min(xs) + max(xs) + 1) / 2, (min(ys) + max(ys) + 1) / 2
        out = self.lua(link.lua_paste("t", "player", bp(poles, wires, tags), (x + cx, cy)))
        return out

    def wait(self, x, limit=90):
        q = (f"local s = game.surfaces['t'] local a = {{{{{x} - 20, -20}}, {{{x} + 25, 25}}}} "
             "rcon.print(s.count_entities_filtered{area = a, type = 'entity-ghost'} + "
             "s.count_entities_filtered{area = a, to_be_deconstructed = true})")
        self.lua("game.speed = 32")
        t0 = time.time()
        n = int(self.lua(q))
        while n and time.time() - t0 < limit:
            time.sleep(0.5)
            n = int(self.lua(q))
        self.lua("game.speed = 1")
        if n:
            print(f"  !! {n} still unbuilt after {limit}s")
        return n

    def at(self, x, cell, body):
        """Run `body` with `e` = the pole (or ghost) on `cell` of site x."""
        return self.lua(
            f"local s = game.surfaces['t'] local e = s.find_entities_filtered{{position = "
            f"{{{x + cell[0] + 0.5}, {cell[1] + 0.5}}}}}[1] {body}")

    def cut(self, x, a, b):
        return self.lua(
            f"local s = game.surfaces['t'] "
            f"local A = s.find_entities_filtered{{position = {{{x + a[0] + 0.5}, {a[1] + 0.5}}}, type = 'electric-pole'}}[1] "
            f"local B = s.find_entities_filtered{{position = {{{x + b[0] + 0.5}, {b[1] + 0.5}}}, type = 'electric-pole'}}[1] "
            "local ca = A.get_wire_connector(defines.wire_connector_id.pole_copper, true) "
            "local cb = B.get_wire_connector(defines.wire_connector_id.pole_copper, true) "
            "rcon.print(tostring(ca.disconnect_from(cb)))")


def main():
    with LaptopServer("copper", scenario="fk-play") as srv, srv.rcon() as r:
        t = T(r)
        N = 11
        print("setup:", t.lua(SETUP % (N, N, N * 200 + 100)))
        t.lua("game.speed = 32")
        time.sleep(3)          # the roboports charge
        t.lua("game.speed = 1")
        site = iter(range(N + 1))

        x = next(site) * 200
        print("A. two ghost poles 4 apart, blueprint lists no wire, robots build")
        print("  paste:", t.paste(x, [(0, 0), (4, 0)]))
        t.show(x, "as ghosts")
        t.wait(x); t.show(x, "built")

        x = next(site) * 200
        print("B. three in a row 4 apart; blueprint lists only 1-2; robots build")
        t.paste(x, [(0, 0), (4, 0), (8, 0)], wires=[(1, 2)])
        t.show(x, "as ghosts")
        t.wait(x); t.show(x, "built")

        x = next(site) * 200
        print("C. a standing pole, then a ghost 4 away with no wire listed")
        t.paste(x, [(0, 0)]); t.wait(x)
        t.paste(x, [(4, 0)])
        t.show(x, "ghost beside it")
        t.wait(x); t.show(x, "built")

        x = next(site) * 200
        print("F. as A, but the ghosts are revived by script")
        t.paste(x, [(0, 0), (4, 0)])
        t.lua(f"local s = game.surfaces['t'] for _, g in pairs(s.find_entities_filtered{{area = "
              f"{{{{{x} - 5, -5}}, {{{x} + 10, 5}}}}, type = 'entity-ghost'}}) do g.revive() end")
        t.show(x, "revived")

        x = next(site) * 200
        print("G. create_entity beside a standing pole: default, then auto_connect = false")
        t.lua(f"local s = game.surfaces['t'] s.create_entity{{name = '{POLE}', position = {{{x}.5, 0.5}}, force = 'player'}} "
              f"s.create_entity{{name = '{POLE}', position = {{{x + 4}.5, 0.5}}, force = 'player'}}")
        t.show(x, "default")
        print("  auto_connect=false:", t.lua(
            f"local s = game.surfaces['t'] local ok, e = pcall(s.create_entity, {{name = '{POLE}', position = "
            f"{{{x + 8}.5, 0.5}}, force = 'player', auto_connect = false}}) rcon.print(tostring(ok) .. ' ' .. tostring(e))"))
        t.show(x, "after")

        def two_nets(x):
            t.paste(x, [(0, 0), (0, 4)], wires=[(1, 2)], tags=[1, 1]); t.wait(x)
            t.paste(x, [(4, 0), (4, 4)], wires=[(1, 2)], tags=[2, 2])
            t.show(x, "net b as ghosts"); t.wait(x)
            return t.show(x, "both built")

        x = next(site) * 200
        print("D. net a (0,0)-(0,4) built; then net b (4,0)-(4,4) pasted and built 4 away")
        poles, edges = two_nets(x)
        cross = [(a, b) for a, b, _o in edges if a[0] != b[0]]
        print(f"  a-b wires the game added: {len(cross)}; cutting them:",
              [t.cut(x, a, b) for a, b in cross])
        t.show(x, "after the cut")
        t.lua("game.speed = 32"); time.sleep(2); t.lua("game.speed = 1")
        t.show(x, "600+ ticks later")
        print("  D2. a third pole of net b at (8,2), wire listed to nobody, robots build")
        t.paste(x, [(8, 2)], tags=[2]); t.wait(x)
        t.show(x, "third built")
        print("  D3. the same blueprint of net b pasted again over the built poles")
        print("   paste:", t.paste(x, [(4, 0), (4, 4)], wires=[(1, 2)], tags=[2, 2]))
        t.wait(x); t.show(x, "after re-paste")

        x = next(site) * 200
        print("I. D again on another site (same actions): same wires?")
        p2, e2 = two_nets(x)
        print("  same as D before the cut:", {(a, b) for a, b, _ in e2} == {(a, b) for a, b, _ in edges})

        x = next(site) * 200
        print("E. chain (0,0)-(4,0)-(8,0), wires 1-2 and 2-3 only; the ends' own wire cut; middle removed")
        t.paste(x, [(0, 0), (4, 0), (8, 0)], wires=[(1, 2), (2, 3)]); t.wait(x)
        poles, edges = t.show(x, "built")
        if any(a == (0, 0) and b == (8, 0) for a, b, _ in edges):
            print("  cut ends:", t.cut(x, (0, 0), (8, 0)))
        t.show(x, "ends cut")
        t.at(x, (4, 0), "e.order_deconstruction('player')"); t.wait(x)
        t.show(x, "middle taken up by robots")

        x = next(site) * 200
        print("E2. the same, the middle destroyed by script")
        t.paste(x, [(0, 0), (4, 0), (8, 0)], wires=[(1, 2), (2, 3)]); t.wait(x)
        _p, edges = t.read(x)
        if any(a == (0, 0) and b == (8, 0) for a, b, _ in edges):
            t.cut(x, (0, 0), (8, 0))
        t.at(x, (4, 0), "e.destroy()")
        t.show(x, "middle destroyed")

        x = next(site) * 200
        print("H. spacing: net a pole at (0,0); net b poles at distance 9 and 10 along x, robots build")
        t.paste(x, [(0, 0)], tags=[1]); t.wait(x)
        t.paste(x, [(9, 0)], tags=[2]); t.wait(x)
        t.show(x, "b at 9")
        t.paste(x, [(0, 10)], tags=[2]); t.wait(x)
        t.show(x, "b at 9 and at (0,10)")

        x = next(site) * 200
        print("J. a ghost keeps a listed wire to a standing pole? (paste over: pole stands, ghost new)")
        t.paste(x, [(0, 0)]); t.wait(x)
        t.paste(x, [(0, 0), (4, 0), (8, 0)], wires=[(1, 3)])
        t.show(x, "ghosts with wire 1-3 listed")
        t.wait(x); t.show(x, "built")

        x = next(site) * 200
        print("K. many: a 3x3 grid of poles 4 apart, no wires listed, robots build")
        t.paste(x, [(i * 4, j * 4) for j in range(3) for i in range(3)]); t.wait(x)
        poles, edges = t.show(x, "built")
        print(f"  wires: {len(edges)}")



def apart(t, x, cells):
    """Standing poles on `cells`, with no wires at all."""
    for cx, cy in cells:
        t.lua(f"local s = game.surfaces['t'] s.create_entity{{name = '{POLE}', position = "
              f"{{{x + cx + 0.5}, {cy + 0.5}}}, force = 'player', auto_connect = false}}")


def main2():
    with LaptopServer("copper2", scenario="fk-play") as srv, srv.rcon() as r:
        t = T(r)
        N = 9
        print("setup:", t.lua(SETUP % (N, N, N * 200 + 100)))
        t.lua("game.speed = 32"); time.sleep(3); t.lua("game.speed = 1")
        site = iter(range(N + 1))

        x = next(site) * 200
        print("1. net a (0,0)-(0,4) stands. One paste lists a's poles with their wire AND net b (4,0)-(4,4)")
        t.paste(x, [(0, 0), (0, 4)], wires=[(1, 2)]); t.wait(x)
        print("  paste:", t.paste(x, [(0, 0), (0, 4), (4, 0), (4, 4)], wires=[(1, 2), (3, 4)]))
        t.show(x, "b as ghosts"); t.wait(x); t.show(x, "built")
        t.lua("game.speed = 32"); time.sleep(2); t.lua("game.speed = 1")
        t.show(x, "later")

        x = next(site) * 200
        print("2. the same, but the paste lists a's poles WITHOUT a's own wire")
        t.paste(x, [(0, 0), (0, 4)], wires=[(1, 2)]); t.wait(x)
        t.paste(x, [(0, 0), (0, 4), (4, 0), (4, 4)], wires=[(3, 4)])
        t.wait(x); t.show(x, "built")

        x = next(site) * 200
        print("3. a ghost of net a not yet built; net b pasted alone 4 away (robots held back)")
        t.lua(f"local s = game.surfaces['t'] for _, e in pairs(s.find_entities_filtered{{name = 'roboport', "
              f"area = {{{{{x} - 40, -10}}, {{{x} - 20, 10}}}}}}) do e.active = false end")
        t.paste(x, [(0, 0), (0, 4)], wires=[(1, 2)])
        t.paste(x, [(4, 0), (4, 4)], wires=[(1, 2)])
        t.show(x, "b ghosts beside a ghosts")
        x = next(site) * 200
        t.lua(f"local s = game.surfaces['t'] for _, e in pairs(s.find_entities_filtered{{name = 'roboport', "
              f"area = {{{{{x} - 40, -10}}, {{{x} - 20, 10}}}}}}) do e.active = false end")
        print("3b. the same, the second paste lists a's ghosts too")
        t.paste(x, [(0, 0), (0, 4)], wires=[(1, 2)])
        t.paste(x, [(0, 0), (0, 4), (4, 0), (4, 4)], wires=[(1, 2), (3, 4)])
        t.show(x, "b ghosts, a's ghosts listed")

        x = next(site) * 200
        print("4. two standing poles 4 apart with no wire; a paste lists both with a wire")
        apart(t, x, [(0, 0), (4, 0)])
        t.show(x, "before")
        print("  paste:", t.paste(x, [(0, 0), (4, 0)], wires=[(1, 2)]))
        t.show(x, "after")

        x = next(site) * 200
        print("5. A(0,0) and M(4,0) wired (net a), B(8,0) apart (net b); M taken up by robots")
        apart(t, x, [(0, 0), (4, 0), (8, 0)])
        t.paste(x, [(0, 0), (4, 0), (8, 0)], wires=[(1, 2)])
        t.lua(f"local s = game.surfaces['t'] local A = s.find_entities_filtered{{position = {{{x}.5, 0.5}}}}[1] "
              f"local M = s.find_entities_filtered{{position = {{{x + 4}.5, 0.5}}}}[1] "
              "A.get_wire_connector(defines.wire_connector_id.pole_copper, true).connect_to("
              "M.get_wire_connector(defines.wire_connector_id.pole_copper, true))")
        t.show(x, "before")
        t.at(x, (4, 0), "e.order_deconstruction('player')"); t.wait(x)
        t.show(x, "M gone")

        x = next(site) * 200
        print("6. net a pole stands at (0,0); a paste lists it and adds b at (4,0); then a hand-built pole at (2,3)")
        t.paste(x, [(0, 0)]); t.wait(x)
        t.paste(x, [(0, 0), (4, 0)]); t.wait(x)
        t.show(x, "a and b")
        t.lua(f"local s = game.surfaces['t'] s.create_entity{{name = '{POLE}', position = {{{x + 2}.5, 3.5}}, "
              "force = 'player', raise_built = true}")
        t.show(x, "after a pole placed as a player would")

        x = next(site) * 200
        print("7. the listed standing pole is a different kind (small pole at 0,0); b medium at (3,0) listed with it")
        t.lua(f"local s = game.surfaces['t'] s.create_entity{{name = 'small-electric-pole', position = "
              f"{{{x}.5, 0.5}}, force = 'player', auto_connect = false}}")
        d = {"blueprint": {"item": "blueprint", "version": 562954248978435, "entities": [
            {"entity_number": 1, "name": "small-electric-pole", "position": {"x": 0.5, "y": 0.5}},
            {"entity_number": 2, "name": POLE, "position": {"x": 3.5, "y": 0.5}}], "wires": []}}
        s = "0" + base64.b64encode(zlib.compress(json.dumps(d).encode(), 9)).decode()
        print("  paste:", t.lua(link.lua_paste("t", "player", s, (x + 2, 0.5))))
        t.wait(x); t.show(x, "built")

        x = next(site) * 200
        print("8. big: 12 poles of net a in a row stand; net b's 12 pasted one row below, a's listed, 6 robots racing")
        row = [(i * 4, 0) for i in range(6)]
        t.paste(x, row, wires=[(i, i + 1) for i in range(1, 6)]); t.wait(x)
        both = row + [(i * 4, 3) for i in range(6)]
        t.paste(x, both, wires=[(i, i + 1) for i in range(1, 6)] + [(i, i + 1) for i in range(7, 12)])
        t.wait(x)
        poles, edges = t.read(x)
        cross = [(a, b) for a, b, _ in edges if a[1] != b[1]]
        print(f"  built: {len(poles)} poles, {len(edges)} wires, a-b wires {len(cross)}, networks "
              f"{len({v[1] for v in poles.values()})}")


A = [(i * 4, 0) for i in range(4)]            # net a: a row
B = [(i * 4 + 2, 2) for i in range(4)]        # net b: a row 2 below, offset by 2
BOTH = A + B
WIRES = [(1, 2), (2, 3), (3, 4), (5, 6), (6, 7), (7, 8)]


def summary(t, x, label):
    poles, edges = t.read(x)
    cross = sorted((a, b) for a, b, _ in edges if a[1] != b[1])
    nets = len({v[1] for v in poles.values() if v[0] == "pole"})
    ghosts = [k for k, v in poles.items() if v[0] == "ghost"]
    e = " ".join(f"{a[0]},{a[1]}~{b[0]},{b[1]}" for a, b, _ in sorted(edges))
    print(f"  {label}: {len(poles)} poles ({len(ghosts)} ghosts), networks={nets}, a-b wires={cross or 0}\n      wires[{e}]")
    return poles, edges


def kill(t, x, cell):
    return t.at(x, cell, "rcon.print(tostring(e.die('enemy')))")


def robots(t, x, on):
    t.lua(f"local s = game.surfaces['t'] for _, e in pairs(s.find_entities_filtered{{name = 'roboport', "
          f"area = {{{{{x} - 40, -10}}, {{{x} - 20, 10}}}}}}) do e.active = {'true' if on else 'false'} end")


def main3():
    with LaptopServer("copper3", scenario="fk-play") as srv, srv.rcon() as r:
        t = T(r)
        N = 6
        print("setup:", t.lua(SETUP % (N, N, N * 200 + 100)))
        print("ghost on death:", t.lua(
            "local f = game.forces.player local was = f.create_ghost_on_entity_death "
            "f.create_ghost_on_entity_death = true rcon.print(tostring(was) .. ' -> true')"))
        t.lua("game.speed = 32"); time.sleep(3); t.lua("game.speed = 1")
        site = iter(range(N + 1))

        def build(x):
            t.paste(x, BOTH, wires=WIRES); t.wait(x)
            return summary(t, x, "two nets built")

        x = next(site) * 200
        print("1. one middle pole of net a dies; robots held back, then let go")
        robots(t, x, True); build(x); robots(t, x, False)
        print("  die:", kill(t, x, (4, 0)))
        summary(t, x, "dead, its ghost stands")
        robots(t, x, True); t.wait(x)
        summary(t, x, "rebuilt by robots")

        x = next(site) * 200
        print("2. an end pole of net a dies (it had one neighbour of its own net)")
        build(x); robots(t, x, False)
        kill(t, x, (0, 0)); summary(t, x, "dead")
        robots(t, x, True); t.wait(x); summary(t, x, "rebuilt")

        x = next(site) * 200
        print("3. two neighbouring poles die, one of each net, in the same tick")
        build(x); robots(t, x, False)
        t.lua(f"local s = game.surfaces['t'] for _, p in pairs({{{{{x + 4}.5, 0.5}}, {{{x + 6}.5, 2.5}}}}) do "
              "s.find_entities_filtered{position = p, type = 'electric-pole'}[1].die('enemy') end")
        summary(t, x, "both dead")
        robots(t, x, True); t.wait(x); summary(t, x, "both rebuilt")

        x = next(site) * 200
        print("4. every pole of net a dies at once; then rebuilt")
        build(x); robots(t, x, False)
        t.lua(f"local s = game.surfaces['t'] for _, e in pairs(s.find_entities_filtered{{area = "
              f"{{{{{x} - 1, -1}}, {{{x} + 14, 1}}}}, type = 'electric-pole'}}) do e.die('enemy') end")
        summary(t, x, "net a dead")
        robots(t, x, True); t.wait(x); summary(t, x, "net a rebuilt")

        x = next(site) * 200
        print("5. all eight die at once; then rebuilt")
        build(x); robots(t, x, False)
        t.lua(f"local s = game.surfaces['t'] for _, e in pairs(s.find_entities_filtered{{area = "
              f"{{{{{x} - 1, -1}}, {{{x} + 16, 4}}}}, type = 'electric-pole'}}) do e.die('enemy') end")
        summary(t, x, "all dead")
        robots(t, x, True); t.wait(x); summary(t, x, "all rebuilt")

        x = next(site) * 200
        print("6. a middle pole of net a dies, and its ghost is lost too (destroyed); the paste is made again")
        build(x); robots(t, x, False)
        kill(t, x, (4, 0))
        t.at(x, (4, 0), "e.destroy()")
        summary(t, x, "dead, no ghost")
        robots(t, x, True)
        print("  paste again:", t.paste(x, BOTH, wires=WIRES)); t.wait(x)
        summary(t, x, "after the same paste")


if __name__ == "__main__":
    rounds = {"1": main, "2": main2, "3": main3}
    for k in (sys.argv[1:] or sorted(rounds)):
        print(f"== round {k}")
        rounds[k]()
