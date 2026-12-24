local s=game.surfaces[ARGS.words[1]] local p local x0,y0,x1,y1=ARGS.words[2]:match('([^,]+),([^,]+),([^,]+),([^,]+)') local a={{tonumber(x0),tonumber(y0)},{tonumber(x1),tonumber(y1)}}
local o={} for _,e in pairs(s.find_entities_filtered{name='entity-ghost',area=a}) do o[#o+1]=e.ghost_name:sub(1,14)..' '..math.floor(e.position.x)..','..math.floor(e.position.y) end rcon.print(#o..' ghosts: '..table.concat(o,'; '))
local r={} for _,e in pairs(s.find_entities_filtered{type='construction-robot'}) do r[#r+1]=math.floor(e.position.x)..','..math.floor(e.position.y)..'e'..math.floor(e.energy/1000) end rcon.print('robots '..table.concat(r,' '))
local d={} for _,e in pairs(s.find_entities_filtered{to_be_deconstructed=true,area=a}) do d[e.name]=(d[e.name] or 0)+1 end rcon.print(serpent.line(d))
