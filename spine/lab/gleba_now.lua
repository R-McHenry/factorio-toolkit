-- Gleba's works in a few lines: what each chamber made and burns, made/used of what matters, plants
local s = game.surfaces.gleba local o = {}
for _, e in pairs(s.find_entities_filtered{name = "biochamber"}) do local r = e.get_recipe() o[#o + 1] = (r and r.name or "-") .. " " .. e.products_finished .. " (fuel " .. e.get_fuel_inventory().get_item_count() .. ")" end
rcon.print(string.format("%.3f h chambers: ", game.tick / 216000) .. table.concat(o, ", ")) o = {}
local st = game.forces.player.get_item_production_statistics("gleba")
for _, n in pairs{"spoilage", "nutrients", "bioflux", "pentapod-egg", "biochamber", "jellynut", "yumako", "jelly", "yumako-mash", "yumako-seed", "jellynut-seed", "artificial-yumako-soil", "carbon-fiber", "rocket-fuel", "agricultural-science-pack"} do o[#o + 1] = n .. " " .. st.get_input_count(n) .. "/" .. st.get_output_count(n) end
rcon.print("made/used " .. table.concat(o, ", ")) o = {}
for _, t in pairs(s.find_entities_filtered{name = "agricultural-tower"}) do o[#o + 1] = "tower " .. t.position.x .. " plants " .. #t.owned_plants end
local n = s.find_logistic_network_by_position({-70, -285}, "player")
if n then for _, i in pairs{"jellynut", "yumako", "spoilage", "pentapod-egg", "biochamber", "jellynut-seed", "yumako-seed", "artificial-yumako-soil", "landfill", "carbon-fiber"} do o[#o + 1] = i .. "=" .. n.get_item_count(i) end end
rcon.print("stock " .. table.concat(o, " "))
