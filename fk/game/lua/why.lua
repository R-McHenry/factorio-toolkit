-- Why the game refuses pieces to a player (R2): JSON rows {n, x, y, d} (game positions) in
-- @ROWS@; replies JSON, one line of why for each row: a cliff, water or an entity under its box, a
-- drill with no resource under it, a pump off a shore, ground not generated; else the game's own
-- refusal. Changes nothing.
local s = game.get_surface(@SURFACE@)
if not s then rcon.print('no surface') return end
local skip = {resource = true, cliff = true, ['entity-ghost'] = true, ['tile-ghost'] = true,
  character = true, ['item-request-proxy'] = true, ['deconstructible-tile-proxy'] = true}
local function why(n, x, y, d)
  local p = prototypes.entity[n]
  if not p then return 'no such entity' end
  if not s.is_chunk_generated({math.floor(x / 32), math.floor(y / 32)}) then
    return 'the ground there is not generated'
  end
  local b = p.collision_box
  local x0, y0, x1, y1 = b.left_top.x, b.left_top.y, b.right_bottom.x, b.right_bottom.y
  d = (d or 0) % 16
  if d == 4 then x0, y0, x1, y1 = -y1, x0, -y0, x1
  elseif d == 8 then x0, y0, x1, y1 = -x1, -y1, -x0, -y0
  elseif d == 12 then x0, y0, x1, y1 = y0, -x1, y1, -x0 end
  local A = {{x + x0, y + y0}, {x + x1, y + y1}}
  local out = {}
  for _, c in pairs(s.find_entities_filtered{area = A, type = 'cliff'}) do
    out[#out + 1] = string.format('a cliff (%s at %g,%g) occupies it', c.cliff_orientation, c.position.x, c.position.y)
    break
  end
  if p.type ~= 'offshore-pump' then
    local okw, wet = pcall(s.find_tiles_filtered, {area = A, collision_mask = 'water_tile', limit = 1})
    if okw and wet[1] then
      out[#out + 1] = string.format('it stands on %s at %g,%g', wet[1].name, wet[1].position.x, wet[1].position.y)
    end
  end
  for _, e in pairs(s.find_entities_filtered{area = A}) do
    if e.valid and not skip[e.type] and not (e.name == n and e.position.x == x and e.position.y == y) then
      out[#out + 1] = string.format('%s at %g,%g stands in its way', e.name, e.position.x, e.position.y)
      break
    end
  end
  if p.type == 'mining-drill' then
    local r = p.mining_drill_radius or 0
    if s.count_entities_filtered{area = {{x - r, y - r}, {x + r, y + r}}, type = 'resource'} == 0 then
      out[#out + 1] = 'no resource under its mining area'
    end
  elseif p.type == 'offshore-pump' then
    out[#out + 1] = 'not at a water edge (a pump stands on land with water on the six cells ahead of it)'
  end
  if #out == 0 then out[#out + 1] = 'the game refuses it to a player there' end
  return table.concat(out, '; ')
end
local out = {}
for i, r in ipairs(helpers.json_to_table(@ROWS@)) do out[i] = why(r.n, r.x, r.y, r.d) end
rcon.print(helpers.table_to_json(out))
