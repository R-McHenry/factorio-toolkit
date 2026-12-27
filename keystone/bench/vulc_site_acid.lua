-- the bench only. ARGS: cut|give -- the pumpjacks switched off and on
local s = game.planets.vulcanus.surface
for _, e in pairs(s.find_entities_filtered{name = "pumpjack"}) do e.disabled_by_script = ARGS.words[1] == "cut" end
rcon.print("acid " .. ARGS.words[1])
