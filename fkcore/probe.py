"""``fk inspect``: what stands in an area, one line per entity, as the game has it now.

exp10 (12-05): the run wrote some 25 read-only Lua files to see this (``area.lua``, ``belts.lua``,
``ac.lua``, ``plastic.lua``, ``req.lua``, ``storage.lua``, ``cellghosts.lua``, ``chk*.lua`` ...).
``fk look`` judges an area against the design and ``fk walk`` follows one machine's belts; this
says plainly what each entity of the force is doing: a crafter's recipe, state, input, output and
how many it made; a belt's lanes; a fluid connection with nothing on it (``unconnected``); a hand's held item, pickup and drop; a chest's contents, a
requester's requests, a storage chest's filter; a pole's network; a drill's ore; fluids; a ghost
(``ghost NAME``) with what its insert plan asks for; an order to take it up (``DECON``); items
robots are bringing (``coming``). ``--count`` folds the lines into a census (name, recipe or ore,
state: how many), ``--ghosts`` counts the ghosts by name against the network's stock. Reads only.
"""

import json
import os

#: never listed: the ground, the air, and what has no state of its own
SKIP_TYPES = ("resource", "tree", "simple-entity", "cliff", "fish", "corpse", "character-corpse",
              "item-request-proxy", "construction-robot", "logistic-robot", "combat-robot",
              "highlight-box", "speech-bubble", "explosion", "smoke-with-trigger", "particle-source",
              "projectile", "beam", "stream", "sticker", "fire", "deconstructible-tile-proxy",
              "tile-ghost", "character", "rail-remnants", "lightning", "plant", "spider-leg")

CRAFTERS = ("assembling-machine", "furnace", "rocket-silo")
BELTS = ("transport-belt", "underground-belt", "splitter", "loader", "loader-1x1", "linked-belt")


def _q(text):
    return json.dumps(str(text))


def _lua_list(values):
    return "{" + ", ".join(_q(v) for v in values) + "}"


def lua_read(surface, force, area, tag, names=(), types=(), light=False):
    """Lua that reads the force's entities in ``area`` (x0, y0, x1, y1; None: the whole surface)
    into ``fk5/<tag>.json`` as ``{tick, rows, stock}`` and replies with the row count. ``light``
    leaves contents out (the census). ``names`` / ``types`` keep those only (a ghost by what it
    will be). ``stock``: the network's count of every item a listed ghost needs."""
    where = "" if area is None else (
        f"area = {{{{{area[0]}, {area[1]}}}, {{{area[2]}, {area[3]}}}}}, ")
    return f"""
local s, f = game.get_surface({_q(surface)}), game.forces[{_q(force)}]
if not s or not f then rcon.print('no surface or force') return end
local LIGHT = {"true" if light else "false"}
local skip, want_n, want_t = {{}}, {{}}, {{}}
for _, t in pairs({_lua_list(SKIP_TYPES)}) do skip[t] = true end
for _, t in pairs({_lua_list(names)}) do want_n[t] = true end
for _, t in pairs({_lua_list(types)}) do want_t[t] = true end
local any_n, any_t = next(want_n) ~= nil, next(want_t) ~= nil
local st = {{}}
for k, v in pairs(defines.entity_status) do st[v] = k end
local I = defines.inventory
local function add(c, inv)
  if not inv then return c end
  for _, x in pairs(inv.get_contents()) do c = c or {{}} c[x.name] = (c[x.name] or 0) + x.count end
  return c
end
local CRAFT = {{['assembling-machine'] = true, furnace = true, ['rocket-silo'] = true}}
local BELT = {{['transport-belt'] = true, ['underground-belt'] = true, splitter = true, loader = true, ['loader-1x1'] = true, ['linked-belt'] = true}}
local rows, need = {{}}, {{}}
for _, e in pairs(s.find_entities_filtered{{{where}force = f}}) do
  local t = e.type
  local ghost = t == 'entity-ghost'
  local n = ghost and e.ghost_name or e.name
  local tt = ghost and e.ghost_type or t
  if not skip[t] and (not any_n or want_n[n]) and (not any_t or want_t[tt]) then
    local row = {{n = n, t = tt, x = e.position.x, y = e.position.y}}
    if ghost then row.g = true end
    if e.to_be_deconstructed() then row.dec = true end
    local ok, v = pcall(function() return e.status end)
    if ok and v and not ghost then row.st = st[v] end
    if CRAFT[tt] then
      local okr, r = pcall(function() return e.get_recipe() end)
      if okr and r then row.rc = r.name
      elseif not ghost and tt == 'furnace' and e.previous_recipe then
        local pr = e.previous_recipe.name
        row.rc = type(pr) == 'string' and pr or (pr and pr.name)
      end
    elseif tt == 'mining-drill' and not ghost and e.mining_target then row.rc = e.mining_target.name end
    if ghost then
      local ip = e.ghost_prototype.items_to_place_this
      if ip and ip[1] then need[ip[1].name] = true end
      local okp, plan = pcall(function() return e.insert_plan end)
      if okp and plan then
        for _, p in pairs(plan) do
          local c = 0
          for _, sp in pairs((p.items or {{}}).in_inventory or {{}}) do c = c + (sp.count or 1) end
          row.ip = row.ip or {{}}
          row.ip[p.id.name] = (row.ip[p.id.name] or 0) + c
        end
      end
    elseif not LIGHT then
      if CRAFT[tt] then
        row.done = e.products_finished
        row.inp = add(nil, e.get_inventory(I.crafter_input or I.assembling_machine_input))
        row.out = add(nil, e.get_inventory(I.crafter_output or I.assembling_machine_output))
        row.mod = add(nil, e.get_inventory(I.crafter_modules or I.assembling_machine_modules))
      elseif BELT[tt] then
        row.d = e.direction
        local ln = {{}}
        for i = 1, e.get_max_transport_line_index() do ln[i] = add(nil, e.get_transport_line(i)) or {{}} end
        row.ln = ln
        if tt == 'underground-belt' then row.ug = e.belt_to_ground_type end
      elseif tt == 'inserter' then
        if e.held_stack and e.held_stack.valid_for_read then row.hs = e.held_stack.name end
        row.pk = {{e.pickup_position.x, e.pickup_position.y}}
        row.dp = {{e.drop_position.x, e.drop_position.y}}
        if e.use_filters then
          local fl = {{}}
          for i = 1, e.filter_slot_count do local x = e.get_filter(i) if x then fl[#fl + 1] = x.name or tostring(x) end end
          row.flt = fl
        end
      elseif tt == 'electric-pole' then
        row.net = e.electric_network_id
      else
        local c
        for i = 1, (e.get_max_inventory_index() or 0) do
          local okI, inv = pcall(function() return e.get_inventory(i) end)
          if okI then c = add(c, inv) end
        end
        row.it = c
      end
      if tt == 'logistic-container' then
        local mode = e.prototype.logistic_mode
        row.lm = mode
        if mode == 'requester' or mode == 'buffer' then
          local okS, secs = pcall(function() return e.get_logistic_sections().sections end)
          if okS then
            for _, sec in pairs(secs) do
              if sec.active ~= false then
                for i = 1, sec.filters_count do
                  local fl = sec.get_slot(i)
                  if fl and fl.value and fl.value.name then
                    row.req = row.req or {{}}
                    row.req[fl.value.name] = (row.req[fl.value.name] or 0) + (fl.min or 0)
                  end
                end
              end
            end
          end
        elseif mode == 'storage' then
          local okF, sf = pcall(function() return e.storage_filter end)
          if okF and sf then row.sf = sf.name and (type(sf.name) == 'string' and sf.name or sf.name.name) or tostring(sf) end
        end
      end
      local nbox, conns, fl = 0, nil, nil
      local okc, fc = pcall(function() return e.get_fluid_contents() end)
      local new = pcall(function() return e.get_fluid_box_pipe_connections end)
      if okc and fc and new then
        if next(fc) then fl = fc end
        nbox = e.fluids_count or 0
        conns = function(i) return e.get_fluid_box_pipe_connections(i) end
      else
        local okf, fb = pcall(function() return e.fluidbox end)
        if okf and fb and #fb > 0 then
          for i = 1, #fb do local b = fb[i] if b then fl = fl or {{}} fl[b.name] = (fl[b.name] or 0) + b.amount end end
          nbox = #fb
          conns = function(i) return fb.get_pipe_connections(i) end
        end
      end
      row.fl = fl
      if conns and tt ~= 'pipe' then
        for i = 1, nbox do
          local okp, cs = pcall(conns, i)
          if okp and cs then
            for _, pc in pairs(cs) do
              if pc.connection_type == 'normal' and not pc.target and pc.target_position then
                row.open = row.open or {{}}
                row.open[#row.open + 1] = {{i, pc.flow_direction, pc.target_position.x, pc.target_position.y}}
              end
            end
          end
        end
      end
      local okq, px = pcall(function() return e.item_request_proxy end)
      if okq and px then
        for _, p in pairs(px.insert_plan or {{}}) do
          local c = 0
          for _, sp in pairs((p.items or {{}}).in_inventory or {{}}) do c = c + (sp.count or 1) end
          row.rq = row.rq or {{}}
          row.rq[p.id.name] = (row.rq[p.id.name] or 0) + c
        end
      end
    end
    rows[#rows + 1] = row
  end
end
local stock = {{}}
for item in pairs(need) do
  local c = 0
  for _, net in pairs((f.logistic_networks or {{}})[s.name] or {{}}) do c = c + net.get_item_count(item) end
  stock[item] = c
end
helpers.write_file('fk5/{tag}.json', helpers.table_to_json({{tick = game.tick, rows = rows, stock = stock}}), false)
rcon.print(#rows)
"""


def read(r, surface, force, area, names=(), types=(), light=False, tag="inspect"):
    """-> the read (one game call, file through script-output)."""
    from . import link
    tag = f"{tag}-{os.getpid()}"
    return link.read_output(r, lua_read(surface, force, area, tag, names, types, light), tag,
                            "inspect read", keep=False)


#: 2.0's 16 directions; belts and hands use the four
DIRS = {0: "north", 4: "east", 8: "south", 12: "west", 2: "northeast", 6: "southeast",
        10: "southwest", 14: "northwest"}


def _n(v):
    return f"{round(v, 2):g}" if isinstance(v, (int, float)) else str(v)


def _xy(x, y):
    return f"{_n(x)},{_n(y)}"


def _items(d):
    if not d or not isinstance(d, dict):
        return ""
    return " ".join(f"{k}={_n(round(v, 1) if isinstance(v, float) else v)}"
                    for k, v in sorted(d.items(), key=lambda kv: (-kv[1], kv[0])))


def _list(v):
    """Lua's empty table comes back as {} and an array as a list or a dict keyed 1..n."""
    if isinstance(v, dict):
        return [v[k] for k in sorted(v, key=lambda k: int(k))] if v else []
    return list(v or [])


def line(row):
    """One entity as a line: ``NAME @X,Y [recipe] state | parts``."""
    head = ("ghost " if row.get("g") else "") + f"{row['n']} @{_xy(row['x'], row['y'])}"
    if row.get("rc"):
        head += f" [{row['rc']}]"
    if row.get("st"):
        head += f" {row['st']}"
    if row.get("dec") and row.get("st") != "marked_for_deconstruction":
        head += " DECON"
    parts = []
    if row.get("ip"):
        parts.append(f"asks {_items(row['ip'])}")
    if row.get("inp"):
        parts.append(f"in {_items(row['inp'])}")
    if row.get("out"):
        parts.append(f"out {_items(row['out'])}")
    if row.get("done") is not None and row["t"] in CRAFTERS:
        parts.append(f"made {row['done']}")
    if row.get("mod"):
        parts.append(f"modules {_items(row['mod'])}")
    if "ln" in row:
        lanes = _list(row["ln"])
        lt = " ".join(f"L{i + 1} {_items(c) or '-'}" for i, c in enumerate(lanes))
        parts.append(f"{DIRS.get(row.get('d'), row.get('d'))}" + (f" {row['ug']}" if row.get("ug") else "")
                     + (f" {lt}" if any(lanes) else " empty"))
    if row["t"] == "inserter" and "pk" in row:
        pk, dp = _list(row["pk"]), _list(row["dp"])
        parts.append((f"holds {row['hs']} " if row.get("hs") else "")
                     + f"{_xy(*pk)} -> {_xy(*dp)}")
        if row.get("flt"):
            parts.append("filters " + ",".join(_list(row["flt"])))
    if row.get("net") is not None:
        parts.append(f"network {row['net']}")
    if row.get("req"):
        parts.append(f"requests {_items(row['req'])}")
    if row.get("sf"):
        parts.append(f"filter {row['sf']}")
    if row.get("it"):
        parts.append(f"holds {_items(row['it'])}")
    elif row["t"] in ("container", "logistic-container") and not row.get("g"):
        parts.append("empty")
    if row.get("fl"):
        parts.append(f"fluid {_items(row['fl'])}")
    if row.get("open"):
        parts.append("unconnected " + " ".join(
            f"box{_list(o)[0]} {_list(o)[1]} to {_xy(_list(o)[2], _list(o)[3])}"
            for o in _list(row["open"])))
    if row.get("rq"):
        parts.append(f"coming {_items(row['rq'])}")
    return head + (" | " + " | ".join(parts) if parts else "")


def census(rows):
    """``--count``: rows folded by name, recipe or ore, state -> lines, most first."""
    c = {}
    for row in rows:
        k = (("ghost " if row.get("g") else "") + row["n"]
             + (f" [{row['rc']}]" if row.get("rc") else "") + (f" {row['st']}" if row.get("st") else ""))
        c[k] = c.get(k, 0) + 1
    return [f"{v:6d}  {k}" for k, v in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))]


def ghosts(rows, stock):
    """``--ghosts``: the ghosts by name, with the network's stock of each."""
    c = {}
    for row in rows:
        if row.get("g"):
            c[row["n"]] = c.get(row["n"], 0) + 1
    out = []
    for n, k in sorted(c.items(), key=lambda kv: (-kv[1], kv[0])):
        have = (stock or {}).get(n)
        mark = "" if have is None else (f"  the network holds {have}"
                                        + ("  SHORT" if have < k else ""))
        out.append(f"{k:6d}  {n}{mark}")
    return out or ["no ghosts"]


def lines(dump, area, count=False, only_ghosts=False, limit=150):
    rows = _list(dump.get("rows"))
    where = "the whole surface" if area is None else f"{_xy(area[0], area[1])} to {_xy(area[2], area[3])}"
    nghost = sum(1 for r in rows if r.get("g"))
    head = f"inspect: {len(rows)} entities in {where} at tick {dump.get('tick')}" + (
        f" ({nghost} ghosts)" if nghost else "")
    if only_ghosts:
        return [head] + ghosts(rows, dump.get("stock"))
    if count:
        return [head] + census(rows)
    rows.sort(key=lambda r: (r["y"], r["x"]))
    body = [line(r) for r in rows[:limit]]
    if len(rows) > limit:
        body.append(f"... {len(rows) - limit} more (--limit N, or --count for a census)")
    return [head] + body
