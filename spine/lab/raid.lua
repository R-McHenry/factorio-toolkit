-- where a raid came through: turrets that have killed, enemies near the base by 20-cell square, and what lies destroyed (corpses' ghosts) by 20-cell square
local s=game.surfaces.nauvis
local function sq(p) return math.floor(p.x/20)*20 ..','..math.floor(p.y/20)*20 end
local function show(t,l) local o={} for k,v in pairs(t) do o[#o+1]={k,v} end table.sort(o,function(a,b) return a[2]>b[2] end) local r={} for i=1,math.min(14,#o) do r[i]=o[i][1]..'='..o[i][2] end rcon.print(l..table.concat(r,'  ')) end
local k={} for _,t in pairs(s.find_entities_filtered{name='gun-turret'}) do if t.kills>0 then k[t.position.x..','..t.position.y]=t.kills end end show(k,'turret kills: ')
local e={} for _,u in pairs(s.find_entities_filtered{type='unit',force='enemy',area={{-200,-260},{640,360}}}) do e[sq(u.position)]=(e[sq(u.position)] or 0)+1 end show(e,'enemies: ')
local g={} for _,u in pairs(s.find_entities_filtered{type='entity-ghost'}) do if u.ghost_name~='land-mine' then g[sq(u.position)]=(g[sq(u.position)] or 0)+1 end end show(g,'ghosts: ')
local m={} for _,u in pairs(s.find_entities_filtered{ghost_name='land-mine'}) do m[sq(u.position)]=(m[sq(u.position)] or 0)+1 end show(m,'mine ghosts: ')
