local s=game.surfaces[1]; local o={}
for _,e in pairs(s.find_entities_filtered{area={{335,225},{350,236}},name={"straight-rail","rail-signal","rail-chain-signal"},limit=6}) do o[#o+1]=e.name.." "..e.position.x..","..e.position.y.." d"..e.direction end
rcon.print(table.concat(o,"\n"))
