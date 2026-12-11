"""fkcore.wires: the world's wires matched to the design's, quietly (2.1; Rory, 2026-10-31: adding
and removing wires by script is fair).

A paste lays the wires its blueprint has and never takes one away (measured on a laptop server,
2.0.77): a wire made by hand stays, and so does one a pole made itself. A pole that a robot (or a
player) builds joins itself to the poles in its reach, whatever the blueprint said, so two power
networks the design keeps apart become one. The wire pass puts the design's wires back:

- it reads every red, green and copper wire of the built entities in an area (``lua_read``);
- the design's wires are the circuit wires (``w`` records and ``wire`` attrs) and the copper wires
  ``codec.pole_wires`` derives, over the whole design (so an apply of one plot never cuts what an
  apply of the surface laid);
- it adds the design's wires that the game lacks between two built design entities, and cuts the
  ones the game has between two design entities that the design lacks. A wire with an end outside
  the design (a ``Literal``'s neighbour, the world's own furniture, a pole left up as scaffolding)
  is left alone. A wire with a ghost end is never cut, but one the design has is laid on the ghost
  (5.0.11, exp10 finding 17): a ghost keeps its wires when robots build it, so the wire comes with
  the build. The paste's blueprint carries the wires between the rows it pastes; the pass lays
  those to an entity that already stands, or to a ghost an earlier paste left. A wire with an end
  that is not in the game at all (no entity, no ghost) waits (``Pass.waiting``), and the line says
  so.

A copper wire is cut only once the design's own wires carry its job (4.0.15). A paste that adds
poles moves the design's wiring through them, and the old direct wire between two standing poles
is then one the design lacks; cut while the new pole was still a ghost, it split the base from its
power, and the robots in the dark roboports never built the pole (measured 2026-11-15: one network
of 230 poles was five 3 s after a paste of 83 pole ghosts, no pole removed). So the pass makes its
adds first, and then cuts a copper wire when the design keeps its two ends on separate networks, or
when wires the design has, standing in the game, already join them. One whose ends the design joins
through a pole not built yet is held (``Pass.held``) for a later pass. No cut the pass makes inside
a design network can split what stands. Circuit wires are cut at once, as before.

The apply runs it after each paste, and ``fk wait built`` once the robots are done. It reports a
count line (``wires: 3 added, 1 cut``), not a check. A circuit wire it cuts was made by hand (only
a player or a script makes one), so ``Pass.hand`` names each; a copper wire is a pole's own more
often than a hand's, and is cut without a word. Every game call is one RCON command; a wire is
added with the game's reach check, as a player would make it. Stdlib only.

A wire end here is the game's side of the record: an entity's name, its game position (as the
read and ``codec.rows_of`` give it) and a connector, so the design's wires and the game's match
exactly. ``area`` is a box, its first and last cells (``link.game_area`` sends it).
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

from . import cells
from . import codec
from . import link

__all__ = ["Pass", "design_wires", "world_wires", "plan", "hold", "lua_read", "lua_edit", "read",
           "run", "COLOUR"]

#: connector ids -> the wire's colour, as a line says it
COLOUR = {1: "red", 2: "green", 3: "red", 4: "green", 5: "copper", 6: "copper"}
#: wire edits per RCON command
BATCH = 30


@dataclass
class Pass:
    added: int = 0
    cut: int = 0
    refused: int = 0                  # the game would not make or cut it (out of reach)
    waiting: int = 0                  # an end is not in the game (no entity, no ghost): later
    ghosts: int = 0                   # of ``added``, laid on a ghost: robots build it wired
    want: int = 0                     # the design's wires with an end in the area
    had: int = 0                      # of them, in the game before the pass (on ghosts too)
    held: int = 0                     # copper kept until the design's path between its ends stands
    hand: list = field(default_factory=list)   # the circuit wires cut, a line each
    error: str | None = None

    def line(self):
        """The report's count line, or None when nothing changed."""
        if self.error:
            return f"wires: not matched ({self.error})"
        if not (self.added or self.cut or self.refused or self.held or self.waiting):
            return None
        text = f"wires: {self.added} added"
        if self.ghosts:
            text += f" ({self.ghosts} on ghosts: robots build them wired)"
        text += f", {self.cut} cut"
        if self.waiting:
            text += (f", {self.waiting} wait for an end that is not in the game yet (`fk wait "
                     f"built` or the next paste lays them)")
        if self.refused:
            text += f", {self.refused} the game refused (out of reach)"
        if self.held:
            text += (f", {self.held} copper kept until the design's poles between their ends "
                     f"are built")
        return text

    def summary(self):
        """The line a paste's report always has when the design has wires in its area (5.0.11:
        a sim paste that laid none said nothing): how many the design has, how many stood (the
        blueprint lays those between pasted rows), and what the pass did; None when the design
        has none there and nothing changed."""
        line = self.line()
        if self.error or not self.want:
            return line
        head = f"wires: {self.want} in the design here, {self.had} in the game after the paste"
        return head + ("; " + line[len("wires: "):] if line else ", none to add or cut")


def _end(name, x, y, c):
    return (name, round(float(x), 3), round(float(y), 3), int(c))   # scan: game boundary


def _wire(a, b):
    return (a, b) if a <= b else (b, a)


def design_wires(rows, s, cat, poles=None):
    """{wire}: each wire ``((name, x, y, connector), (name, x, y, connector))``, the lower end
    first, of the design rows ``rows`` (all of the surface's): their circuit wires and the copper
    wires between their poles (``poles``: [(i, j)], ``codec.pole_wires`` when not given)."""
    out = set()
    if poles is None:
        poles = codec.pole_wires(rows, cat)
    for a, ca, b, cb in codec.wire_list(rows, poles,
                                        codec.links_of(rows, getattr(s, "wires", ()))):
        ra, rb = rows[a - 1], rows[b - 1]
        out.add(_wire(_end(ra["name"], ra["x"], ra["y"], ca), _end(rb["name"], rb["x"], rb["y"], cb)))
    return out


def world_wires(data, ghosts=None):
    """{wire} from ``lua_read``'s file (each wire is read from both ends, and kept once). A ghost
    end is named as its ghost's entity; ``ghosts`` (a set) gets the wires with a ghost end."""
    out = set()
    for got in data.get("w") or ():
        an, ax, ay, ac, bn, bx, by, bc = got[:8]
        w = _wire(_end(an, ax, ay, ac), _end(bn, bx, by, bc))
        out.add(w)
        if ghosts is not None and len(got) > 8 and got[8]:
            ghosts.add(w)
    return out


def _inside(end, area):
    """A wire end (its entity's game position) stands on a cell of ``area`` (a box, its first
    and last cells): the game boundary's ``cells.cell_of``."""
    return cells.in_box(area, cells.cell_of(end[1], end[2]))


def plan(want, have, ends, area):
    """-> (add, cut): the design's wires ``want`` with an end in ``area`` that the game's ``have``
    lacks, and the game's wires between two design entities (``ends``: {(name, x, y)}) that the
    design lacks."""
    add = sorted(w for w in want - have if _inside(w[0], area) or _inside(w[1], area))
    cut = sorted(w for w in have - want if w[0][:3] in ends and w[1][:3] in ends)
    return add, cut


def _copper(w):
    return w[0][3] in codec.COPPER and w[1][3] in codec.COPPER


def _groups(wires_):
    """A find function over the copper wires ``wires_``: two ends on one network share a root."""
    parent = {}

    def find(a):
        root = a
        while parent.get(root, root) != root:
            root = parent[root]
        while parent.get(a, a) != root:
            parent[a], a = root, parent[a]
        return root
    for w in wires_:
        if _copper(w):
            a, b = find(w[0]), find(w[1])
            if a != b:
                parent[a] = b
    return find


def hold(cut, want, built):
    """-> (cut now, held): the copper wires of ``cut`` whose ends the design (``want``) joins on
    one network while the design's wires standing in the game (``built``) do not join them yet are
    held: the path that replaces them runs through a pole still to be built. Every other wire is
    cut now: a circuit wire, a copper wire between two networks the design keeps apart, and one
    whose ends the built design wires already join."""
    design, stands = _groups(want), _groups(built)
    now, held = [], []
    for w in cut:
        a, b = w
        if _copper(w) and design(a) == design(b) and stands(a) != stands(b):
            held.append(w)
        else:
            now.append(w)
    return now, held


def lua_read(surface, area, tag):
    """Lua that writes ``fk5/<tag>.json``: every wire a player could see (origin player) of the
    entities and ghosts in ``area``, [name, x, y, connector, other's name, x, y, connector, 1 when
    an end is a ghost else 0]; a ghost is named as the entity it stands for (5.0.11)."""
    return f"""
local s = game.get_surface({link._q(surface)})
if not s then rcon.print('no surface') return end
local P = defines.wire_origin.player
local G = 'entity-ghost'
local function nm(e) if e.type == G then return e.ghost_name end return e.name end
local out = {{}}
for _, e in pairs(s.find_entities_filtered{{area = {link._area(area)}}}) do
  if e.valid then
    local ok, cs = pcall(e.get_wire_connectors, false)
    if ok and cs then
      for id, c in pairs(cs) do
        for _, w in pairs(c.connections) do
          local t = w.target.owner
          if w.origin == P and t.valid then
            out[#out + 1] = {{nm(e), e.position.x, e.position.y, id, nm(t), t.position.x,
              t.position.y, w.target.wire_connector_id,
              (e.type == G or t.type == G) and 1 or 0}}
          end
        end
      end
    end
  end
end
helpers.write_file('fk5/{tag}.json', helpers.table_to_json({{tick = game.tick, w = out}}), false)
rcon.print(#out)
"""


def lua_edit(surface, ops):
    """Lua that adds or cuts wires: ``ops`` [[\"add\"|\"cut\", name, x, y, connector, name, x, y,
    connector]], each end a built entity found by name and position; an add takes a ghost of that
    name when nothing is built there (5.0.11). Replies JSON [1 done, 2 added with a ghost end, 0
    refused, -1 an end not in the game] per op."""
    data = json.dumps(ops, separators=(",", ":"))
    return f"""
local s = game.get_surface({link._q(surface)})
local P = defines.wire_origin.player
local function find(n, x, y, ghost)
  for _, e in pairs(s.find_entities_filtered{{name = n, position = {{x, y}}}}) do
    if e.valid then return e, false end
  end
  if ghost then
    for _, e in pairs(s.find_entities_filtered{{ghost_name = n, position = {{x, y}}}}) do
      if e.valid then return e, true end
    end
  end
end
local out = {{}}
for i, o in ipairs(helpers.json_to_table({link._q(data)})) do
  local add = o[1] == 'add'
  local a, ga = find(o[2], o[3], o[4], add)
  local b, gb = find(o[6], o[7], o[8], add)
  local r = -1
  if a and b then
    r = 0
    local ok, done = pcall(function()
      local ca, cb = a.get_wire_connector(o[5], add), b.get_wire_connector(o[9], add)
      if not ca or not cb then return false end
      if add then return ca.is_connected_to(cb) or ca.connect_to(cb, true, P) end
      return ca.disconnect_from(cb, P)
    end)
    if ok and done then r = (ga or gb) and 2 or 1 end
  end
  out[i] = r
end
rcon.print(helpers.table_to_json(out))
"""


def read(r, surface, area, tag="wires", ghosts=None):
    """The game's wires in ``area`` ({wire}); ``ghosts`` (a set) gets those with a ghost end."""
    tag = f"{tag}-{os.getpid()}"
    return world_wires(link.read_output(r, lua_read(surface, area, tag), tag, "wires",
                                        keep=False), ghosts)


def _say(w):
    """A game wire in words: each end's entity and the cell its game position stands on (the
    read gives no direction, so not its origin cell)."""
    (an, ax, ay, ac), (bn, bx, by, _bc) = w
    (ax, ay), (bx, by) = cells.cell_of(ax, ay), cells.cell_of(bx, by)
    return (f"a {COLOUR.get(ac, 'circuit')} wire between {an} on cell {ax},{ay} and {bn} "
            f"on cell {bx},{by}")


def run(r, s, cat, area, poles=None, tag="wires", cut=True):
    """The wire pass over ``area``: -> ``Pass``. ``poles``: (the whole design's codec rows, their
    copper wires), ``apply.design_poles(s, cat)``, worked out when not given. ``cut=False``
    (5.0.14, a settings-only paste): the adds only, nothing cut."""
    do_cut = cut
    rep = Pass()
    if area is None:
        return rep
    if poles is None:
        from .apply import design_poles
        poles = design_poles(s, cat)
    rows, edges = poles
    try:
        ghostly = set()
        have = read(r, s.name, area, tag, ghostly)
        want = design_wires(rows, s, cat, edges)
        ends = {(row["name"], round(float(row["x"]), 3), round(float(row["y"]), 3))  # scan: game boundary
                for row in rows}
        add, cut = plan(want, have, ends, area)
        mine = {w for w in want if _inside(w[0], area) or _inside(w[1], area)}
        rep.want, rep.had = len(mine), len(mine & have)
        # a wire with a ghost end is never cut, and never stands for a path of built wires
        cut = [w for w in cut if w not in ghostly] if do_cut else []
        have = have - ghostly

        def send(ops):
            got = []
            for i in range(0, len(ops), BATCH):
                reply = r.lua(lua_edit(s.name, ops[i:i + BATCH])).strip()
                part = json.loads(reply) if reply.startswith("[") else None
                if not isinstance(part, list) or len(part) != len(ops[i:i + BATCH]):
                    raise link.LinkError(f"wire edits failed: {reply[:200]}")
                got += part
            return got
        # the adds first: a cut waits on the design wires that stand, these among them
        ops = [["add", *a, *b] for a, b in add]
        got = send(ops)
        built = (have & want) | {w for w, res in zip(add, got) if res == 1}      # not ghosts
        cut, held = hold(cut, want, built)
        rep.held = len(held)
        cuts = [["cut", *a, *b] for a, b in cut]
        got += send(cuts)
        ops += cuts
    except (link.LinkError, OSError, ValueError, KeyError, TypeError) as exc:
        rep.error = f"{type(exc).__name__}: {exc}"
        return rep
    for op, res in zip(ops, got):
        w = (tuple(op[1:5]), tuple(op[5:9]))
        if res == -1:
            rep.waiting += 1
        elif res == 0:
            rep.refused += 1
        elif op[0] == "add":
            rep.added += 1
            rep.ghosts += res == 2
        else:
            rep.cut += 1
            if w[0][3] not in codec.COPPER:
                rep.hand.append(f"{_say(w)}, which the design doesn't have: cut")
    return rep
