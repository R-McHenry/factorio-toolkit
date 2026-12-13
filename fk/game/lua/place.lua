-- Direct placement (X12): one entity by name at a game position, built where things are free and
-- a ghost otherwise. Replies JSON {ok, err}. Nothing is wired: a pole joins nothing by itself
-- here (Y14).
local s, f = game.get_surface(@SURFACE@), game.forces[@FORCE@]
if not s or not f then rcon.print('no surface or force') return end
local FREE = @FREE@
local spec = {name = @NAME@, position = {@GX@, @GY@}, direction = @D@, force = f, raise_built = false}
@EXTRA@
if FREE then
  local cx, cy = math.floor(@GX@ / 32), math.floor(@GY@ / 32)
  if not s.is_chunk_generated({cx, cy}) then
    s.request_to_generate_chunks({cx * 32 + 16, cy * 32 + 16}, 0)
    s.force_generate_chunk_requests()
  end
end
if not FREE then
  spec.inner_name = spec.name
  spec.name = 'entity-ghost'
  spec.recipe = nil
end
local ok, e = pcall(function() return s.create_entity(spec) end)
local res = {ok = ok and e ~= nil and e.valid == true}
if not ok then res.err = tostring(e) elseif not e then res.err = 'the game built nothing there' end
rcon.print(helpers.table_to_json(res))
