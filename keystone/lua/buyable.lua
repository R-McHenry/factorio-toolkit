-- reading: technologies open to the packs named (all their ingredients among them, all prerequisites researched), with units and time. ARGS PACK...  (short names)
local ok={} for _,w in ipairs(ARGS.words) do ok[w.."-science-pack"]=true end local o={}
for n,t in pairs(game.forces.player.technologies) do if not t.researched and t.enabled and not t.prototype.hidden then local good=#t.research_unit_ingredients>0 for _,i in pairs(t.research_unit_ingredients) do if not ok[i.name] then good=false end end
 if good then local open=true for _,p in pairs(t.prerequisites) do if not p.researched then open=false end end o[#o+1]=(open and "" or "(")..n.." "..t.research_unit_count.."x"..(t.research_unit_energy/60)..(open and "" or ")") end end end
table.sort(o) rcon.print(table.concat(o,", "))
