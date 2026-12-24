-- Reassign idle crushing stations to ice when raw material reserves suffice.
-- Wait for an empty machine and an empty hand before switching any recipe.
-- The left collector remains the permanent ice line. Change no inventories.
local f=game.forces.player
local ship
for _,p in pairs(f.platforms) do if p.name=='Kilnway' then ship=p break end end
local s=ship.surface
local hub=ship.hub.get_inventory(defines.inventory.hub_main)
local out={tick=game.tick,free=hub.count_empty_stacks(),ice=hub.get_item_count('ice')}
local function station(x,kind,item)
  local picker=s.find_entity('asteroid-collector',{x+.5,-10.5})
  local hand=s.find_entity('inserter',{x+.5,-8.5})
  local crusher=s.find_entity('crusher',{x+.5,-6.5})
  if not (picker and hand and crusher) then return {offline=true} end
  local amount=hub.get_item_count(item)
  local recipe=crusher.get_recipe()
  local current=(recipe and recipe.name=='oxide-asteroid-crushing') and 'oxide' or kind
  local target=current
  if amount>475 then target='oxide' elseif amount<245 then target=kind end
  if ARGS.words[1]=='normal' then target=kind end
  picker.set_filter(1,target..'-asteroid-chunk')
  local result={held=amount,was=current,want=target}
  if target~=current and not hand.held_stack.valid_for_read then
    -- A filter change lets the last two chunks run through. Leave
    -- the collector's old stacks in place for the next changeover.
    local entry=crusher.get_inventory(defines.inventory.crafter_input or defines.inventory.assembling_machine_input)
    local exit=crusher.get_inventory(defines.inventory.crafter_output or defines.inventory.assembling_machine_output)
    if entry.is_empty() and exit.is_empty() and crusher.crafting_progress==0 then
      local key=target..'-asteroid-crushing'
      crusher.set_recipe(key)
      if crusher.get_recipe() and crusher.get_recipe().name==key then current=target end
    end
  end
  hand.set_filter(1,target..'-asteroid-chunk')
  result.active=current
  return result
end
out.metal=station(0,'metallic','iron-ore')
out.carbon=station(3,'carbonic','carbon')
rcon.print(helpers.table_to_json(out))
