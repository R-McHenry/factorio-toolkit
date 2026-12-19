-- The bill of what a paste left for robots to bring (X20), counted in the paste's own call:
-- lua/paste.lua and lua/paste_entity.lua take this text in the place they name BILL, after their
-- `s` (surface) and `f` (force). bill_ghost(g) counts the item that places a ghost, an entity's
-- or a tile's, at the ghost's quality, and the items an entity ghost orders into itself (modules,
-- fuel). bill_add(name, quality, count) counts any other item. bill_orders(area) is what the item
-- requests on the standing entities of an area ask for, {key = {name, quality, count}}.
-- bill_rows() is the bill, [{i = item, q = quality, n = needed, h = held}]: held is what the
-- force's logistic networks on the surface hold now, as `have` counts it (K16), and on a space
-- platform what its hub holds as well. An item held short that no recipe the force has unlocked
-- makes carries t, the technology that unlocks one (the recipe of the item's own name first; a
-- hidden recipe, as recycling's are, is none). It reads only.
local bill_need, bill_list = {}, {}
local function bill_key(name, quality)
  return (quality and quality ~= 'normal') and (name .. '@' .. quality) or name
end
local function bill_add(name, quality, count)
  if not name or not count or count < 1 then return end
  local k = bill_key(name, quality)
  local row = bill_need[k]
  if not row then
    row = {i = name, q = quality or 'normal', n = 0}
    bill_need[k] = row
    bill_list[#bill_list + 1] = row
  end
  row.n = row.n + count
end
local function bill_ghost(g)
  local it = (g.ghost_prototype.items_to_place_this or {})[1]
  if it then bill_add(it.name, g.quality and g.quality.name, it.count or 1) end
  if g.type == 'entity-ghost' then
    for _, r in pairs(g.item_requests or {}) do bill_add(r.name, r.quality, r.count) end
  end
end
local function bill_orders(area)
  local out = {}
  for _, p in pairs(s.find_entities_filtered{area = area, type = 'item-request-proxy'}) do
    for _, r in pairs(p.valid and p.item_requests or {}) do
      local k = bill_key(r.name, r.quality)
      out[k] = out[k] or {r.name, r.quality, 0}
      out[k][3] = out[k][3] + r.count
    end
  end
  return out
end
local function bill_rows()
  local stock = {}
  local function hold(list)
    for _, it in pairs(list) do
      local k = bill_key(it.name, it.quality)
      stock[k] = (stock[k] or 0) + it.count
    end
  end
  for _, net in pairs(f.logistic_networks[s.name] or {}) do hold(net.get_contents()) end
  local hub = s.platform and s.platform.hub
  if hub and hub.valid then hold(hub.get_inventory(defines.inventory.hub_main).get_contents()) end
  for _, row in ipairs(bill_list) do
    row.h = stock[bill_key(row.i, row.q)] or 0
    if row.h < row.n then
      local tech, open = nil, false
      for name, r in pairs(prototypes.get_recipe_filtered{{filter = 'has-product-item',
          elem_filters = {{filter = 'name', name = row.i}}}}) do
        if not r.hidden then
          if f.recipes[name].enabled then open = true break end
          for tn in pairs(prototypes.get_technology_filtered{{filter = 'unlocks-recipe',
              recipe = name}}) do
            if not f.technologies[tn].researched and (not tech or name == row.i) then tech = tn end
          end
        end
      end
      if not open then row.t = tech end
    end
  end
  return bill_list
end
