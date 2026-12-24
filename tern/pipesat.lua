-- pipes and what they hold in a box X0 Y0 X1 Y1
local w=ARGS.words local s=game.surfaces[1]
for _,e in pairs(s.find_entities_filtered{type={'pipe','pipe-to-ground','storage-tank'},area={{w[1],w[2]},{w[3],w[4]}}}) do local f='' for k,v in pairs(e.get_fluid_contents()) do f=f..' '..k..string.format('%.0f',v) end rcon.print(e.name..' '..math.floor(e.position.x)..','..math.floor(e.position.y)..' d'..e.direction..f) end
