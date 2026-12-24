"""What the plan over time needs to know of enemies, read from the game: ``scripts/timeplan/enemies.json``. python3.12 facts.py"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from fk.oracle.oracle import Oracle

ASK = """local out = {machines = {}, units = {}, nests = {}, research = {}, mine = {}, rounds = {}}
local function round(v) return math.floor(v * 1e6 + 0.5) / 1e6 end
for n, p in pairs(prototypes.entity) do
  local src = p.electric_energy_source_prototype or p.burner_prototype
  local e = src and src.emissions_per_joule and src.emissions_per_joule.pollution
  local use = p.get_max_energy_usage and p.get_max_energy_usage() or 0
  if e and e ~= 0 and use > 0 and p.items_to_place_this then out.machines[n] = round(e * use * 3600) end
  if p.type == 'unit' and p.absorptions_to_join_attack and p.absorptions_to_join_attack.pollution then
    local r = (p.resistances or {}) local function res(k) return r[k] and {round(r[k].decrease), round(r[k].percent)} or {0, 0} end
    out.units[n] = {hp = p.get_max_health(), pollution = p.absorptions_to_join_attack.pollution, explosion = res('explosion'), physical = res('physical')} end
  if p.type == 'unit-spawner' then local t = {} for _, x in pairs(p.result_units) do local q = {} for _, s in pairs(x.spawn_points) do q[#q + 1] = {round(s.evolution_factor), round(s.weight or s.spawn_weight)} end t[x.unit] = q end out.nests[n] = t end
end
for n, t in pairs(prototypes.technology) do for _, x in pairs(t.effects) do
  local k = x.type == 'ammo-damage' and (x.ammo_category == 'bullet' and 'round' or x.ammo_category == 'landmine' and 'mine') or x.type == 'turret-attack' and x.turret_id == 'gun-turret' and 'gun'
  if k then out.research[n] = out.research[n] or {} out.research[n][k] = round(x.modifier) end end end
for n, p in pairs(prototypes.get_item_filtered{{filter = 'type', type = 'ammo'}}) do if p.ammo_category and p.ammo_category.name == 'bullet' then
  local a = p.get_ammo_type() local d = 0
  local function walk(v) if type(v) ~= 'table' then return end if v.type == 'damage' and v.damage then d = d + v.damage.amount end for _, w in pairs(v) do walk(w) end end walk(a.action)
  out.rounds[n] = {damage = d, shots = p.magazine_size} end end
local e = game.map_settings.enemy_evolution out.evolution = {second = e.time_factor, pollution = e.pollution_factor}
rcon.print(helpers.table_to_json(out))"""

if __name__ == "__main__":
    with Oracle(name="facts", research="none") as o:
        d = json.loads(o._send(ASK))
        d = {"about": "enemies of nauvis and what fights them, read from game " + str(o.version) + " by workbench/attacks/facts.py: pollution a minute of a machine at full power; "
             "a unit's health, the pollution its nest takes up to send it, what its resistances take off (a number, then a share); how often a nest makes it at an evolution; what research adds to rounds, "
             "gun turrets and mines; damage of a shot", **d}
    print({k: len(v) for k, v in d.items()}, d["evolution"], d["rounds"], d["machines"], d["research"])
    json.dump(d, open(os.path.join(ROOT, "scripts/timeplan/enemies.json"), "w"), indent=1, sort_keys=True)
