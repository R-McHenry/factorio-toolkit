-- BENCH ONLY (C:\fk\.game\tern-bench): open the technologies and the ground, so the later parts can be tried
local f=game.forces.player; local s=game.surfaces[1]
for _,t in pairs{'automation-2','military','military-2','military-science-pack','oil-gathering','oil-processing','sulfur-processing','plastics','advanced-circuit','chemical-science-pack','battery','explosives','advanced-oil-processing','electric-engine','robotics','construction-robotics','lubricant','processing-unit','low-density-structure','flammables','rocket-fuel','advanced-material-processing','concrete','modules','speed-module','worker-robots-speed-1','rocket-silo','land-mine','engine','fluid-handling','stone-wall','solar-energy','electric-energy-accumulators','research-speed-1','research-speed-2'} do
 local function open(n) local x=f.technologies[n]; if not x then rcon.print('no '..n) return end if x.researched then return end for k in pairs(x.prerequisites) do open(k) end x.researched=true end open(t) end
for _,b in pairs{{-120,-240,320,120},{80,60,230,270}} do
 for x=math.floor(b[1]/32),math.ceil(b[3]/32) do for y=math.floor(b[2]/32),math.ceil(b[4]/32) do s.request_to_generate_chunks({x*32+16,y*32+16},0) end end end
s.force_generate_chunk_requests()
f.chart(s,{{-120,-240},{320,270}})
local n=0 for _,e in pairs(s.find_entities_filtered{type={'tree','simple-entity'},area={{-60,-240},{320,270}}}) do e.destroy() n=n+1 end
rcon.print('trees '..n)
