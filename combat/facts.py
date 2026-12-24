"""What the game itself says of enemies, turrets, ammunition and war research -> facts.json. Run once a game version."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("FK_FACTORIO", os.path.expanduser("~/factorio-2.1.28/factorio/bin/x64/factorio"))
from fk.oracle.oracle import Oracle

LUA = {"units": """local out={}
local function res(p) local r={} for t,v in pairs(p.resistances or {}) do r[t]={v.decrease,v.percent} end return r end
for _,p in pairs(prototypes.entity) do
 if p.type=='unit' and (p.name:find('biter') or p.name:find('spitter')) then
  out[p.name]={hp=p.get_max_health(),speed=p.speed,range=p.attack_parameters.range,cooldown=p.attack_parameters.cooldown,resists=res(p),pollution=(p.absorptions_to_join_attack or {}).pollution}
 elseif p.type=='unit-spawner' and p.name:find('itter%-') or p.name=='biter-spawner' then local u={}
  for _,x in pairs(p.result_units) do local pts={} for _,q in pairs(x.spawn_points) do pts[#pts+1]={q.evolution_factor,q.weight or q.spawn_weight} end u[x.unit]=pts end out[p.name]=u end end
rcon.print(helpers.table_to_json(out))""",
"defences": """local out={}
for _,p in pairs(prototypes.entity) do if p.type:find('turret') or p.type=='wall' or p.type=='gate' or p.type=='land-mine' then
 local a=p.attack_parameters local r={} for t,v in pairs(p.resistances or {}) do r[t]={v.decrease,v.percent} end
 out[p.name]={hp=p.get_max_health(),range=a and a.range,min=a and a.min_range,cooldown=a and a.cooldown,damage=a and a.damage_modifier,resists=r} end end
rcon.print(helpers.table_to_json(out))""",
"research": """local out={}
for _,t in pairs(prototypes.technology) do local e={} for _,x in pairs(t.effects) do if x.type=='ammo-damage' or x.type=='gun-speed' or x.type=='turret-attack' then e[#e+1]={x.type,x.ammo_category or x.turret_id,x.modifier} end end
 if #e>0 then local i={} for _,x in pairs(t.research_unit_ingredients) do i[#i+1]=x.name end out[t.name]={effects=e,packs=i,units=t.research_unit_count} end end
rcon.print(helpers.table_to_json(out))""",
"groups": """local m,out=game.map_settings.unit_group,{}
for _,k in ipairs{'min_group_gathering_time','max_group_gathering_time','max_wait_time_for_late_members','max_group_radius','max_unit_group_size','max_gathering_unit_groups'} do out[k]=m[k] end
rcon.print(helpers.table_to_json(out))"""}
with Oracle(name="facts", research="none") as o:
    out = {k: json.loads(o._send(v)) for k, v in LUA.items()}
    out["game"] = o.version
json.dump(out, open(os.path.join(HERE, "facts.json"), "w"), indent=1, sort_keys=True)
print({k: sorted(v) if isinstance(v, dict) else v for k, v in out.items()})
