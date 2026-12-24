local o={} for n,p in pairs(prototypes.item) do if p.weight and p.weight>0 then o[#o+1]=n.." "..p.weight.." "..p.stack_size end end rcon.print(table.concat(o,"\n"))
