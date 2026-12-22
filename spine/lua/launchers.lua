-- The spider's four launchers: ARGS rocket [N=100], so many ordered into each as item ghosts. The robots of a standing port
-- bring them (its own robots do not), and it shoots by itself at what comes within 36 cells, nests too. ARGS off: the robots
-- take them all out again, for it boards a rocket only unarmed.
local item, n = ARGS.words[1], tonumber(ARGS.words[2] or 100)
for _, s in pairs(game.surfaces) do
  for _, e in pairs(s.find_entities_filtered{name = "spidertron"}) do
    local inv, plan, want = e.get_inventory(defines.inventory.spider_ammo), {}, 0
    if item == "off" then
      local out = {}
      for i = 1, #inv do if inv[i].valid_for_read then
        out[#out + 1] = {id = {name = inv[i].name}, items = {in_inventory = {{inventory = defines.inventory.spider_ammo, stack = i - 1, count = inv[i].count}}}} want = want + inv[i].count
      end end
      if want > 0 then s.create_entity{name = "item-request-proxy", position = e.position, force = e.force, target = e, modules = {}, removal_plan = out} end
      rcon.print(want .. " rounds ordered out of the launchers of the spider on " .. s.name)
      goto next
    end
    for i = 1, #inv do
      local has = inv[i].valid_for_read and inv[i].count or 0
      if has < n then plan[#plan + 1] = {inventory = defines.inventory.spider_ammo, stack = i - 1, count = n - has} want = want + n - has end
    end
    if want > 0 then
      s.create_entity{name = "item-request-proxy", position = e.position, force = e.force, target = e, modules = {{id = {name = item}, items = {in_inventory = plan}}}}
    end
    rcon.print(want .. " " .. item .. " ordered into the launchers of the spider on " .. s.name)
    ::next::
  end
end
