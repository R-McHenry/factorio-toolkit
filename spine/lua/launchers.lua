-- The spider's four launchers. game --file lua/launchers.lua WORD ...
--   rocket [N=100]   so many ordered into each as item ghosts; the robots of a standing port bring them, its own do not
--   hold | fire      the two switches of its window: whether it shoots by itself at what comes near
local word, n = ARGS.words[1], tonumber(ARGS.words[2] or 100)
for _, s in pairs(game.surfaces) do
  for _, e in pairs(s.find_entities_filtered{name = "spidertron"}) do
    local inv = e.get_inventory(defines.inventory.spider_ammo)
    if word == "hold" or word == "fire" then
      e.vehicle_automatic_targeting_parameters = {auto_target_without_gunner = word == "fire", auto_target_with_gunner = word == "fire"}
      rcon.print("spider on " .. s.name .. " told to " .. word .. ", " .. inv.get_item_count() .. " aboard its launchers")
    else
      local plan, want = {}, 0
      for i = 1, #inv do
        local has = inv[i].valid_for_read and inv[i].count or 0
        if has < n then plan[#plan + 1] = {inventory = defines.inventory.spider_ammo, stack = i - 1, count = n - has} want = want + n - has end
      end
      if want > 0 then
        s.create_entity{name = "item-request-proxy", position = e.position, force = e.force, target = e, modules = {{id = {name = word}, items = {in_inventory = plan}}}}
      end
      rcon.print(want .. " " .. word .. " ordered into the launchers of the spider on " .. s.name)
    end
  end
end
