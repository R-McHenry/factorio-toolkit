-- hands in a box: what they hold, where they pick and drop, their filters
local w={} for i=1,4 do w[i]=tonumber(ARGS.words[i]) end
for _,e in pairs(game.surfaces.nauvis.find_entities_filtered{type='inserter',area={{w[1],w[2]},{w[3],w[4]}}}) do local h=e.held_stack local f='' for i=1,e.filter_slot_count do local q=e.get_filter(i) if q then f=f..' '..(type(q)=='table' and tostring(q.name) or tostring(q)) end end
rcon.print(e.name..' '..(e.position.x-0.5)..','..(e.position.y-0.5)..' held='..(h.valid_for_read and h.name or '-')..' pick='..(e.pickup_target and e.pickup_target.name or 'none')..' drop='..(e.drop_target and e.drop_target.name or 'none')..' filt='..tostring(e.use_filters)..f) end
