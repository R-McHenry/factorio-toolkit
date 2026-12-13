-- fk-planner: the scenario of the planner game (K10). A lab surface on a force of its own, with
-- every technology researched; nothing else. No handler is registered anywhere but here, at
-- script load (an RCON-registered handler once made every save unjoinable, X15).
local LAB = "lab"

local function ensure_lab()
  local surface = game.get_surface(LAB)
  if not surface then
    surface = game.create_surface(LAB, {
      seed = 1,
      width = 0,
      height = 0,
      peaceful_mode = true,
      no_enemies_mode = true,
      starting_area = "none",
      default_enable_all_autoplace_controls = false,
    })
    surface.generate_with_lab_tiles = true
    surface.always_day = true
  end
  local force = game.forces[LAB]
  if not force then
    force = game.create_force(LAB)
    force.research_all_technologies()
    local player_force = game.forces["player"]
    force.set_friend(player_force, true)
    force.set_cease_fire(player_force, true)
    player_force.set_friend(force, true)
    player_force.set_cease_fire(force, true)
  end
end

script.on_init(ensure_lab)
script.on_configuration_changed(ensure_lab)
