-- A platform's timetable, as its schedule screen sets it: ARGS name=P then a stop each, PLANET or
-- PLANET:ITEM>N,ITEM<N,...,quiet>SECONDS,loaded (the hub holds all it asks for; no = in them; all of them hold before it leaves), and last
-- or-ITEM<N, on which it leaves whatever the others say. It repeats for ever.
local kv, p = ARGS.kv, nil
for _, q in pairs(game.forces.player.platforms) do if q.name == kv.name then p = q end end
local records = {}
for _, w in ipairs(ARGS.words) do
  local planet, rest = w:gsub('"', ""):match("^([%w-]+):?(.*)$")     -- a plan line keeps its quotes, a shell drops them
  local conds = {}
  for c in rest:gmatch("[^,]+") do
    local either = c:sub(1, 3) == "or-"
    if either then c = c:sub(4) end
    local item, op, n = c:match("^([%w-]+)([<>])(%d+)$")
    if c == "loaded" then
      conds[#conds + 1] = {type = "all_requests_satisfied", compare_type = "and"}
    elseif item ~= "quiet" then
      local kind = prototypes.fluid[item] and "fluid" or "item"
      conds[#conds + 1] = {type = kind == "fluid" and "circuit" or "item_count", compare_type = "and",      -- a tank wired to the hub
        condition = {first_signal = {type = kind, name = item}, comparator = op, constant = tonumber(n)}}
    else
      conds[#conds + 1] = {type = "inactivity", compare_type = "and", ticks = 60 * tonumber(n)}
    end
    if either then conds[#conds].compare_type = "or" end
  end
  records[#records + 1] = {station = planet, wait_conditions = conds}
end
p.schedule = {current = tonumber(kv.at or 1), records = records}
p.paused = false
local c = p.hub.get_or_create_control_behavior()      -- its speed as signal S beside its stock: a ship's own valves read it
c.read_speed, c.speed_signal = true, {type = "virtual", name = "signal-S"}
rcon.print(p.name .. ": " .. #records .. " stops")
