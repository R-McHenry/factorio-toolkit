-- reading: every technology with what must come before it and which recipes it opens, a line each, and the recipes open from the start
for n, t in pairs(game.forces.player.technologies) do local p, r = {}, {} for k in pairs(t.prerequisites) do p[#p + 1] = k end
  for _, e in pairs(t.prototype.effects) do if e.type == "unlock-recipe" then r[#r + 1] = e.recipe end end rcon.print("T " .. n .. " | " .. table.concat(p, " ") .. " | " .. table.concat(r, " ")) end
local o = {} for n, r in pairs(prototypes.recipe) do if r.enabled then o[#o + 1] = n end end rcon.print("START " .. table.concat(o, " "))
