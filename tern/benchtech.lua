-- BENCH ONLY: later research, to look at later parts
local f=game.forces.player for _,n in ipairs{"processing-unit","low-density-structure","rocket-fuel","construction-robotics","logistic-robotics","rocket-silo"} do local t=f.technologies[n] if t then t.researched=true end end rcon.print("ok")
