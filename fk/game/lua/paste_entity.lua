-- The paste of one entity (X12): an entity by name at a game position, built where things are
-- free and a ghost otherwise. Replies JSON {ok, err, refused}. Nothing is wired: a pole joins
-- nothing by itself here (Y14). The game's check for a player's hand comes first (build check `manual`, or
-- `manual_ghost` for a ghost): `create_entity` alone builds anything anywhere (on a cliff, on
-- water, over another entity, a drill with no ore, a pump off the shore), so an entity the game
-- would refuse a player is refused (R2; the caller asks why). Ground the game has not generated is
-- generated first only when FORCED (X10, X12); else the entity is refused {ungenerated = true}.
-- A ghost pasted comes with its bill (X21, lua/bill.lua): bill = [{i, q, n, h, t}], or bill_err.
local s, f = game.get_surface(@SURFACE@), game.forces[@FORCE@]
if not s or not f then rcon.print('no surface or force') return end
@BILL@
local FREE = @FREE@
local FORCED = @FORCED@
local spec = {name = @NAME@, position = {@GX@, @GY@}, direction = @D@, force = f, raise_built = false}
@EXTRA@
local cx, cy = math.floor(@GX@ / 32), math.floor(@GY@ / 32)
if not s.is_chunk_generated({cx, cy}) then
  if not FORCED then
    rcon.print(helpers.table_to_json{ok = false, refused = true, ungenerated = true})
    return
  end
  s.request_to_generate_chunks({cx * 32 + 16, cy * 32 + 16}, 0)
  s.force_generate_chunk_requests()
end
local B = defines.build_check_type
local check = {name = spec.name, position = spec.position, direction = spec.direction, force = f,
  build_check_type = B.manual}
if not FREE then
  check = {name = 'entity-ghost', inner_name = spec.name, position = spec.position,
    direction = spec.direction, force = f, build_check_type = B.manual_ghost}
end
local okc, can = pcall(s.can_place_entity, check)
if okc and not can then
  rcon.print(helpers.table_to_json{ok = false, refused = true})
  return
end
if not FREE then
  spec.inner_name = spec.name
  spec.name = 'entity-ghost'
  spec.recipe = nil
end
local ok, e = pcall(function() return s.create_entity(spec) end)
local res = {ok = ok and e ~= nil and e.valid == true}
if not ok then res.err = tostring(e) elseif not e then res.err = 'the game built nothing there' end
if res.ok and not FREE then
  local okb, err = pcall(function()
    bill_ghost(e)
    res.bill = bill_rows()
  end)
  if not okb then res.bill_err = tostring(err) end
end
rcon.print(helpers.table_to_json(res))
