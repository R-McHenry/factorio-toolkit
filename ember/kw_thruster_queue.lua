-- Reorder the existing queue when the white science line is ready.
-- Preserve the current purple research and its accumulated progress.
local f=game.forces.player
local nextTech=f.technologies['space-platform-thruster']
local q={nextTech}
for _,t in ipairs(f.research_queue or {}) do
  if t.name~=nextTech.name and not t.researched then q[#q+1]=t end
end
if not nextTech.researched then f.research_queue=q end
local after={}
for _,t in ipairs(f.research_queue or {}) do after[#after+1]=t.name end
rcon.print(helpers.table_to_json({queue=after,tick=game.tick}))
