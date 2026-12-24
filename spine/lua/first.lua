-- Studies dragged to the front of the queue, as the research screen lets one do; the rest keep their order behind them.   first.lua TECH…
local f, front, seen = game.forces.player, {}, {}
for _, n in ipairs(ARGS.words) do
  local t = f.technologies[n]
  if t and not t.researched then front[#front + 1] = n seen[n] = true end
end
for _, t in ipairs(f.research_queue) do
  if not seen[t.name] and #front < 7 then front[#front + 1] = t.name end
end
f.research_queue = front
local now = {}
for _, t in ipairs(f.research_queue) do now[#now + 1] = t.name end
rcon.print(table.concat(now, " "))
