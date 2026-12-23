-- every piece of ours on a surface and the cells it takes, ghosts dimmed: for lab/picture.py --game FOLDER
local s, t = game.surfaces[ARGS.words[1] or "nauvis"], {}
for _, e in pairs(s.find_entities_filtered{force = "player"}) do
  if e.type ~= "spider-leg" and e.type ~= "construction-robot" and e.type ~= "logistic-robot" and e.type ~= "character" then
    local b, g = e.selection_box, e.name == "entity-ghost"
    t[#t + 1] = (g and "?" or "") .. (g and e.ghost_name or e.name) .. " " .. math.floor(b.left_top.x + .3) .. " " .. math.floor(b.left_top.y + .3) .. " " .. math.ceil(b.right_bottom.x - .3) - 1 .. " " .. math.ceil(b.right_bottom.y - .3) - 1
  end
end
rcon.print(table.concat(t, "\n"))
