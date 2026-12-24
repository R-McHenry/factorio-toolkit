-- guns: kills and damage each, those that fired
local t={} for _,e in pairs(game.surfaces[1].find_entities_filtered{type='ammo-turret',force='player'}) do if e.kills and e.kills>0 or (e.damage_dealt or 0)>0 then t[#t+1]=math.floor(e.position.x)..','..math.floor(e.position.y)..'='..e.kills end end rcon.print('fired: '..table.concat(t,' '))
