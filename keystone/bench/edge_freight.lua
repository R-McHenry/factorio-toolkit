-- the bench only: the freight as stand-ins, and home's top-up of the spares. ARGS: surface start|out|back|home [spares json]
local s=game.surfaces[ARGS.words[1]] local h=s.platform.hub.get_inventory(defines.inventory.hub_main)
local what=ARGS.words[2] local o={}
local function take(n) return h.remove{name=n,count=1000000} end
if what=="out" then o.took=take("copper-plate") take("steel-plate") o.loaded=h.insert{name="steel-plate",count=10000} end          -- 100 slots to Aquilo
if what=="back" then o.took=take("steel-plate") o.loaded=h.insert{name="copper-plate",count=1000} end          -- 10 slots home
if what=="home" then o.took=take("copper-plate") o.loaded=0
  if ARGS.words[3] then local want=helpers.json_to_table(ARGS.words[3]) o.topped={}                            -- every fifth trip
    for n,c in pairs(want) do local miss=c-h.get_item_count(n) if miss>0 then o.topped[n]=h.insert{name=n,count=miss} end end end end
o.free=h.count_empty_stacks() o.slots=#h
rcon.print(helpers.table_to_json(o))
