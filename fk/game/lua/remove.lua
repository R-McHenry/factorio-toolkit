-- Removal (X11) and ordering out (K3). JSON ops in @OPS@: either {area = true} for everything of
-- the force in @X0@..@Y1@, or entities [{name, x, y}] named by their origin tile. A ghost is
-- destroyed at once; a standing entity is destroyed where things are free and ordered for
-- deconstruction otherwise (or when ORDER). A vehicle that drives (a car, a spidertron) in an area
-- is left ('left'): ordered out, it would stop where it is for good. Replies JSON [{n, x, y, d, how}].
local s, f = game.get_surface(@SURFACE@), game.forces[@FORCE@]
if not s or not f then rcon.print('no surface or force') return end
@FIND@
local FREE, ORDER = @FREE@, @ORDER@
local SKIP = {resource = true, fish = true, character = true, corpse = true, ['character-corpse'] = true,
  ['item-entity'] = true, ['item-request-proxy'] = true, tree = true, cliff = true,
  ['construction-robot'] = true, ['logistic-robot'] = true, ['combat-robot'] = true}
local DRIVES = {car = true, ['spider-vehicle'] = true}
local out = {}
local function take(e, ghost)
  local nm = ghost and e.ghost_name or e.name
  local row = {n = nm, x = e.position.x, y = e.position.y, d = e.direction}
  if ghost then
    e.destroy()
    row.how = 'destroyed'
  elseif FREE and not ORDER then
    e.destroy()
    row.how = 'destroyed'
  else
    if e.to_be_deconstructed() or e.order_deconstruction(f) then row.how = 'ordered' else row.how = 'refused' end
  end
  out[#out + 1] = row
end
local ops = helpers.json_to_table(@OPS@)
if ops.area then
  local a = {{@X0@, @Y0@}, {@X1@, @Y1@}}
  for _, e in pairs(s.find_entities_filtered{area = a, force = f}) do
    if e.valid and DRIVES[e.type] then
      out[#out + 1] = {n = e.name, x = e.position.x, y = e.position.y, d = 0, how = 'left'}
    elseif e.valid and not SKIP[e.type] then take(e, e.type == 'entity-ghost') end
  end
else
  for _, t in pairs(ops.entities or {}) do
    local e, ghost = find(t.name, t.x, t.y, true)
    if e then take(e, ghost) end
  end
end
rcon.print(helpers.table_to_json(out))
