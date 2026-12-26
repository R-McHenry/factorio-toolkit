-- As route3.lua, with `or` in a stop's list (what follows is a second way to be done there), and a round changed under way goes on to the stop it was making for.
-- As route.lua, and short=ITEM>N: with so many aboard she leaves home all the same once nothing has moved for ten minutes. Three thousand cryogenic packs in the hold, and there was no room for the 6,400 rockets she waited for (hour 124 to 136).
-- A platform's timetable, as its schedule screen sets it: ARGS name=P then a stop each, PLANET or
-- PLANET:ITEM>N,ITEM<N,...,quiet>SECONDS,loaded (the hub holds all it asks for; no = in them; all of them hold before it leaves). It repeats for ever.
-- keeps: nothing is unloaded at this stop. A landing pad asks for its own planet's parts for ever, and takes them out of a hold on its way to another.
-- home=ITEM<N: with fewer than that aboard it stays till nothing has moved for a minute, fifteen at most, and goes straight to the first stop. (Spine's three minutes sent her off with half of Fulgora's second trip still in the hold, and over Nauvis she waited ten hours for boilers that stood below.) N is two legs' worth: a
-- far stop never waits for rounds, since nothing there makes any.
local kv, p = ARGS.kv, nil
for _, q in pairs(game.forces.player.platforms) do if q.name == kv.name then p = q end end
local records, low = {}, nil
if kv.home then
  local item, n = kv.home:gsub('"', ""):match("^([%w-]+)<(%d+)$")
  low = function(how) return {type = "item_count", compare_type = how, condition = {first_signal = {type = "item", name = item}, comparator = "<", constant = tonumber(n)}} end
end
for _, w in ipairs(ARGS.words) do
  local planet, rest = w:gsub('"', ""):match("^([%w-]+):?(.*)$")     -- a plan line keeps its quotes, a shell drops them
  local conds, keeps = {}, false local OR = false
  for c in rest:gmatch("[^,]+") do
    local item, op, n = c:match("^([%w-]+)([<>])(%d+)$")
    if c == "or" then OR = true
    elseif c == "keeps" then keeps = true
    elseif c == "loaded" then
      conds[#conds + 1] = {type = "all_requests_satisfied", compare_type = "and"}
    elseif item ~= "quiet" then
      local kind = prototypes.fluid[item] and "fluid" or "item"
      conds[#conds + 1] = {type = kind == "fluid" and "circuit" or "item_count", compare_type = "and",      -- a tank wired to the hub
        condition = {first_signal = {type = kind, name = item}, comparator = op, constant = tonumber(n)}}
    else
      conds[#conds + 1] = {type = "inactivity", compare_type = "and", ticks = 60 * tonumber(n)}
    end
    if OR and c ~= "or" then conds[#conds].compare_type = "or" OR = false end
  end
  if low and #records > 0 then conds[#conds + 1] = low("or") conds[#conds + 1] = {type = "inactivity", compare_type = "and", ticks = 3600} conds[#conds + 1] = low("or") conds[#conds + 1] = {type = "time", compare_type = "and", ticks = 54000} end
  if #records == 0 and kv.short then local item, n = kv.short:gsub('"', ""):match("^([%w-]+)>(%d+)$")
    conds[#conds + 1] = {type = "item_count", compare_type = "or", condition = {first_signal = {type = "item", name = item}, comparator = ">", constant = tonumber(n)}}
    conds[#conds + 1] = {type = "inactivity", compare_type = "and", ticks = 36000} end
  records[#records + 1] = {station = planet, wait_conditions = conds, allows_unloading = not keeps}
end
local old = p.schedule p.schedule = {current = tonumber(kv.at or (old and #old.records == #records and old.current) or 1), records = records}      -- the same round goes on where it was
local s = p.get_schedule()
s.clear_interrupts()
if low then s.add_interrupt{name = "home", conditions = {low("and")}, targets = {{station = records[1].station, wait_conditions = records[1].wait_conditions}}} end
p.paused = false
local c = p.hub.get_or_create_control_behavior()      -- its speed as signal S beside its stock: a ship's own valves read it
c.read_speed, c.speed_signal = true, {type = "virtual", name = "signal-S"}
rcon.print(p.name .. ": " .. #records .. " stops")
