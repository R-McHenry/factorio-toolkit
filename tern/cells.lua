-- the reactor's fuel: what burns, what lies in it, and every cell in chests, hands and robots about
local s=game.surfaces[1]
for _,e in pairs(s.find_entities_filtered{type='reactor'}) do local b=e.burner
  rcon.print(e.position.x..','..e.position.y..' '..math.floor(e.temperature)..'C burning '..(b.currently_burning and b.currently_burning.name.name or 'nothing')..' left MJ '..math.floor(b.remaining_burning_fuel/1e6)..' fuel '..b.inventory.get_item_count()) end
local n=0 for _,net in pairs(game.forces.player.logistic_networks['nauvis'] or {}) do n=n+net.get_item_count('uranium-fuel-cell') end
rcon.print('in networks '..n)
for _,e in pairs(s.find_entities_filtered{type={'container','logistic-container','inserter','spider-vehicle'},force='player'}) do
  local c=0 if e.type=='inserter' then if e.held_stack.valid_for_read and e.held_stack.name=='uranium-fuel-cell' then c=1 end else c=e.get_item_count('uranium-fuel-cell') end
  if c>0 then rcon.print(e.name..' '..e.position.x..','..e.position.y..' '..c) end end
