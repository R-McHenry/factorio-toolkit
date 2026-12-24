local e=game.surfaces[1].find_entities_filtered{name="oil-refinery",force="player"}[1]
rcon.print(tostring(e.fluids_count)); local h=e.help and e.help() or '' for l in h:gmatch('[^\n]+') do if l:lower():find('fluid') then rcon.print(l) end end
