-- BENCH ONLY: ITEM=N... into platform-1's hub
local h=game.surfaces['platform-1'].find_entities_filtered{name='space-platform-hub'}[1] local o={} for k,v in pairs(ARGS.kv) do o[#o+1]=k..' '..h.insert{name=k,count=tonumber(v)} end rcon.print(table.concat(o,', '))
