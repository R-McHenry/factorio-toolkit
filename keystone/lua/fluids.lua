-- every pipe end, tank and pumpjack with its fluid: x,y name dir fluid amount; "dry" where there is none. Args: none
local out={}
for _,e in pairs(game.surfaces.nauvis.find_entities_filtered{name={"pipe-to-ground","storage-tank","pumpjack","offshore-pump"},force="player"}) do
  local s=""
  for k,v in pairs(e.get_fluid_contents()) do s=s..k.."="..string.format("%.1f",v).." " end
  if s=="" then s="dry" end
  if e.name=="pumpjack" and e.mining_target then s=s.." yield "..math.floor(e.mining_target.amount/3000).."%" end
  out[#out+1]=e.position.x..","..e.position.y.." "..e.name.." d"..e.direction.." "..s
end
rcon.print(table.concat(out,"\n"))
