"""fkcore.research_keep: the research keeper on the toolkit's side (4.0.39, no mod).

An infinite technology (mining productivity 3 and on, steel plate productivity) leaves the
research queue when a level finishes, so a queue of them drains and the labs stand idle (the
swarm's 44 labs drained 6 entries in about 10 game minutes). The keeper is a file in a game
folder's sim, ``sim\\research-keep.json`` ({"techs": [...], "min": N}), and one game call: while
the queue holds fewer than N, the named technologies are added to its back, the one it holds least
first (a base name such as ``mining-productivity`` means its infinite stage). A play calls it at
every game minute (``sim._time``); ``fk spider GAME research`` sets the file and calls it once.
Nothing is registered in the save.
"""
from __future__ import annotations

import json
import os

FILE = "research-keep.json"
DEFAULT_MIN = 4

LUA = """
local cfg = helpers.json_to_table(%s)
local f = game.forces[cfg.force or "player"]
local function tech_of(name)
  if f.technologies[name] then return f.technologies[name] end
  local best, bk = nil, -1
  for k = 1, 20 do
    local t = f.technologies[name .. "-" .. k]
    if t and k > bk then best, bk = t, k end
  end
  return best
end
local function names()
  local out = {}
  for _, t in pairs(f.research_queue or {}) do out[#out + 1] = t.name end
  return out
end
local techs, missing = {}, {}
for _, n in ipairs(cfg.techs or {}) do
  local t = tech_of(n)
  if not t then missing[#missing + 1] = n
  elseif t.enabled and not t.researched then techs[#techs + 1] = t end
end
local added, stuck = {}, {}
while #techs > 0 and #f.research_queue < (cfg.min or 4) do
  local held = {}
  for _, q in pairs(names()) do held[q] = (held[q] or 0) + 1 end
  local pick, pn
  for _, t in ipairs(techs) do
    if not stuck[t.name] and (not pick or (held[t.name] or 0) < pn) then pick, pn = t, held[t.name] or 0 end
  end
  if not pick then break end
  local before = #f.research_queue
  f.add_research(pick)
  if #f.research_queue > before then added[#added + 1] = pick.name else stuck[pick.name] = true end
end
local cur = f.current_research
rcon.print(helpers.table_to_json{ok = true, keep = cfg.techs or {}, min = cfg.min or 4, queue = names(),
  added = added, missing = missing, current = cur and cur.name or nil, level = cur and cur.level or nil})
"""


def path(sim_root):
    return os.path.join(sim_root, FILE)


def load(sim_root):
    """The keeper's settings, or None (off)."""
    try:
        with open(path(sim_root), encoding="utf-8") as fh:
            cfg = json.load(fh)
    except (OSError, ValueError):
        return None
    if not isinstance(cfg, dict) or not cfg.get("techs"):
        return None
    return cfg


def save(sim_root, techs=None, minimum=None, off=False):
    """Change the settings: ``off`` removes the file; techs and minimum replace what is there.
    -> the settings now (None: off)."""
    p = path(sim_root)
    if off:
        if os.path.exists(p):
            os.remove(p)
        return None
    cfg = load(sim_root) or {"techs": [], "min": DEFAULT_MIN}
    if techs:
        cfg["techs"] = list(techs)
    if minimum is not None:
        cfg["min"] = int(minimum)
    if not cfg["techs"]:
        return None
    os.makedirs(sim_root, exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh)
    return cfg


def lua(cfg):
    """One game call: top the queue up as ``cfg`` says (no techs: just read the queue)."""
    cfg = dict(cfg or {})
    cfg.setdefault("techs", [])
    return LUA % json.dumps(json.dumps(cfg, separators=(",", ":")))


def keep(run_lua, cfg):
    """-> the game's answer (a dict) to one keeper call through ``run_lua(text) -> str``."""
    return json.loads(run_lua(lua(cfg)).strip())


def each_minute(sim, say=None):
    """A play's minute: if the game folder's keeper is on, top the queue up (a line when it adds)."""
    cfg = load(sim.root)
    if not cfg:
        return None
    d = keep(sim.lua, cfg)
    if say and d.get("added"):
        say(f"research keeper: queued {', '.join(d['added'])} (queue {len(d.get('queue') or [])})")
    return d
