-- The named free actions (X13) on what stands: turn, recipe, request, upgrade, wire, cut. JSON ops
-- in @OPS@, each {op, name, x, y (the origin tile), ...}. Replies JSON, one {r, old} for each op, r being one word: ok,
-- gone (nothing of that name there), ghost (a ghost cannot take it), refused, or the game's error.
local s, f = game.get_surface(@SURFACE@), game.forces[@FORCE@]
if not s or not f then rcon.print('no surface or force') return end
@FIND@
local P = defines.wire_origin.player
local out = {}
for i, o in ipairs(helpers.json_to_table(@OPS@)) do
  local r, old, removed = 'gone', nil, nil
  local wired = o.op == 'wire' or o.op == 'cut'
  local e, ghost = find(o.name, o.x, o.y, wired or o.op == 'turn')
  if o.op == 'turn' then
    if e then
      old = e.direction
      -- a quarter turn of an entity that is not square (a pump, a combinator, a boiler) set by
      -- script stays at its position, so its footprint straddles the tile grid: a player's
      -- rotate turns it half a turn only. Refused (R2), the entity left as it was
      local pr = ghost and e.ghost_prototype or e.prototype
      if pr.tile_width ~= pr.tile_height and (o.d - e.direction) % 8 ~= 0 then
        r = 'off-grid'
      else
        pcall(function() e.direction = o.d end)
        r = (e.valid and e.direction == o.d) and 'ok' or 'refused'
      end
    end
  elseif o.op == 'recipe' then
    if e and ghost then r = 'ghost'
    elseif e then
      local okr, cur = pcall(function() return e.get_recipe() end)
      old = okr and cur and cur.name or nil
      local ok, err = pcall(function() return e.set_recipe(o.recipe, o.quality) end)
      if ok then removed = err end
      r = ok and 'ok' or tostring(err)
    end
  elseif o.op == 'request' then
    if e and ghost then r = 'ghost'
    elseif e then
      local ok, err = pcall(function()
        local ls = e.get_logistic_sections()
        local sec = ls.sections[1] or ls.add_section()
        for k = sec.filters_count, 1, -1 do sec.clear_slot(k) end
        for k, q in ipairs(o.requests) do
          sec.set_slot(k, {value = {name = q[1], quality = q[2], comparator = '='}, min = q[3], max = q[4]})
        end
      end)
      r = ok and 'ok' or tostring(err)
    end
  elseif o.op == 'upgrade' then
    if e and ghost then r = 'ghost'
    elseif e then
      old = e.name
      local ok, did = pcall(function() return e.order_upgrade{target = o.to, force = f} end)
      r = (ok and did) and 'ok' or 'refused'
    end
  elseif wired then
    local b = find(o.name2, o.x2, o.y2, true)
    if e and b then
      local ok, did = pcall(function()
        local ca = e.get_wire_connector(defines.wire_connector_id[o.conn], o.op == 'wire')
        local cb = b.get_wire_connector(defines.wire_connector_id[o.conn2], o.op == 'wire')
        if not ca or not cb then return false end
        if o.op == 'wire' then return ca.is_connected_to(cb) or ca.connect_to(cb, true, P) end
        return ca.disconnect_from(cb, P)
      end)
      r = (ok and did) and 'ok' or 'refused'
    end
  end
  out[i] = {r = r, old = old, removed = removed}
end
rcon.print(helpers.table_to_json(out))
