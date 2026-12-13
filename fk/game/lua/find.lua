local function find(n, x, y, ghost_ok)
  local a = {{x + 0.1, y + 0.1}, {x + 0.9, y + 0.9}}
  for _, e in pairs(s.find_entities_filtered{name = n, area = a}) do
    if e.valid then return e, false end
  end
  if ghost_ok then
    for _, e in pairs(s.find_entities_filtered{ghost_name = n, area = a}) do
      if e.valid then return e, true end
    end
  end
  return nil, false
end
