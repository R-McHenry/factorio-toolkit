-- BENCH ONLY: Vulcanus' base ground free of rocks, its techs known, and what the first landing holds in a chest of the network's

local f=game.forces.player for _,t in pairs{'planet-discovery-vulcanus','foundry','tungsten-carbide','calcite-processing','big-mining-drill','tungsten-steel','metallurgic-science-pack','logistic-system','speed-module','low-density-structure'} do if f.technologies[t] then f.technologies[t].researched=true end end rcon.print('ok')
