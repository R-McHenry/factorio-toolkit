-- What the studies named still ask in packs, with all that must come before them, against the store.   need.lua TECH TECH ...
local f=game.forces.player local goal=ARGS.words
local seen,sum,list={}, {}, {}
local function go(n) if seen[n] then return end seen[n]=true local t=f.technologies[n] if not t then rcon.print("no "..n) return end if t.researched then return end for p in pairs(t.prerequisites) do go(p) end list[#list+1]=n.."("..t.research_unit_count..")" for _,i in pairs(t.research_unit_ingredients) do sum[i.name]=(sum[i.name] or 0)+i.amount*t.research_unit_count end end
for _,g in pairs(goal) do go(g) end
rcon.print(table.concat(list," ")) local s=game.surfaces.nauvis local st=f.get_item_production_statistics(s)
for k,v in pairs(sum) do local have=0 for _,n in pairs(f.logistic_networks.nauvis or {}) do have=have+n.get_item_count(k) end rcon.print(string.format("%s needs %d, in store %d, eaten per hour (10h) %.0f",k,v,have,60*st.get_flow_count{name=k,category="output",precision_index=defines.flow_precision_index.ten_hours})) end
