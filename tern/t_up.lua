-- BENCH: the four hands made fast
local s=game.surfaces.nauvis for _,q in ipairs{{88,25},{87,25},{91,25},{90,25}} do local e=s.find_entity("inserter",{q[1]+.5,q[2]+.5}) if e then e.order_upgrade{target="fast-inserter",force="player"} end end rcon.print("ordered")
