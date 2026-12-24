-- the bench only: every silo of nauvis has the parts of its next rocket
for _, e in pairs(game.surfaces.nauvis.find_entities_filtered{name = "rocket-silo"}) do if e.rocket_parts and e.rocket_parts < 45 and e.rocket_silo_status == defines.rocket_silo_status.building_rocket then e.rocket_parts = 45 end end rcon.print("parts")
