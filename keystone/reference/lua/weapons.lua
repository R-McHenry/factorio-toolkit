-- what the game offers a far ship: turrets, rounds, power, hull, from the prototypes
local function r(x) return x and math.floor(x * 1000 + 0.5) / 1000 end
for _, n in ipairs{"gun-turret", "laser-turret", "rocket-turret", "railgun-turret", "tesla-turret", "flamethrower-turret"} do local e = prototypes.entity[n]
  if e then local a = e.attack_parameters
    rcon.print(n .. " " .. e.tile_width .. "x" .. e.tile_height .. " hp " .. e.get_max_health() .. " cooldown " .. a.cooldown .. " range " .. a.range .. " min " .. tostring(a.min_range) .. " turn " .. tostring(r(a.turn_range)) .. " | energy " .. serpent.line({use = e.get_max_energy_usage and r((e.get_max_energy_usage() or 0) * 60 / 1e6), buffer = e.electric_energy_source_prototype and r(e.electric_energy_source_prototype.buffer_capacity / 1e6), flow = e.electric_energy_source_prototype and r(e.electric_energy_source_prototype.get_input_flow_limit() * 60 / 1e6)}) .. " weight " .. prototypes.item[n].weight)
  end end
local function dmg(t, o) o = o or {} if type(t) == "table" then if t.type == "damage" and t.damage then o[#o + 1] = t.damage.type .. " " .. t.damage.amount end if t.type == "nested-result" or t.action or t.action_delivery then end for k, v in pairs(t) do if type(v) == "table" then dmg(v, o) end end end return o end
for _, n in ipairs{"piercing-rounds-magazine", "uranium-rounds-magazine", "rocket", "explosive-rocket", "atomic-bomb", "railgun-ammo"} do local i = prototypes.item[n]
  local t = i.get_ammo_type("turret") or i.get_ammo_type() local o = dmg(t.action)
  for _, p in pairs{n} do local e = prototypes.entity[p] if e and e.attack_result then dmg(e.attack_result, o) end end
  rcon.print(n .. " x" .. (i.magazine_size or 1) .. " stack " .. i.stack_size .. " launch " .. math.floor(1e6 / i.weight) .. " | " .. table.concat(o, ", "):sub(1, 200))
end
for _, n in ipairs{"fusion-reactor", "fusion-generator", "nuclear-reactor", "cargo-bay", "space-platform-hub", "thruster", "asteroid-collector", "crusher", "foundry", "electromagnetic-plant", "cryogenic-plant", "assembling-machine-3", "beacon"} do local e = prototypes.entity[n]
  rcon.print(n .. " " .. e.tile_width .. "x" .. e.tile_height .. " slots " .. tostring(e.get_inventory_size(defines.inventory.hub_main)) .. " speed " .. tostring(e.get_crafting_speed and e.get_crafting_speed()) .. " modules " .. tostring(e.module_inventory_size) .. " energy " .. tostring(r((e.get_max_energy_usage and e.get_max_energy_usage() or 0) * 60 / 1e6)) .. " MW") end
local t = {} for n, x in pairs(prototypes.technology) do for _, f in pairs(x.effects) do if (f.type == "ammo-damage" or f.type == "gun-speed" or f.type == "turret-attack") and (f.ammo_category or ""):find("rail") or (f.type == "ammo-damage" and f.ammo_category == "rocket") or (f.type == "gun-speed" and (f.ammo_category or "") == "rocket") then t[#t + 1] = n .. " " .. f.type .. " " .. f.ammo_category .. " +" .. r(f.modifier) .. " (" .. x.research_unit_count .. "x" .. x.research_unit_energy / 60 .. "s, " .. #x.research_unit_ingredients .. " packs, max " .. x.max_level .. ")" end end end
table.sort(t) for _, l in ipairs(t) do rcon.print(l) end
