-- fk-spider, data stage: the unit, its locked grid and fixed equipment, its item, recipe and tech.
-- Numbers are vanilla's where a vanilla part stands behind them (the personal roboport mk1, the
-- fission reactor equipment's sprite); the rest is the unit's own design (fkcore/mods/README.md).

local NAME = "fk-spider"
local TINT = {r = 0.45, g = 0.75, b = 1.0, a = 1.0}

-- the grid: 4x2, locked (no hand puts or takes equipment), only the unit's own category
data:extend{
  {type = "equipment-category", name = NAME},
  {type = "equipment-grid", name = NAME .. "-grid", width = 4, height = 2,
   equipment_categories = {NAME}, locked = true},
}

-- the roboport: vanilla's personal roboport mk1 (10 robots, construction radius 15), in the
-- unit's category, not taken out or made by hand
local port = table.deepcopy(data.raw["roboport-equipment"]["personal-roboport-equipment"])
port.name = NAME .. "-roboport"
port.categories = {NAME}
port.take_result = NAME .. "-roboport"

-- the generator: free power, no fuel (a generator-equipment with no burner), 2x2
local gen = {
  type = "generator-equipment",
  name = NAME .. "-generator",
  sprite = {filename = "__base__/graphics/equipment/fission-reactor-equipment.png",
            width = 256, height = 256, priority = "medium", scale = 0.25},
  shape = {width = 2, height = 2, type = "full"},
  energy_source = {type = "electric", usage_priority = "primary-output"},
  power = "750kW",
  categories = {NAME},
  take_result = NAME .. "-generator",
}

local function part_item(name, icon, place)
  return {type = "item", name = name, icon = icon, icon_size = 64,
          place_as_equipment_result = place, subgroup = "equipment", order = "z[" .. name .. "]",
          stack_size = 1, hidden = true, hidden_in_factoriopedia = true}
end

data:extend{
  port, gen,
  part_item(NAME .. "-roboport", "__base__/graphics/icons/personal-roboport-equipment.png", NAME .. "-roboport"),
  part_item(NAME .. "-generator", "__base__/graphics/icons/fission-reactor-equipment.png", NAME .. "-generator"),
}

-- the unit: vanilla's spidertron body and legs, no guns, a modest trunk and trash, its own grid
local s = table.deepcopy(data.raw["spider-vehicle"]["spidertron"])
s.name = NAME
s.icon = nil
s.icons = {{icon = "__base__/graphics/icons/spidertron.png", icon_size = 64, tint = TINT}}
s.minable = {mining_time = 1, result = NAME}
s.max_health = 1000
s.guns = nil
s.inventory_size = 30
s.trash_inventory_size = 10
s.equipment_grid = NAME .. "-grid"
s.chunk_exploration_radius = 2
s.automatic_weapon_cycling = false
s.energy_source = {type = "void"}
s.movement_energy_consumption = "150kW"
s.corpse = s.corpse
s.order = "b[personal-transport]-c[spidertron]-a[" .. NAME .. "]"
data:extend{s}

data:extend{
  {
    type = "item-with-entity-data",
    name = NAME,
    icons = {{icon = "__base__/graphics/icons/spidertron.png", icon_size = 64, tint = TINT}},
    subgroup = "transport",
    order = "b[personal-transport]-c[spidertron]-a[" .. NAME .. "]",
    place_result = NAME,
    stack_size = 1,
    weight = 200 * kg,
  },
  {
    type = "recipe",
    name = NAME,
    enabled = false,
    energy_required = 10,
    ingredients = {
      {type = "item", name = "steel-plate", amount = 40},
      {type = "item", name = "engine-unit", amount = 10},
      {type = "item", name = "electronic-circuit", amount = 30},
      {type = "item", name = "battery", amount = 10},
      -- a high natural cost so spiders stay a body, not the way to play
      {type = "item", name = "raw-fish", amount = 100},
      {type = "item", name = "wood", amount = 1000},
    },
    results = {{type = "item", name = NAME, amount = 1}},
  },
  {
    type = "technology",
    name = NAME,
    icons = {{icon = "__base__/graphics/technology/spidertron.png", icon_size = 256, tint = TINT}},
    prerequisites = {"robotics"},
    effects = {
      {type = "unlock-recipe", recipe = NAME},
      {type = "vehicle-logistics", modifier = true},
    },
    unit = {
      count = 100,
      ingredients = {
        {"automation-science-pack", 1},
        {"logistic-science-pack", 1},
        {"chemical-science-pack", 1},
      },
      time = 30,
    },
  },
}
