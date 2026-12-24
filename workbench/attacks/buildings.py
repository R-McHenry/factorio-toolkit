"""Mines against what does not move: nests and worms. One mine after another is put down beside it, or a ring of them at once, and what is left of its health is
read. python3.12 buildings.py"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from fk.oracle.oracle import Oracle

MAKE = """local s = game.create_surface('b', {width = 2000, height = 400, default_enable_all_autoplace_controls = false,
  autoplace_settings = {entity = {treat_missing_as_default = false, settings = {}}, decorative = {treat_missing_as_default = false, settings = {}}}, cliff_settings = {richness = 0}})
s.generate_with_lab_tiles = true s.no_enemies_mode = false s.peaceful_mode = false s.request_to_generate_chunks({0, 0}, 32) s.force_generate_chunk_requests()
storage.b = {} local i = 0
for _, n in ipairs{'biter-spawner', 'spitter-spawner', 'small-worm-turret', 'medium-worm-turret', 'big-worm-turret', 'behemoth-worm-turret'} do for _, d in ipairs{3, 4, 5, 6, 7} do
  local e = s.create_entity{name = n, position = {-900 + 60 * i, 0}, force = 'enemy'} i = i + 1
  storage.b[#storage.b + 1] = {e = e, n = n, d = d, x = e.position.x, y = e.position.y, used = 0, most = e.max_health} end end rcon.print(i)"""
STEP = """local s, out = game.surfaces.b, {} for _, b in ipairs(storage.b) do
  if b.mine and not b.mine.valid then b.used = b.used + 1 b.mine = nil end
  if b.e.valid and not b.mine then b.mine = s.create_entity{name = 'land-mine', position = {b.x + b.d, b.y}, force = 'player'} end
  out[#out + 1] = {b.n, b.d, b.used, b.e.valid and b.e.health or 0, b.most, b.mine ~= nil} end rcon.print(helpers.table_to_json(out))"""
RING = """local s = game.surfaces.b s.destroy_decoratives{} for _, e in pairs(s.find_entities_filtered{force = {'enemy', 'player'}}) do e.destroy() end storage.b = {} local i = 0
for _, n in ipairs{'biter-spawner', 'spitter-spawner', 'small-worm-turret', 'medium-worm-turret', 'big-worm-turret', 'behemoth-worm-turret'} do for _, k in ipairs{1, 2, 3, 4, 6, 9, 12, 16, 24, 32} do
  local e = s.create_entity{name = n, position = {-950 + 32 * (i %% 60), 0}, force = 'enemy'} i = i + 1
  local spots = {} for dx = -6, 5 do for dy = -6, 5 do spots[#spots + 1] = {e.position.x + dx + 0.5, e.position.y + dy + 0.5, dx * dx + dy * dy + dx + dy} end end
  table.sort(spots, function(a, b) return a[3] < b[3] end) local put = 0
  for _, p in ipairs(spots) do if put < k and s.can_place_entity{name = 'land-mine', position = {p[1], p[2]}, force = 'player'} then s.create_entity{name = 'land-mine', position = {p[1], p[2]}, force = 'player'} put = put + 1 end end
  storage.b[#storage.b + 1] = {e = e, n = n, k = put, most = e.max_health} end end rcon.print(i)""".replace("%%", "%")
LEFT = """local out = {} for _, b in ipairs(storage.b) do out[#out + 1] = {b.n, b.k, b.e.valid and b.e.health or 0, b.most} end rcon.print(helpers.table_to_json(out))"""
if __name__ == "__main__":
    with Oracle(name="buildings", research="none") as o:
        o._send(MAKE)
        for i in range(30):
            got = json.loads(o._send(STEP)); o._run(150, o.tick())
        for n, d, used, left, most, waits in got: print(f"{n:22} {d} tiles from its middle: {used:3d} mines went off, {left:.0f} of {most:.0f} health left{'; one waits' if waits else ''}")
        print("all at once, as near as they go:")
        fell = {}
        for turn in range(10):
            o._send(RING); o._run(360, o.tick())
            for n, k, left, most in json.loads(o._send(LEFT)): fell.setdefault(n, {}).setdefault(k, []).append(left <= 0)
        for n, by in fell.items(): print(f"{n:22} fell in 10 of 10 with at least {min((k for k in by if all(all(by[j]) for j in by if j >= k)), default='more than ' + str(max(by)))} mines", {k: sum(v) for k, v in by.items()})
