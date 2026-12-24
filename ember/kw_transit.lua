-- Upgrade projectiles and firing speed before the asteroid belt.
-- Retain any existing queue and add only technologies with available prerequisites.
local f=game.forces.player
local q,names,seen={},{},{}
local function append(t)
  q[#q+1]=t
  names[#names+1]=t.name
  seen[t.name]=true
end
for _,t in ipairs(f.research_queue or {}) do append(t) end
local function queue(k)
  local t=f.technologies[k]
  if not t or t.researched or not t.enabled or seen[k] or #q>=6 then return end
  for _,pre in pairs(t.prerequisites) do
    if not pre.researched and not seen[pre.name] then return end
  end
  append(t)
end
for _,name in ipairs{'physical-projectile-damage-1','physical-projectile-damage-2','weapon-shooting-speed-1','weapon-shooting-speed-2','worker-robots-speed-1','worker-robots-speed-2','worker-robots-speed-3','worker-robots-speed-4',
  'mining-productivity-1','mining-productivity-2','inserter-capacity-bonus-1','inserter-capacity-bonus-2',
  'inserter-capacity-bonus-3','research-speed-3','research-speed-4','worker-robots-speed-5'} do queue(name) end
if #q>0 then f.research_queue=q end
rcon.print(helpers.table_to_json({tick=game.tick,queued=names}))
