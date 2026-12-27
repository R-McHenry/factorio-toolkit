-- the fuel limit on the two plants, which is the ship's speed (what a player sets in their windows). ARGS: surface N
local s=game.surfaces[ARGS.words[1]] local n=tonumber(ARGS.words[2]) local c=0
for _,e in pairs(s.find_entities_filtered{name="chemical-plant"}) do local cb=e.get_control_behavior()
  if cb and cb.circuit_condition and cb.circuit_condition.first_signal and cb.circuit_condition.first_signal.type=="fluid" then local q=cb.circuit_condition q.constant=n cb.circuit_condition=q c=c+1 end end
rcon.print("fuel limit "..n.." on "..c)
