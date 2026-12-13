-- A picture's ground on the viewer's surface "fkview": empty, generated, and open ground over
-- __AREA__ (fkview.viewer.picture fills the __NAMES__; the terrain is laid next, then the build).
-- The viewer's paste is always forced (X10), by decision: its surface is its own, with no ground
-- until this asks for it.
local s = game.surfaces["fkview"]
if not s then
  s = game.create_surface("fkview", {default_enable_all_autoplace_controls = false,
    autoplace_settings = {decorative = {treat_missing_as_default = false, settings = {}},
                          entity = {treat_missing_as_default = false, settings = {}},
                          tile = {treat_missing_as_default = false, settings = {}}}})
  s.generate_with_lab_tiles = true
  s.always_day = true
  s.show_clouds = false
end
for _, e in pairs(s.find_entities()) do e.destroy() end
local a = __AREA__
local span = math.max(a[3] - a[1], a[4] - a[2])
s.request_to_generate_chunks({(a[1] + a[3]) / 2, (a[2] + a[4]) / 2}, math.ceil(span / 64) + 1)
s.force_generate_chunk_requests()
local tiles = {}
for x = a[1], a[3] do for y = a[2], a[4] do tiles[#tiles + 1] = {name = "__GROUND__", position = {x, y}} end end
s.set_tiles(tiles, true, false, false, false)
helpers.write_file("__OUT__", helpers.table_to_json({surface = s.index}))
