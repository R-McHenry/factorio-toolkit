-- front.lua TECH ...: the research screen's "to the front": those first, what was queued after them
local f=game.forces.player local q,have={},{}
for _,n in ipairs(ARGS.words) do local t=f.technologies[n] if t and not t.researched then q[#q+1]=n have[n]=true end end
for _,t in ipairs(f.research_queue) do if not have[t.name] and #q<7 then q[#q+1]=t.name end end
f.research_queue=q local o={} for _,t in ipairs(f.research_queue) do o[#o+1]=t.name end rcon.print('queue '..table.concat(o,' '))
