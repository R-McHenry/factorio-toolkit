-- The charted map (X22): which of the surface's chunks the force has charted.
-- Replies JSON {tick, surface, force, players, connected, chunks, generated, charted,
-- box = {x0, y0, x1, y1} (the chunks the game holds), rows}: one string for each row of chunks
-- from y0 down, a character a chunk from x0: '#' charted, '.' generated and not charted, ':' a
-- chunk the game holds and has not finished generating, ' ' none.
local s = game.get_surface(@SURFACE@)
local f = game.forces[@FORCE@]
if not s or not f then
  rcon.print(helpers.table_to_json({err = 'no surface or force'}))
  return
end
local x0, y0, x1, y1 = nil, nil, nil, nil
local state, held, generated, charted = {}, 0, 0, 0
for c in s.get_chunks() do
  held = held + 1
  if not x0 or c.x < x0 then x0 = c.x end
  if not x1 or c.x > x1 then x1 = c.x end
  if not y0 or c.y < y0 then y0 = c.y end
  if not y1 or c.y > y1 then y1 = c.y end
  local mark = ':'
  if s.is_chunk_generated({c.x, c.y}) then
    generated = generated + 1
    mark = '.'
  end
  if f.is_chunk_charted(s, {c.x, c.y}) then
    charted = charted + 1
    mark = '#'
  end
  state[c.x .. ',' .. c.y] = mark
end
local rows = {}
if x0 then
  for y = y0, y1 do
    local row = {}
    for x = x0, x1 do row[#row + 1] = state[x .. ',' .. y] or ' ' end
    rows[#rows + 1] = table.concat(row)
  end
end
local on = 0
for _, p in pairs(f.players) do if p.connected then on = on + 1 end end
rcon.print(helpers.table_to_json({tick = game.tick, surface = s.name, force = f.name,
  players = #f.players, connected = on, chunks = held, generated = generated, charted = charted,
  box = x0 and {x0, y0, x1, y1} or nil, rows = rows}))
