local e=game.surfaces.aquilo.find_entities_filtered{name="spidertron"}[1] local n=0
for _,q in pairs({{"fission-reactor-equipment",0,0},{"personal-roboport-equipment",4,0},{"personal-roboport-equipment",6,0}}) do local r=e.grid.put{name=q[1],position={q[2],q[3]}} if r then r.energy=r.max_energy if r.type=="energy-shield-equipment" then r.shield=r.max_shield end n=n+1 end end rcon.print(n)
