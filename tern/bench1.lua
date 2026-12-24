-- BENCH ONLY: no enemies, so what stops is a fault of the design
local s=game.surfaces[1]; game.map_settings.enemy_expansion.enabled=false
local n=0 for _,e in pairs(s.find_entities_filtered{force='enemy'}) do e.destroy() n=n+1 end
local m=s.map_gen_settings m.autoplace_controls['enemy-base']={frequency=0,size=0,richness=0} s.map_gen_settings=m
rcon.print('gone '..n)
