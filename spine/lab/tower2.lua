-- bench: gives plots of the tower more and more soil and sees which it plants: ARGS x y
local s = game.surfaces.gleba
local x, y = tonumber(ARGS.words[1]), tonumber(ARGS.words[2])
local done = 0
local shapes = {{{0, 0}, {1, 0}, {0, 1}, {1, 1}}, {{0, 0}, {-1, 0}, {0, -1}, {-1, -1}}, {{0, 0}, {1, 0}, {-1, 0}, {0, 1}, {0, -1}}, {{-1, -1}, {0, -1}, {1, -1}, {-1, 0}, {0, 0}, {1, 0}, {-1, 1}, {0, 1}, {1, 1}}}
local out = {}
for i = -3, 3 do for j = -3, 3 do if (i ~= 0 or j ~= 0) and done < 12 then
  local ok = true
  for a = -1, 1 do for b = -1, 1 do local n = s.get_tile(x + 3 * i + a, y + 3 * j + b).name if n ~= "wetland-yumako" and n ~= "artificial-yumako-soil" then ok = false end end end
  if ok then
    local sh = shapes[done % 4 + 1] local set = {}
    for a = -1, 1 do for b = -1, 1 do set[#set + 1] = {name = "wetland-yumako", position = {x + 3 * i + a, y + 3 * j + b}} end end
    s.set_tiles(set) set = {}
    for _, q in ipairs(sh) do set[#set + 1] = {name = "artificial-yumako-soil", position = {x + 3 * i + q[1], y + 3 * j + q[2]}} end
    s.set_tiles(set)
    out[#out + 1] = (x + 3 * i) .. "," .. (y + 3 * j) .. "=" .. #sh
    done = done + 1
  end
end end end
rcon.print(table.concat(out, " "))
