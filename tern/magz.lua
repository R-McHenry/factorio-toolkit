-- BENCH ONLY: N magazines into platform-1's hub
local s=game.surfaces['platform-1'] rcon.print('in '..s.find_entities_filtered{name='space-platform-hub'}[1].insert{name='firearm-magazine',count=tonumber(ARGS.words[1])})
