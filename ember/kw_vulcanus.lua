-- Queue discovery as soon as thrusters finish. Retain paused work.
local f=game.forces.player
assert(f.technologies['space-platform-thruster'].researched)
local nextTech=f.technologies['planet-discovery-vulcanus']
local q={nextTech}
for _,t in ipairs(f.research_queue or {}) do
  if t.name~=nextTech.name and not t.researched then q[#q+1]=t end
end
if not nextTech.researched then f.research_queue=q end
local after={}
for _,t in ipairs(f.research_queue or {}) do after[#after+1]=t.name end
rcon.print(helpers.table_to_json({queue=after,tick=game.tick}))
