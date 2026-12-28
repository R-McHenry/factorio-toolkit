-- the bench only (calcite tests). ARGS, any of:
--   belt@X0,X1,Y       plain fast belt, eastward, from block to block (the one calcite belt)
--   turnin@X,Y         the pad side's last two pieces: down at X,Y and east at X,Y+1
--   feeder@X,Y         a wooden chest and a fast hand at the head of a belt whose first cell is X,Y (chest at X-2)
--   feed:N@X,Y         N calcite into that chest (the stand-in for a supply with a rate)
--   pad@X,Y:N          a landing pad with its north west corner at X,Y, N pad-to-chest hands, N steel chests, N chest-to-belt hands,
--                      and the belt below them running east from X to X+25
--   load:N@X,Y         N calcite into the pad at corner X,Y (the stand-in for the ship); prints what did not fit
--   look@X,Y           what lies in the pad and its chests
local s, F = game.surfaces.nauvis, game.forces.player
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
local function belt(x, y, d) ent{name = "fast-transport-belt", position = {x + 0.5, y + 0.5}, direction = d} end
local function inpad(x, y) return s.find_entities_filtered{area = {{x, y}, {x + 8, y + 8}}, name = "cargo-landing-pad"}[1] end
for _, word in ipairs(ARGS.words) do
  local kind, n, rest = word:match("^(%a+):?(%d*)@(.*)$")
  local a = {} for v in rest:gmatch("-?%d+") do a[#a + 1] = tonumber(v) end
  local x, y = a[1], a[2]
  if kind == "belt" then for i = a[1], a[2] do belt(i, a[3], 4) end rcon.print("ok")
  elseif kind == "turnin" then belt(x, y, 8) belt(x, y + 1, 4) rcon.print("ok")
  elseif kind == "feeder" then
    ent{name = "wooden-chest", position = {x - 1.5, y + 0.5}}
    ent{name = "fast-inserter", position = {x - 0.5, y + 0.5}, direction = 12}
    ent{name = "medium-electric-pole", position = {x - 0.5, y - 0.5}}
    ent{name = "electric-energy-interface", position = {x - 3, y - 2}} rcon.print("ok")
  elseif kind == "feed" then
    local got = s.find_entities_filtered{position = {x - 1.5, y + 0.5}, name = "wooden-chest"}[1].insert{name = "calcite", count = tonumber(n)}
    rcon.print("fed " .. got)
  elseif kind == "pad" then
    ent{name = "cargo-landing-pad", position = {x + 4, y + 4}}
    for k = 1, a[3] do
      local i = x + k
      ent{name = "fast-inserter", position = {i + 0.5, y + 8.5}, direction = 0}
      ent{name = "steel-chest", position = {i + 0.5, y + 9.5}}
      ent{name = "fast-inserter", position = {i + 0.5, y + 10.5}, direction = 0}
    end
    for i = x, x + 25 do belt(i, y + 11, 4) end
    for k = 0, 2 do ent{name = "medium-electric-pole", position = {x + k * 3 + 0.5, y + 12.5}} end
    ent{name = "electric-energy-interface", position = {x - 2, y + 12}} rcon.print("ok")
  elseif kind == "load" then
    local got = inpad(x, y).get_inventory(defines.inventory.cargo_landing_pad_main).insert{name = "calcite", count = tonumber(n)}
    rcon.print("loaded " .. got .. " of " .. n)
  elseif kind == "look" then
    local p = inpad(x, y).get_inventory(defines.inventory.cargo_landing_pad_main).get_item_count("calcite")
    local c = 0 for _, e in pairs(s.find_entities_filtered{area = {{x, y + 9}, {x + 8, y + 10}}, name = "steel-chest"}) do c = c + e.get_inventory(defines.inventory.chest).get_item_count("calcite") end
    rcon.print("pad=" .. p .. " chests=" .. c)
  end
end
