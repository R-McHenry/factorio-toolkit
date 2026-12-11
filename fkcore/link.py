"""fkcore.link: the game link (CORE-V1.md §9): RCON calls that read the game or make a named paste.

Every call is one short RCON command with a 5 s socket timeout (Rory: game calls take seconds).
The Lua sent here only reads, or builds through a blueprint paste, or (a free surface only) revives ghosts.
**Nothing here registers an event handler or a command** (an RCON-registered handler made every
save unjoinable on 2026-10-18); ``assert_safe`` refuses any Lua that would.

- ``snapshot(surface, area)``: every entity in the area as v4's capture rows (n, t, x, y, d, g,
  dc, force, hp, st, rc, it, ug, pair, u, box) plus ``lu``, its last_user (``it``: what a belt or
  chest holds, and the fluid in a pipe or pump, 1.2); ``ug``/``pair``: an underground belt's end
  kind and its built partner (None when the game pairs it with nothing, 2.0.4); not the ground
  (resources:
  the terrain read has those), characters, corpses, items on the ground or effects, which no
  design owns and the diff never judges. The rows go through
  ``helpers.write_file`` into script-output and are read back from disk, so a big area never
  overflows an RCON reply; ``fkcore.scene.from_capture`` makes the scene.
- ``paste(surface, force, bp, at)``: a superforced ``build_blueprint`` of a blueprint string from a
  script inventory (the only world write). ``revive(surface, area)``: a free surface only (the
  lab), builds the area's ghosts at once (free materials).
- ``decon(surface, force, area)``: marks the area for deconstruction; ``decon_list`` marks given
  entities (name + position); ``destroy`` (a free surface only) removes.
- ``produced(force, surface, items)``: the force's production counts (two samples are a measure).
- ``say(text)``: a line in game chat.
- ``alerts(force)``: the game's alert panel of every player of the force, connected or not (the
  game keeps alerts per player; ``LuaForce`` has no ``get_alerts``), plus every force's player
  count; ``fkcore.alerts`` normalises, dedupes and tracks them (the only pushed alerts).
- ``stats(force, surface, items, window)`` and ``chart(force, surface)``: the free reads of
  decision 11 (production flow counts, charted chunks); ``fkcore.freereads`` prints them, and
  nothing ever turns them into an alert.

Big replies (snapshot, alerts, stats) go through ``helpers.write_file`` and are read back from
script-output (``read_output``): an RCON reply is one packet. The link is used only with
``FK_LINK=on`` (``enabled``, ``open_from_env``), so a paper run on the game host never touches the
game by accident. The RCON protocol is copied from C:\\fk-lead\\repo\\fk\\rcon.py (d6018d3), with a
timeout. Stdlib only.

3.3 (PLAN-COMMONS): ``FK_LINK=gateway`` sends the same calls to a shared save through its
fk-gateway (``Relay``): ``FK_GATEWAY`` is the save's URL (``https://HOST/v1/saves/commons``), and
``FK_GATEWAY_KEY`` or ``FK_GATEWAY_KEY_FILE`` the agent's key. The gateway holds the save's RCON,
passes the Lua on, journals it and serves the game's answer files (``read_answer``), so every
tool works unchanged. ``connect()`` opens whichever link the env names.

Coordinates. An area given to a call here is a box of cells, its first and last cells (SPEC G3);
:func:`game_area` makes it the game's area, the one conversion of a box for the game. A tile
(``lua_seed``, ``lua_void_tiles``) is a cell, which is the game's tile of the same numbers. An
entity named by position (``lua_decon_list``, ``lua_destroy_list``, ``lua_rip_load``,
``lua_request``, ``lua_unreached``) is named by its game position, which the caller has from
``cat.centre_of``; what the game answers (a snapshot's rows, a vision read) holds game positions
and bounding boxes, which the reader turns into cells (``fkcore.scene.from_capture``,
``fkcore.vision.facts_from_read``).
"""
from __future__ import annotations

import itertools
import json
import os
import re
import socket
import struct
import time
import urllib.error
import urllib.parse
import urllib.request

from . import cells as _cells
from . import pack as _pack

__all__ = ["LinkError", "Rcon", "Relay", "connect", "read_answer", "gateway_get", "gateway_post", "game_area", "lua_snapshot", "lua_paste", "lua_revive", "lua_decon",
           "lua_decon_list", "lua_rip_load", "lua_stuck_hands", "lua_destroy", "lua_produced", "lua_generate", "lua_generate_area",
           "lua_seed", "lua_ghosts", "ghosts", "lua_say", "lua_alerts", "lua_stats", "SOURCES", "lua_chart", "assert_safe",
           "snapshot", "paste", "alerts", "stats", "chart", "read_output", "enabled",
           "open_from_env", "OUT_DIR", "WINDOWS"]

def _game_link():
    """``link.json`` in the game codebase (the working directory): where a run's server is when it
    is not factorio.service, e.g. ``{"port": 27016, "pw_file": ..., "script_output": ...}`` for
    the Sea Block test server (kickoff-v1.sh --instance sb writes it). The env vars win."""
    try:
        with open("link.json", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


_GAME = _game_link()
HOST = os.environ.get("FK_RCON_HOST", "127.0.0.1")
PORT = int(os.environ.get("FK_RCON_PORT") or _GAME.get("port") or 27015)
PW_FILE = os.environ.get("FK_RCON_PW_FILE") or _GAME.get("pw_file") \
    or "/home/computah/factorio/instance/rcon.pw"
#: script-output of the server (write-data/script-output); snapshot files land in OUT_DIR/fk5/.
OUT_DIR = os.environ.get("FK_SCRIPT_OUTPUT") or _GAME.get("script_output") \
    or "/home/computah/factorio/server/factorio/script-output"
#: seconds a reply may take; FK_RCON_TIMEOUT raises it for a big lab build (11-07: megahub's
#: 45k-entity snapshot took longer than 5 s)
TIMEOUT = float(os.environ.get("FK_RCON_TIMEOUT", "5.0"))
#: how long read_output waits for the game's answer file (written after the reply, on the game's
#: own thread; the T6 flower's 10 MB paste answer took 30 s to land on the WSL share)
FILE_WAIT = float(os.environ.get("FK_FILE_WAIT", "180.0"))

_FORBIDDEN = re.compile(r"\b(script\s*\.\s*on_\w+|commands\s*\.\s*add_command|remote\s*\.\s*add_interface"
                        r"|script\s*\.\s*register_\w+)")


class LinkError(RuntimeError):
    pass


def mode():
    """``FK_LINK``: ``on`` (RCON to the game), ``gateway`` (a shared save's fk-gateway), or off."""
    return os.environ.get("FK_LINK", "off").strip().lower()


def enabled():
    """True when ``FK_LINK=on`` or ``gateway``: the only way any tool here talks to the game."""
    return mode() in ("on", "gateway")


def connect():
    """The link the env names: a ``Relay`` for ``FK_LINK=gateway``, else an ``Rcon``."""
    return Relay() if mode() == "gateway" else Rcon()


def open_from_env():
    """-> (Rcon or Relay, None), or (None, why) when the link is off or the game can't be
    reached."""
    if not enabled():
        return None, "FK_LINK is not on (FK_LINK=on uses the game link, gateway a shared save)"
    try:
        return connect(), None
    except (OSError, LinkError) as exc:
        return None, f"{type(exc).__name__}: {exc}"


def assert_safe(lua):
    """Refuse Lua that would register a handler, a command or an interface in the save."""
    m = _FORBIDDEN.search(lua)
    if m:
        raise LinkError(f"refusing to send Lua that registers something: {m.group(0)}")
    return lua


def _drop_comment(line):
    """``line`` without its trailing ``--`` comment, quotes respected (2.0.73: the one-line join
    let ``ok = e.f(x)  -- note`` comment out the rest of fk decon's script)."""
    q = None
    i = 0
    while i < len(line):
        c = line[i]
        if q:
            if c == "\\":
                i += 1
            elif c == q:
                q = None
        elif c in "'\"":
            q = c
        elif line.startswith("--", i):
            return line[:i]
        i += 1
    return line


def lua_one_line(body):
    """Lua as one RCON line: each line trimmed, comments and blank lines dropped."""
    lines = (_drop_comment(line).strip() for line in body.splitlines())
    return " ".join(line for line in lines if line)


class Rcon:
    """One RCON connection; ``call(cmd)`` -> the reply text."""

    def __init__(self, host=HOST, port=PORT, pw_file=PW_FILE, timeout=TIMEOUT):
        self.ids = itertools.count(1)
        with open(pw_file) as fh:
            pw = fh.read().strip()
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self._send(3, pw)
        while True:
            rid, typ, _ = self._recv()
            if typ == 2:
                if rid == -1:
                    raise LinkError("RCON auth failed")
                break

    def _send(self, typ, body):
        rid = next(self.ids)
        payload = struct.pack("<ii", rid, typ) + body.encode() + b"\x00\x00"
        self.sock.sendall(struct.pack("<i", len(payload)) + payload)
        return rid

    def _readn(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise LinkError("RCON socket closed")
            buf += chunk
        return buf

    def _recv(self):
        (ln,) = struct.unpack("<i", self._readn(4))
        data = self._readn(ln)
        rid, typ = struct.unpack("<ii", data[:8])
        return rid, typ, data[8:-2].decode("utf-8", "replace")

    def call(self, cmd):
        if cmd.startswith("/sc ") or cmd.startswith("/silent-command "):
            assert_safe(cmd)
        self._send(2, cmd)
        return self._recv()[2]

    def lua(self, body):
        """Run Lua silently; its rcon.print output is the reply."""
        return self.call("/sc " + lua_one_line(body))

    def close(self):
        self.sock.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def _gateway_key():
    key = os.environ.get("FK_GATEWAY_KEY", "").strip()
    path = os.environ.get("FK_GATEWAY_KEY_FILE")
    if not key and path:
        with open(path, encoding="utf-8") as fh:
            key = fh.read().strip()
    return key


def gateway_get(path, url=None, key=None, timeout=TIMEOUT, query=None):
    """GET ``<FK_GATEWAY>/<path>`` -> (status, bytes); 404 is (404, b""), other HTTP errors raise
    ``LinkError`` with the gateway's own words."""
    url = (url or os.environ.get("FK_GATEWAY") or "").rstrip("/")
    if not url:
        raise LinkError("no gateway: FK_GATEWAY names a shared save's URL "
                        "(https://HOST/v1/saves/NAME)")
    full = (f"{url}/{path}" if path else url) \
        + (f"?{urllib.parse.urlencode(query)}" if query else "")
    return _http(urllib.request.Request(full, headers=_headers(key)), timeout)


def gateway_post(path, body, url=None, key=None, timeout=TIMEOUT):
    """POST the JSON ``body`` to ``<FK_GATEWAY>/<path>`` -> (status, bytes), as ``gateway_get``.
    ``url`` may be any gateway URL (``.../v1/register`` has no save in it)."""
    url = (url or os.environ.get("FK_GATEWAY") or "").rstrip("/")
    if not url:
        raise LinkError("no gateway: FK_GATEWAY names a shared save's URL "
                        "(https://HOST/v1/saves/NAME)")
    headers = dict(_headers(key), **{"Content-Type": "application/json"})
    req = urllib.request.Request(f"{url}/{path}" if path else url, data=json.dumps(body).encode(),
                                 headers=headers, method="POST")
    return _http(req, timeout)


def _headers(key=None):
    from . import __version__
    key = key if key is not None else _gateway_key()
    h = {"X-FK-Toolkit": __version__, "User-Agent": f"fkcore/{__version__}"}
    if key:
        h["Authorization"] = f"Bearer {key}"
    return h


def _http(req, timeout):
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return 404, b""
        body = exc.read().decode("utf-8", "replace").strip()
        raise LinkError(f"gateway {exc.code}: {body[:300] or exc.reason}") from None


class Relay:
    """3.3: a shared save through its fk-gateway (``FK_LINK=gateway``), with ``Rcon``'s calls.

    The protocol (one save per base URL; the key as ``Authorization: Bearer``; the toolkit's
    version as ``X-FK-Toolkit``, so a gateway can name the release it wants):

    - ``GET hello`` -> ``{"save", "factorio", "toolkit"}``;
    - ``POST rcon`` ``{"cmd": ...}`` -> ``{"reply": ...}``: the command, journaled;
    - ``GET out/<path>[?remove=1]`` -> an answer file under script-output (404: not there yet);
    - ``GET save`` -> the save as it stands (a zip), for ``fk replica``.
    """

    def __init__(self, url=None, key=None, timeout=TIMEOUT):
        self.url = (url or os.environ.get("FK_GATEWAY") or "").rstrip("/")
        if not self.url:
            raise LinkError("FK_LINK=gateway needs FK_GATEWAY, the shared save's URL "
                            "(https://HOST/v1/saves/NAME)")
        self.key = key if key is not None else _gateway_key()
        self.timeout = timeout
        status, body = gateway_get("hello", self.url, self.key, timeout)
        if status != 200:
            raise LinkError(f"gateway {self.url}: no hello ({status})")
        self.hello = json.loads(body.decode("utf-8") or "{}")

    def call(self, cmd):
        if cmd.startswith("/sc ") or cmd.startswith("/silent-command "):
            assert_safe(cmd)
        status, body = gateway_post("rcon", {"cmd": cmd}, self.url, self.key, self.timeout)
        if status != 200:
            raise LinkError(f"gateway {self.url}: rcon answered {status}")
        return json.loads(body.decode("utf-8")).get("reply", "")

    def lua(self, body):
        """Run Lua silently; its rcon.print output is the reply."""
        return self.call("/sc " + lua_one_line(body))

    def answer(self, rel, remove=False):
        """An answer file (``fk5/<tag>.json``) as bytes, or None when it isn't there."""
        status, body = gateway_get("out/" + urllib.parse.quote(rel.replace(os.sep, "/")),
                                   self.url, self.key, max(self.timeout, 60.0),
                                   {"remove": 1} if remove else None)
        return body if status == 200 else None

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def read_answer(r, rel, what, keep=True, wait=None):
    """The game's answer file ``rel`` (under script-output, e.g. ``fk5/snap.json``) as JSON: from
    the gateway for a ``Relay``, else from ``OUT_DIR``. The game writes it on its own thread
    after the reply, so wait for it, and for its JSON to be whole, up to ``wait`` seconds
    (``FILE_WAIT``). ``keep=False`` removes it once read (best effort)."""
    deadline = time.monotonic() + (FILE_WAIT if wait is None else wait)
    relay = isinstance(r, Relay)
    path = None if relay else os.path.join(OUT_DIR, *rel.split("/"))
    while True:
        try:
            if relay:
                raw = r.answer(rel)
                if raw is None:
                    raise OSError(f"{rel} not on the gateway yet")
                data = json.loads(raw.decode("utf-8"))
            else:
                with open(path, encoding="utf-8") as fh:
                    data = json.load(fh)
            break
        except (OSError, ValueError) as e:
            if time.monotonic() >= deadline:
                raise LinkError(f"{what}: the game's answer {path or rel} is not there or not "
                                f"whole after {FILE_WAIT if wait is None else wait:.0f} s ({e})")
            time.sleep(0.2)
    if not keep:
        try:
            if relay:
                r.answer(rel, remove=True)
            else:
                os.remove(path)
        except (OSError, LinkError):
            pass
    return data


def _q(s):
    return json.dumps(str(s))


def game_area(box):
    """A box of cells, its first and last cells -> the game's area (x0, y0, x1, y1): the
    corners of the tiles it covers, the far one just past its last cell. A fraction is an error
    (SPEC G23)."""
    x0, y0, x1, y1 = (int(v) for v in _cells.area(_cells.area_text(box)))
    return x0, y0, x1 + 1, y1 + 1


def _area(box):
    x0, y0, x1, y1 = game_area(box)
    return f"{{{{{x0},{y0}}},{{{x1},{y1}}}}}"


#: entity types a snapshot leaves out: the ground, the player's body, and what is not built
SKIP_TYPES = (
    "resource", "fish", "character", "corpse", "character-corpse", "item-entity", "item-request-proxy",
    "construction-robot", "logistic-robot", "combat-robot",
    "highlight-box", "speech-bubble", "explosion", "smoke-with-trigger", "particle-source",
    "projectile", "beam", "stream", "sticker", "fire", "deconstructible-tile-proxy",
    "tile-ghost")
_SKIP = "{" + ", ".join(f"'{t}'" for t in SKIP_TYPES) + "}"


def lua_snapshot(surface, area, tag="snap"):
    """The snapshot of ``area`` (a box of cells); the dump's ``area`` is that box."""
    area = _cells.area(_cells.area_text(area))
    return f"""
local s = game.get_surface({_q(surface)})
if not s then rcon.print('no surface') return end
local out = {{}}
for _, e in pairs(s.find_entities_filtered{{area = {_area(area)}, type = {_SKIP}, invert = true}}) do
  local g = e.type == 'entity-ghost'
  local t = g and e.ghost_type or e.type
  local row = {{n = g and e.ghost_name or e.name, t = t, x = e.position.x, y = e.position.y,
    d = e.direction, g = g, dc = e.to_be_deconstructed(), force = e.force.name,
    u = e.unit_number}}
  local bb = e.bounding_box
  row.box = {{bb.left_top.x, bb.left_top.y, bb.right_bottom.x, bb.right_bottom.y}}
  if e.last_user then row.lu = e.last_user.name end
  if not g and e.to_be_upgraded() then
    local okt, tg = pcall(e.get_upgrade_target)
    row.up = okt and tg and tg.name or true
  end
  if e.health and e.max_health and e.max_health > 0 then row.hp = e.health / e.max_health end
  if t == 'assembling-machine' or t == 'furnace' then
    local ok, r = pcall(e.get_recipe)
    if ok and r then row.rc = r.name end
  end
  if t == 'underground-belt' then
    row.ug = e.belt_to_ground_type
    if not g then
      local ok, nb = pcall(function() return e.underground_belt_neighbour end)
      if not ok then ok, nb = pcall(function() return e.neighbours end) end
      if ok and nb then row.pair = {{nb.position.x, nb.position.y}} end
    end
  end
  if not g and (t == 'transport-belt' or t == 'underground-belt' or t == 'splitter') then
    local it = {{}}
    for i = 1, e.get_max_transport_line_index() do
      for _, c in pairs(e.get_transport_line(i).get_contents()) do
        it[c.name] = (it[c.name] or 0) + c.count
      end
    end
    if next(it) then row.it = it end
  end
  if not g and (t == 'container' or t == 'logistic-container' or t == 'infinity-container') then
    local inv = e.get_inventory(defines.inventory.chest)
    if inv then
      local it = {{}}
      for _, c in pairs(inv.get_contents()) do it[c.name] = (it[c.name] or 0) + c.count end
      if next(it) then row.it = it end
    end
  end
  if not g and (t == 'pipe' or t == 'pipe-to-ground' or t == 'pump') then
    local it = {{}}
    local okb, fbx = pcall(function() return e.fluidbox end)
    if okb and fbx then
      for i = 1, #fbx do
        local f = fbx[i]
        if f then it[f.name] = (it[f.name] or 0) + f.amount end
      end
    else
      local okc, fc = pcall(function() return e.get_fluid_contents() end)
      if okc and fc then for n, a in pairs(fc) do it[n] = (it[n] or 0) + a end end
    end
    if next(it) then row.it = it end
  end
  out[#out + 1] = row
end
helpers.write_file('fk5/{tag}.json', helpers.table_to_json({{tick = game.tick, area = {{{area[0]},{area[1]},{area[2]},{area[3]}}}, things = out}}), false)
rcon.print(#out)
"""


#: fk look's vision read (2.1): the chunks one game call reads at most (each call stays far
#: under 5 s: measured on a laptop server, docs/RELEASE-2.1-vision.md).
VISION_CHUNKS_PER_CALL = 64


def lua_vision(cfg, tag):
    """The vision read of a batch of chunks (``fkcore.vision``), read only. ``cfg`` (JSON):
    surface, force, area, chunks [[cx, cy]], zoom, play (read only charted chunks), want
    {cells, robots, power, defense, pollution, pipes, recipes}, classes {types, names, dirs}
    for the cell counts, machines (the classes that are machines), plots [[name, x0, y0, x1,
    y1]]. Each entity counts in the chunk holding its centre, once in every cell its bounding
    box touches. Writes ``fk5/<tag>.json``; replies the chunk count."""
    return f"""
local cfg = helpers.json_to_table({_q(json.dumps(cfg, sort_keys=True))})
local s, f = game.get_surface(cfg.surface), game.forces[cfg.force]
if not s or not f then rcon.print('no surface or force') return end
local W, a, z = cfg.want, cfg.area, cfg.zoom
local stn = {{}}
for k, v in pairs(defines.entity_status) do stn[v] = k end
local machine = {{}}
for _, c in pairs(cfg.machines) do machine[c] = true end
local out = {{tick = game.tick, dark = {{}}, cells = {{}}, ghosts = {{}}, nghosts = 0, poles = {{}},
  machines = {{}}, switches = {{}}, mines = {{}}, walls = {{}}, nests = {{}}, pipes = {{}}, opens = {{}},
  pollution = {{}}, plot_machines = {{}}}}
local function cls_of(t, n, d)
  local c = cfg.classes.names[n] or cfg.classes.types[t]
  if c == 'belt' then return cfg.classes.dirs[tostring(math.floor(d / 4) * 4)] or '>' end
  if c == '' then return nil end
  return c or '?'
end
local function fluid21(e)
  local ok, f = pcall(function() return e.get_fluid_box_pipe_connections end)
  return ok and f ~= nil
end
local function fluidrow(e)
  local okn, nf = pcall(function() return e.fluids_count end)
  if okn and nf and fluid21(e) then
    if nf < 1 then return nil end
    local fl = e.get_fluid(1)
    local okc, cap = pcall(function() return e.get_fluid_capacity(1) end)
    local oks, seg = pcall(function() return e.get_fluid_segment_id(1) end)
    return {{e.position.x, e.position.y, e.name, e.type, e.direction, oks and seg or -1,
      fl and fl.name or '', fl and fl.amount or 0, okc and cap or 0}}
  end
  local okb, fb = pcall(function() return e.fluidbox end)
  if not okb or not fb or #fb < 1 then return nil end
  local fl = fb[1]
  local okc, cap = pcall(fb.get_capacity, 1)
  local oks, seg = pcall(fb.get_fluid_segment_id, 1)
  return {{e.position.x, e.position.y, e.name, e.type, e.direction, oks and seg or -1,
    fl and fl.name or '', fl and fl.amount or 0, okc and cap or 0}}
end
local function opens(e)
  local okn, nf = pcall(function() return e.fluids_count end)
  if okn and nf and fluid21(e) then
    local n = 0
    for i = 1, nf do
      local okf, filt = pcall(function() return e.get_fluid_filter(i) end)
      if e.get_fluid(i) or (okf and filt) then
        local ok, conns = pcall(function() return e.get_fluid_box_pipe_connections(i) end)
        if ok and conns then
          for _, c in pairs(conns) do
            if c.connection_type == 'normal' and not c.target then n = n + 1 end
          end
        end
      end
    end
    return n
  end
  local okb, fb = pcall(function() return e.fluidbox end)
  if not okb or not fb or #fb < 1 then return 0 end
  local n = 0
  for i = 1, #fb do
    local okf, filt = pcall(fb.get_filter, i)
    if fb[i] or (okf and filt) then
      local ok, conns = pcall(fb.get_pipe_connections, i)
      if ok and conns then
        for _, c in pairs(conns) do
          if c.connection_type == 'normal' and not c.target then n = n + 1 end
        end
      end
    end
  end
  return n
end
for _, ch in pairs(cfg.chunks) do
  local cx, cy = ch[1], ch[2]
  if cfg.play and not f.is_chunk_charted(s, {{cx, cy}}) then
    out.dark[#out.dark + 1] = {{cx, cy}}
  else
    local X0, Y0 = cx * 32, cy * 32
    if W.pollution then
      out.pollution[#out.pollution + 1] = {{cx, cy, s.get_pollution{{X0 + 16, Y0 + 16}},
        s.count_entities_filtered{{area = {{{{X0, Y0}}, {{X0 + 32, Y0 + 32}}}}, type = 'unit-spawner'}}}}
    end
    local bx0, by0 = math.max(X0, a[1]), math.max(Y0, a[2])
    local bx1, by1 = math.min(X0 + 32, a[3]), math.min(Y0 + 32, a[4])
    if cfg.scan and bx0 < bx1 and by0 < by1 then
      for _, e in pairs(s.find_entities_filtered{{area = {{{{bx0, by0}}, {{bx1, by1}}}}, type = cfg.skip, invert = true}}) do
        local p = e.position
        if p.x >= X0 and p.x < X0 + 32 and p.y >= Y0 and p.y < Y0 + 32 then
          local g = e.type == 'entity-ghost'
          local t = g and e.ghost_type or e.type
          local n = g and e.ghost_name or e.name
          local fo = e.force.name
          local ours = fo ~= 'enemy' and fo ~= 'neutral'
          local c = ours and cls_of(t, n, e.direction) or nil
          if W.cells and c then
            local bb = e.bounding_box
            local i0 = math.max(math.floor(bb.left_top.x + 1e-6), a[1])
            local i1 = math.min(math.ceil(bb.right_bottom.x - 1e-6) - 1, a[3] - 1)
            local j0 = math.max(math.floor(bb.left_top.y + 1e-6), a[2])
            local j1 = math.min(math.ceil(bb.right_bottom.y - 1e-6) - 1, a[4] - 1)
            if i1 < i0 then i1 = i0 end
            if j1 < j0 then j1 = j0 end
            for ci = math.floor((i0 - a[1]) / z), math.floor((i1 - a[1]) / z) do
              for cj = math.floor((j0 - a[2]) / z), math.floor((j1 - a[2]) / z) do
                local k = ci .. ',' .. cj
                local box = out.cells[k]
                if not box then box = {{}} out.cells[k] = box end
                box[c] = (box[c] or 0) + 1
              end
            end
          end
          if ours and not g and c and machine[c] then
            for _, pl in pairs(cfg.plots) do
              if p.x >= pl[2] and p.x < pl[4] and p.y >= pl[3] and p.y < pl[5] then
                out.plot_machines[pl[1]] = (out.plot_machines[pl[1]] or 0) + 1
              end
            end
          end
          if ours and g then
            out.nghosts = out.nghosts + 1
            if W.robots and #out.ghosts < 3000 then out.ghosts[#out.ghosts + 1] = {{p.x, p.y, n, e.direction}} end
          elseif ours then
            if W.power and t == 'electric-pole' then
              local ok, sup = pcall(function() return e.prototype.get_supply_area_distance() end)
              if not ok then ok, sup = pcall(function() return e.prototype.supply_area_distance end) end
              out.poles[#out.poles + 1] = {{p.x, p.y, n, ok and sup or 2.5, e.electric_network_id or -1}}
            end
            if (W.power or W.recipes) and c and machine[c] then
              local rc = ''
              if t == 'assembling-machine' or t == 'furnace' or t == 'rocket-silo' then
                local ok, r = pcall(e.get_recipe)
                if ok and r then rc = r.name end
              end
              out.machines[#out.machines + 1] = {{p.x, p.y, n, t, e.direction, stn[e.status] or '', rc,
                e.electric_network_id or -1}}
            end
            if W.power and t == 'power-switch' then
              out.switches[#out.switches + 1] = {{p.x, p.y, e.power_switch_state}}
            end
            if W.defense and t == 'land-mine' then out.mines[#out.mines + 1] = {{p.x, p.y}} end
            if W.defense and (t == 'wall' or t == 'gate') then out.walls[#out.walls + 1] = {{p.x, p.y, t}} end
            if W.pipes then
              if t == 'pipe' or t == 'pipe-to-ground' or t == 'pump' or t == 'storage-tank' then
                local row = fluidrow(e)
                if row then out.pipes[#out.pipes + 1] = row end
              elseif c and (machine[c] or t == 'fluid-turret') then
                local k = opens(e)
                if k > 0 then out.opens[#out.opens + 1] = {{p.x, p.y, n, k}} end
              end
            end
          elseif fo == 'enemy' and (W.defense or W.pollution) and (t == 'unit-spawner' or t == 'turret') then
            out.nests[#out.nests + 1] = {{p.x, p.y, n, t}}
          end
        end
      end
    end
  end
end
helpers.write_file('fk5/{tag}.json', helpers.table_to_json(out), false)
rcon.print(#cfg.chunks)
"""


def lua_vision_wide(cfg, tag):
    """The vision read of what reaches into the area from outside it, read only: roboports
    (within 70 tiles) with their cells and logistic networks, turrets (within 40) with range and
    ammo, poles in the 10-tile ring around the area. In play mode, only those on charted
    chunks."""
    return f"""
local cfg = helpers.json_to_table({_q(json.dumps(cfg, sort_keys=True))})
local s, f = game.get_surface(cfg.surface), game.forces[cfg.force]
if not s or not f then rcon.print('no surface or force') return end
local W, a = cfg.want, cfg.area
local out = {{tick = game.tick, roboports = {{}}, networks = {{}}, turrets = {{}}, poles = {{}}}}
local function seen(p)
  if not cfg.play then return true end
  return f.is_chunk_charted(s, {{math.floor(p.x / 32), math.floor(p.y / 32)}})
end
local function around(m) return {{{{a[1] - m, a[2] - m}}, {{a[3] + m, a[4] + m}}}} end
if W.robots then
  for _, e in pairs(s.find_entities_filtered{{area = around(70), type = 'roboport', force = f}}) do
    if seen(e.position) then
      local c = e.logistic_cell
      local net = c and c.logistic_network
      local id = net and net.network_id or -1
      out.roboports[#out.roboports + 1] = {{e.position.x, e.position.y, e.name,
        c and c.logistic_radius or 0, c and c.construction_radius or 0, id,
        c and c.stationed_logistic_robot_count or 0, c and c.stationed_construction_robot_count or 0,
        c and c.charging_robot_count or 0, c and c.to_charge_robot_count or 0}}
      if net and not out.networks[tostring(id)] then
        out.networks[tostring(id)] = {{net.all_logistic_robots, net.available_logistic_robots,
          net.all_construction_robots, net.available_construction_robots}}
      end
    end
  end
end
if W.defense then
  for _, e in pairs(s.find_entities_filtered{{area = around(40), type = {{'ammo-turret', 'electric-turret', 'fluid-turret', 'artillery-turret'}}, force = f}}) do
    if seen(e.position) then
      local ok, rng = pcall(function() return e.prototype.attack_parameters.range end)
      local ammo = {{}}
      if e.type == 'ammo-turret' then
        local inv = e.get_inventory(defines.inventory.turret_ammo)
        if inv then for _, it in pairs(inv.get_contents()) do ammo[it.name] = (ammo[it.name] or 0) + it.count end end
      end
      out.turrets[#out.turrets + 1] = {{e.position.x, e.position.y, e.name, e.type, ok and rng or 0, ammo}}
    end
  end
end
if W.power then
  for _, e in pairs(s.find_entities_filtered{{area = around(10), type = 'electric-pole', force = f}}) do
    local p = e.position
    if (p.x < a[1] or p.x >= a[3] or p.y < a[2] or p.y >= a[4]) and seen(p) then
      local ok, sup = pcall(function() return e.prototype.get_supply_area_distance() end)
      if not ok then ok, sup = pcall(function() return e.prototype.supply_area_distance end) end
      out.poles[#out.poles + 1] = {{p.x, p.y, e.name, ok and sup or 2.5, e.electric_network_id or -1}}
    end
  end
end
helpers.write_file('fk5/{tag}.json', helpers.table_to_json(out), false)
rcon.print(1)
"""


def vision_read(rcon, cfg, tag="vision", per_call=None, timings=None):
    """The vision read of ``cfg``'s area (``lua_vision`` in batches of ``per_call`` chunks, then
    ``lua_vision_wide``), merged into one dict. ``timings``: a list the seconds of each game call
    are appended to."""
    import time
    per_call = per_call or VISION_CHUNKS_PER_CALL
    tag = f"{tag}-{os.getpid()}"
    chunks = list(cfg["chunks"])
    merged = {"cells": {}, "dark": [], "ghosts": [], "nghosts": 0, "poles": [], "machines": [],
              "switches": [], "mines": [], "walls": [], "nests": [], "pipes": [], "opens": [],
              "pollution": [], "plot_machines": {}}
    for k in range(0, max(1, len(chunks)), per_call):
        part = dict(cfg, chunks=chunks[k:k + per_call])
        t0 = time.time()
        got = read_output(rcon, lua_vision(part, tag), tag, "vision read", keep=False)
        if timings is not None:
            timings.append(time.time() - t0)
        merged["tick"] = got.get("tick")
        for key, v in (got.get("cells") or {}).items():
            box = merged["cells"].setdefault(key, {})
            for c, n in v.items():
                box[c] = box.get(c, 0) + n
        for key in ("dark", "ghosts", "poles", "machines", "switches", "mines", "walls", "nests",
                    "pipes", "opens", "pollution"):
            v = got.get(key) or []
            merged[key] += list(v.values()) if isinstance(v, dict) else list(v)
        merged["nghosts"] += int(got.get("nghosts") or 0)
        for name, n in (got.get("plot_machines") or {}).items():
            merged["plot_machines"][name] = merged["plot_machines"].get(name, 0) + n
    if any(cfg["want"].get(w) for w in ("robots", "defense", "power")):
        t0 = time.time()
        wide = read_output(rcon, lua_vision_wide(cfg, tag), tag, "vision read", keep=False)
        if timings is not None:
            timings.append(time.time() - t0)
        for key in ("roboports", "turrets"):
            v = wide.get(key) or []
            merged[key] = list(v.values()) if isinstance(v, dict) else list(v)
        v = wide.get("poles") or []
        merged["poles"] += list(v.values()) if isinstance(v, dict) else list(v)
        merged["networks"] = wide.get("networks") or {}
    if not cfg["want"].get("cells"):
        merged["cells"] = None
    return merged


def lua_paste(surface, force, bp, at):
    return f"""
local s = game.get_surface({_q(surface)})
local inv = game.create_inventory(1)
inv.insert{{name = 'blueprint'}}
local stack = inv[1]
local r = stack.import_stack({_q(bp)})
if r ~= 0 then inv.destroy() rcon.print('import failed ' .. r) return end
local built = stack.build_blueprint{{surface = s, force = {_q(force)}, position = {{{at[0]},{at[1]}}},
  build_mode = defines.build_mode.superforced, skip_fog_of_war = false}}
inv.destroy()
rcon.print(#built)
"""


def lua_revive(surface, area):
    return f"""
local s = game.get_surface({_q(surface)})
local n, failed = 0, 0
for _, g in pairs(s.find_entities_filtered{{area = {_area(area)}, type = 'entity-ghost'}}) do
  if g.valid then
    local _, e = g.revive()
    if e then n = n + 1 else failed = failed + 1 end
  end
end
rcon.print(n .. ' ' .. failed)
"""


def lua_destroy_list(surface, things):
    """Where things are free (47-cleanpaste): destroy ``things`` [(name, x, y)] where they stand,
    a ghost of the name on that position too; -> how many. The free path's answer to
    ``lua_decon_list``: nothing orders robots there."""
    rows = ",".join(f"{{{_q(n)},{float(x)},{float(y)}}}" for n, x, y in things)
    return f"""
local s = game.get_surface({_q(surface)})
local n = 0
for _, t in pairs({{{rows}}}) do
  for _, e in pairs(s.find_entities_filtered{{position = {{t[2], t[3]}}}}) do
    if e.valid and (e.name == t[1] or (e.name == 'entity-ghost' and e.ghost_name == t[1])) then
      e.destroy() n = n + 1
    end
  end
end
rcon.print(n)
"""


def lua_unmark(surface, area):
    """Where things are free (47-cleanpaste): the deconstruction marks a superforced paste left
    on what stood in a ghost's way are noise (no robots come), and a marked pump or pipe looks
    stuck to a player: cancel them in ``area``; -> how many."""
    return f"""
local s = game.get_surface({_q(surface)})
local n = 0
for _, e in pairs(s.find_entities_filtered{{area = {_area(area)}, to_be_deconstructed = true}}) do
  if e.valid and e.cancel_deconstruction(e.force) then n = n + 1 end
end
rcon.print(n)
"""


def lua_fulfil(surface, area):
    """Where things are free (47-cleanpaste): a revived ghost's item requests (a machine's
    modules, a blueprint's insert plan) stand as an item-request proxy that robots would answer;
    none come here, so each proxy's plan is put into its target's inventories as the plan names
    them and the proxy destroyed; -> "proxies items missed" (missed: a stack the target's
    inventory refused)."""
    return f"""
local s = game.get_surface({_q(surface)})
local n, k, missed = 0, 0, 0
for _, p in pairs(s.find_entities_filtered{{area = {_area(area)}, type = 'item-request-proxy'}}) do
  local e = p.valid and p.proxy_target
  if e and e.valid then
    for _, plan in pairs(p.insert_plan or {{}}) do
      local id = plan.id
      local name = type(id) == 'table' and id.name or id
      local q = type(id) == 'table' and id.quality or nil
      for _, at in pairs((plan.items or {{}}).in_inventory or {{}}) do
        local inv = e.get_inventory(at.inventory)
        local st = inv and inv[(at.stack or 0) + 1]
        if st and st.set_stack{{name = name, quality = q, count = at.count or 1}} then k = k + (at.count or 1)
        else missed = missed + 1 end
      end
    end
    p.destroy() n = n + 1
  end
end
rcon.print(n .. ' ' .. k .. ' ' .. missed)
"""


def lua_when(surface, force, items=(), techs=(), made=(), total=(), bots=False, machines=(),
             places=None, free=()):
    """What a playback ``when`` line tests (4.0.19): the force's ghosts on the surface, the count
    of each of ``items`` over its logistic networks there (false: no such item; a network can read a
    negative count while more is promised than stored, which is given as 0), whether each of
    ``techs`` is researched (left out of the reply: no such technology), and how many of each of
    ``made`` the force made on the surface in the last game minute (its production statistics'
    one-minute flow; false: no such item). Reads only. Replies JSON: {tick, ghosts, stock = {item:
    n}, tech = {name: bool}, made = {item: n}}.

    4.0.22 (a trigger's tests): ``total``, each item's count made on the surface in all (the
    production statistics' input count); ``bots``, the force's construction and logistic robots
    on the surface, all / idle (in roboports) / active (the rest); ``machines``, [(x, y)]: the
    products_finished of the crafting machine standing at each (0: none stands there); ``places``,
    {placement: [[name, x, y] ...]} (its rows in the paste record): how many stand built, and the
    items its unbuilt rows need against the network's stock, item by item up to the need.

    free stock (``free:ITEM``): ``free``, each item's stock as ``items`` reads it (the force's
    logistic networks on the surface, normal quality, below 0 read as 0) and what is owed out of
    it on the surface: one placing item (``items_to_place_this``, its count) for each of the
    force's entity and tile ghosts of normal quality, and the normal-quality items on the insert
    plans of its entity ghosts (their modules, fuel, requests) and of its item-request proxies,
    whatever placement put them there: {item: {stock, owed}} (false: no such item)."""
    return f"""
local s, f = game.get_surface({_q(surface)}), game.forces[{_q(force)}]
local out = {{tick = game.tick, ghosts = s.count_entities_filtered{{type = 'entity-ghost', force = f}},
             stock = {{}}, tech = {{}}}}
local nets = f.logistic_networks[s.name] or {{}}
for _, it in pairs(helpers.json_to_table({_q(json.dumps(sorted(items)))})) do
  local n = false
  if prototypes.item[it] then
    n = 0
    for _, net in pairs(nets) do n = n + net.get_item_count(it) end
    if n < 0 then n = 0 end
  end
  out.stock[it] = n
end
for _, t in pairs(helpers.json_to_table({_q(json.dumps(sorted(techs)))})) do
  local tech = f.technologies[t]
  if tech then out.tech[t] = tech.researched end
end
out.made = {{}}
local stats = f.get_item_production_statistics(s)
for _, it in pairs(helpers.json_to_table({_q(json.dumps(sorted(made)))})) do
  out.made[it] = prototypes.item[it] and math.max(0, math.floor(stats.get_flow_count{{name = it, category = 'input',
    precision_index = defines.flow_precision_index.one_minute, count = true}})) or false
end
out.total = {{}}
for _, it in pairs(helpers.json_to_table({_q(json.dumps(sorted(total)))})) do
  out.total[it] = prototypes.item[it] and math.max(0, math.floor(stats.get_input_count(it))) or false
end
out.bots = {{}}
if {'true' if bots else 'false'} then
  local cb, ci, lb, li = 0, 0, 0, 0
  for _, net in pairs(nets) do
    cb = cb + net.all_construction_robots ci = ci + net.available_construction_robots
    lb = lb + net.all_logistic_robots li = li + net.available_logistic_robots
  end
  out.bots = {{cbots = cb, cbots_idle = ci, cbots_active = cb - ci,
              lbots = lb, lbots_idle = li, lbots_active = lb - li}}
end
out.finished = {{}}
for _, m in pairs(helpers.json_to_table({_q(json.dumps([[f"{x:g},{y:g}", x, y] for x, y in machines]))})) do
  local n = 0
  for _, e in pairs(s.find_entities_filtered{{position = {{m[2], m[3]}}, force = f,
      type = {{'assembling-machine', 'furnace', 'rocket-silo'}}}}) do
    n = n + (e.products_finished or 0)
  end
  out.finished[m[1]] = n
end
out.places = {{}}
local function have(it)
  local n = 0
  for _, net in pairs(nets) do n = n + net.get_item_count(it) end
  return math.max(0, n)
end
for pid, rows in pairs(helpers.json_to_table({_q(json.dumps(places or {}))})) do
  local built, need = 0, {{}}
  for _, r in pairs(rows) do
    local e = s.find_entity(r[1], {{r[2], r[3]}})
    if e and e.force == f and not e.to_be_deconstructed() then
      built = built + 1
    else
      local p = prototypes.entity[r[1]]
      local put = p and p.items_to_place_this and p.items_to_place_this[1]
      if put then
        local nm = put.name or put[1]
        need[nm] = (need[nm] or 0) + (put.count or 1)
      end
    end
  end
  local needed, held = 0, 0
  for it, n in pairs(need) do
    needed = needed + n
    held = held + math.min(n, have(it))
  end
  out.places[pid] = {{rows = #rows, built = built, need = needed, have = held}}
end
out.free = {{}}
local fr = helpers.json_to_table({_q(json.dumps(sorted(free)))})
if #fr > 0 then
  for _, it in pairs(fr) do
    out.free[it] = prototypes.item[it] and {{stock = have(it), owed = 0}} or false
  end
  local function owe(nm, n)
    local r = out.free[nm]
    if r then r.owed = r.owed + n end
  end
  local function normal(q)
    if q == nil then return true end
    if type(q) ~= 'string' then q = q.name end
    return q == nil or q == 'normal'
  end
  local function plans(ps)
    for _, p in pairs(ps or {{}}) do
      if p.id and normal(p.id.quality) then
        local c = (p.items and p.items.grid_count) or 0
        for _, at in pairs((p.items and p.items.in_inventory) or {{}}) do
          c = c + (at.count or 1)
        end
        owe(p.id.name, c)
      end
    end
  end
  local function placing(g)
    local okq, q = pcall(function() return g.quality end)
    if okq and not normal(q) then return end
    local put = g.ghost_prototype and g.ghost_prototype.items_to_place_this
    put = put and put[1]
    if put then owe(put.name or put[1], put.count or 1) end
  end
  for _, g in pairs(s.find_entities_filtered{{type = 'entity-ghost', force = f}}) do
    placing(g)
    local okp, ps = pcall(function() return g.insert_plan end)
    if okp then plans(ps) end
  end
  for _, g in pairs(s.find_entities_filtered{{type = 'tile-ghost', force = f}}) do placing(g) end
  for _, p in pairs(s.find_entities_filtered{{type = 'item-request-proxy', force = f}}) do
    plans(p.insert_plan)
  end
end
rcon.print(helpers.table_to_json(out))
"""


def lua_decon(surface, force, area):
    return f"""
local s = game.get_surface({_q(surface)})
s.deconstruct_area{{area = {_area(area)}, force = {_q(force)}}}
local n = 0
for _, e in pairs(s.find_entities_filtered{{area = {_area(area)}}}) do
  if e.to_be_deconstructed() then n = n + 1 end
end
rcon.print(n)
"""


def lua_request(surface, force, pos, item, n, name=None, inventory=None):
    """An item-request proxy (2.1.3, ``fk request``): robots bring ``n`` of ``item`` to the entity
    that stands at ``pos`` (``name``: of that prototype), into the inventory its kind takes the
    item in (robots into a roboport, ammo into a turret, fuel into a burner, modules into the
    module slots, the rest into a machine's input or a chest), or into ``inventory`` (a
    ``defines.inventory`` name). It only asks: the robots take the items from the network, and
    the proxy waits for what the network doesn't hold. The game's own mechanism, as a blueprint's
    item request is; nothing is created or moved. Replies JSON: {ok, name, x, y, inventory,
    asked, room, stock, reach, had, ghost} or {ok = false, why}.
    exp10 (12-05): with nothing standing there but a ghost (of ``name``), the request goes on the
    ghost's insert plan, as a blueprint's item request does: the robots bring the items once it
    is built (measured: a ghost assembler built, then 80 steel came 10 at a time). Bills sent
    while their maker was still a ghost failed (``nothing of the force stands at``), and the
    play gated each one on ``built:X>=100%``. Into a crafter's input the plan takes one stack, at
    the item's place among the recipe's ingredients."""
    x, y = float(pos[0]), float(pos[1])
    want = "nil" if not name else _q(name)
    inv = "nil" if not inventory else _q(inventory)
    return f"""
local s, f = game.get_surface({_q(surface)}), game.forces[{_q(force)}]
local function out(t) rcon.print(helpers.table_to_json(t)) end
if not s or not f then out{{ok = false, why = 'no surface or force'}} return end
local item, n, want, invname = {_q(item)}, {int(n)}, {want}, {inv}
local ip = prototypes.item[item]
if not ip then out{{ok = false, why = 'no item ' .. item}} return end
local e
for _, c in pairs(s.find_entities_filtered{{position = {{{x}, {y}}}, force = f}}) do
  if c.type ~= 'entity-ghost' and c.type ~= 'item-request-proxy' and c.type ~= 'tile-ghost'
      and (not want or c.name == want) then e = c break end
end
local ghost
if not e then
  for _, c in pairs(s.find_entities_filtered{{position = {{{x}, {y}}}, force = f, type = 'entity-ghost'}}) do
    if not want or c.ghost_name == want then ghost = c break end
  end
end
if not e and not ghost then out{{ok = false, why = 'nothing of the force stands at {x},{y}' .. (want and (' named ' .. want) or '') .. ', not even a ghost'}} return end
local t = e and e.type or ghost.ghost_type
local I = defines.inventory
local id
if invname then id = I[invname]
elseif t == 'roboport' then id = (ip.type == 'repair-tool') and I.roboport_material or I.roboport_robot
elseif t == 'ammo-turret' then id = I.turret_ammo
elseif t == 'artillery-turret' then id = I.artillery_turret_ammo
elseif ip.type == 'module' and t == 'assembling-machine' then id = I.assembling_machine_modules
elseif ip.type == 'module' and t == 'furnace' then id = I.furnace_modules
elseif ip.type == 'module' and t == 'mining-drill' then id = I.mining_drill_modules
elseif ip.type == 'module' and t == 'lab' then id = I.lab_modules
elseif ip.type == 'module' and t == 'beacon' then id = I.beacon_modules
elseif (ip.fuel_value or 0) > 0 and ((e and e.get_inventory(I.fuel)) or (ghost and ghost.ghost_prototype.burner_prototype)) then id = I.fuel
elseif t == 'assembling-machine' or t == 'rocket-silo' then id = I.assembling_machine_input
elseif t == 'furnace' then id = I.furnace_source
elseif t == 'lab' then id = I.lab_input
elseif t == 'reactor' or t == 'boiler' or t == 'burner-generator' then id = I.fuel
else id = I.chest end
local function stock_reach(pos)
  local stock = 0
  for _, net in pairs((f.logistic_networks or {{}})[s.name] or {{}}) do stock = stock + net.get_item_count(item) end
  local reach = false
  for _, r in pairs(s.find_entities_filtered{{type = 'roboport', force = f}}) do
    local c = r.logistic_cell
    if c and c.transmitting then
      local d = c.construction_radius
      if math.abs(pos.x - r.position.x) <= d and math.abs(pos.y - r.position.y) <= d then reach = true break end
    end
  end
  return stock, reach
end
if ghost then
  local size = ip.stack_size
  local spots, left, slot = {{}}, n, 0
  local okr, rc = pcall(function() return ghost.get_recipe() end)
  local crafting = t == 'assembling-machine' or t == 'furnace' or t == 'rocket-silo'
  if crafting and (id == I.crafter_input or id == I.assembling_machine_input or id == I.furnace_source) then
    if okr and rc then
      local k = 0
      for _, ing in pairs(rc.ingredients) do
        if ing.type == 'item' then
          if ing.name == item then slot = k break end
          k = k + 1
        end
      end
    end
    spots[1] = {{inventory = id, stack = slot, count = math.min(n, size)}}
    left = n - math.min(n, size)
  else
    local i = 0
    while left > 0 and i < 1000 do
      local k = math.min(size, left)
      spots[#spots + 1] = {{inventory = id, stack = i, count = k}}
      left = left - k
      i = i + 1
    end
  end
  local plans = ghost.insert_plan or {{}}
  local had = #plans
  plans[#plans + 1] = {{id = {{name = item, quality = 'normal'}}, items = {{in_inventory = spots}}}}
  local ok2, err = pcall(function() ghost.insert_plan = plans end)
  if not ok2 then out{{ok = false, why = 'the ghost of ' .. ghost.ghost_name .. ' took no request: ' .. tostring(err)}} return end
  local stock, reach = stock_reach(ghost.position)
  out{{ok = true, ghost = true, name = ghost.ghost_name, x = ghost.position.x, y = ghost.position.y, inventory = id, asked = n - left, room = n - left, stock = stock, reach = reach, had = had}}
  return
end
local inv = id and e.get_inventory(id)
if not inv then out{{ok = false, why = e.name .. ' has no inventory for ' .. item .. (invname and (' (' .. invname .. ')') or '')}} return end
local size = ip.stack_size
local spots, left, room = {{}}, n, 0
for i = 1, #inv do
  local st = inv[i]
  local free = 0
  if not st.valid_for_read then
    if st.can_set_stack{{name = item, count = 1}} then free = size end
  elseif st.name == item then free = size - st.count end
  room = room + free
  if free > 0 and left > 0 then
    local k = math.min(free, left)
    spots[#spots + 1] = {{inventory = id, stack = i - 1, count = k}}
    left = left - k
  end
end
local asked = n - left
local stock, reach = stock_reach(e.position)
local had = 0
if asked > 0 then
  local plan = {{id = {{name = item, quality = 'normal'}}, items = {{in_inventory = spots}}}}
  local p = s.find_entities_filtered{{type = 'item-request-proxy', position = e.position, force = f}}[1]
  if p and p.proxy_target == e then
    local plans = p.insert_plan
    had = #plans
    plans[#plans + 1] = plan
    p.insert_plan = plans
  else
    s.create_entity{{name = 'item-request-proxy', position = e.position, force = f, target = e, modules = {{plan}}}}
  end
end
out{{ok = true, name = e.name, x = e.position.x, y = e.position.y, inventory = id, asked = asked, room = room, stock = stock, reach = reach, had = had}}
"""


def lua_decon_area(surface, force, area, names=(), cancel=False):
    """``fk decon`` (2.0.62): the deconstruction planner over ``area``, as a player drags it:
    every entity of ``force`` there (only those named in ``names``, when given) ordered out, or
    with ``cancel`` the orders taken back. Replies JSON: {name: count} of what it ordered (or
    cancelled), and ``robots``: the robots inside the roboports it ordered out, which go to
    storage as items when the roboport is taken up."""
    only = json.dumps(sorted(names))
    verb = "cancel_deconstruction" if cancel else "order_deconstruction"
    test = "e.to_be_deconstructed()" if cancel else "not e.to_be_deconstructed()"
    return f"""
local s, f = game.get_surface({_q(surface)}), game.forces[{_q(force)}]
if not s or not f then rcon.print('no surface or force') return end
local only = {{}}
for _, n in pairs(helpers.json_to_table({_q(only)})) do only[n] = true end
local filt = {{area = {_area(area)}, force = f}}
if next(only) then local ns = {{}} for n in pairs(only) do ns[#ns + 1] = n end filt.name = ns end
local by, robots = {{}}, 0
for _, e in pairs(s.find_entities_filtered(filt)) do
  if e.valid and e.type ~= 'character' and {test} then
    local name, port = e.name, e.type == 'roboport' and e.get_inventory(defines.inventory.roboport_robot)
    local held = port and port.get_item_count() or 0
    local ok = e.{verb}(f)                       -- cancel_deconstruction returns nothing
    if {str(cancel).lower()} or ok then
      by[name] = (by[name] or 0) + 1
      if not {str(cancel).lower()} then robots = robots + held end
    end
  end
end
rcon.print(helpers.table_to_json({{by = by, robots = robots}}))
"""


def lua_decon_list(surface, force, things):
    """Order deconstruction of the given entities [(name, x, y)] (found by name and position).
    With no entity of that name there, a ghost of it at that position is ordered out instead:
    the game removes a ghost ordered for deconstruction at once (checked on a laptop test server,
    Factorio 2.0.77, 2026-10-20). A diff names a ghost by the entity it stands for, so before 1.2
    an emptied factory's ghosts were never found and stayed."""
    data = json.dumps([[n, float(x), float(y)] for n, x, y in things])
    return f"""
local s = game.get_surface({_q(surface)})
local n = 0
for _, t in pairs(helpers.json_to_table({_q(data)})) do
  local e = s.find_entity(t[1], {{t[2], t[3]}})
  if not e then
    for _, g in pairs(s.find_entities_filtered{{type = 'entity-ghost', ghost_name = t[1], position = {{t[2], t[3]}}, radius = 0.5}}) do
      if g.position.x == t[2] and g.position.y == t[3] then e = g break end
    end
  end
  if e and e.order_deconstruction({_q(force)}) then n = n + 1 end
end
rcon.print(n)
"""


def lua_unreached(surface, force, points):
    """Of ``points`` [(x, y)], the indices no powered roboport's construction area covers (a cell
    that transmits: the roboport has power), as JSON (a free read; the watcher's world line reads
    the same for the ghosts that stand, ``claude_loop.STATUS_LUA``)."""
    data = json.dumps([[float(x), float(y)] for x, y in points])
    return f"""
local s = game.get_surface({_q(surface)})
local f = game.forces[{_q(force)}]
local boxes = {{}}
for _, r in pairs(s.find_entities_filtered{{type = 'roboport', force = f}}) do
  local c = r.logistic_cell
  if c and c.transmitting and c.construction_radius > 0 then
    local p, d = r.position, c.construction_radius
    boxes[#boxes + 1] = {{p.x - d, p.y - d, p.x + d, p.y + d}}
  end
end
local out = {{}}
for i, p in pairs(helpers.json_to_table({_q(data)})) do
  local ok = false
  for _, b in pairs(boxes) do
    if p[1] >= b[1] and p[1] <= b[3] and p[2] >= b[2] and p[2] <= b[4] then ok = true break end
  end
  if not ok then out[#out + 1] = i end
end
rcon.print(helpers.table_to_json(out))
"""


def lua_stock_and_ghosts(surface, force, names):
    """For each entity name: the items of it in the force's logistic networks on ``surface`` and
    its ghosts waiting there. {name: [stock, ghosts]} as JSON (a free read; ``fk fresh`` warns
    when what it takes up may not come back to the same spot)."""
    return f"""
local s = game.get_surface({_q(surface)})
local f = game.forces[{_q(force)}]
local out = {{}}
for _, n in pairs(helpers.json_to_table({_q(json.dumps(sorted(set(names))))})) do
  local stock = 0
  for _, net in pairs((f.logistic_networks or {{}})[s.name] or {{}}) do stock = stock + net.get_item_count(n) end
  local ghosts = s.count_entities_filtered{{type = 'entity-ghost', ghost_name = n, force = f}}
  out[n] = {{stock, ghosts}}
end
rcon.print(helpers.table_to_json(out))
"""


def lua_void_tiles(surface, points):
    """4.1.2: which of ``points`` ([[x, y], ...], whole tiles) destroy an item dropped there: a
    tile whose prototype has ``destroys_dropped_items`` (lava, lava-hot), and empty space on a
    space platform (off its foundation). Measured 2026-12-03 (docs/RELEASE-4.1.md): every
    inserter type drops into them at full speed and nothing lands; empty space on a planet's
    surface holds the hand like water. -> [[x, y, tile name], ...] as JSON."""
    pts = ",".join(f"{{{int(x)},{int(y)}}}" for x, y in points)
    return f"""
local s = game.get_surface({_q(surface)})
local out = {{}}
for _, p in pairs({{{pts}}}) do
  local t = s.get_tile(p[1], p[2])
  if t.valid and (t.prototype.destroys_dropped_items or (s.platform and t.name == "empty-space")) then
    out[#out + 1] = {{p[1], p[2], t.name}}
  end
end
rcon.print(#out > 0 and helpers.table_to_json(out) or "[]")
"""


def void_tiles(rcon, surface, points):
    """``lua_void_tiles`` read -> {(x, y): tile name} of the points that destroy dropped items."""
    if not points:
        return {}
    text = rcon.lua(lua_void_tiles(surface, points)).strip()
    try:
        return {(int(x), int(y)): str(n) for x, y, n in json.loads(text or "[]")}
    except (ValueError, TypeError):
        raise LinkError(f"void tiles read failed: {text[:300]}") from None


def lua_stuck_hands(surface, area):
    """The inserters in ``area`` that hold an item the assembling machine they feed doesn't use
    (left in the hand by a recipe switch): [[name, x, y, item]] as JSON (1.1.1, a free read)."""
    return f"""
local s = game.get_surface({_q(surface)})
local out = {{}}
for _, e in pairs(s.find_entities_filtered{{area = {_area(area)}, type = "inserter"}}) do
  local h = e.held_stack
  local t = e.drop_target
  if h and h.valid_for_read and t and t.valid and t.type == "assembling-machine" then
    local r = t.get_recipe()
    local used = false
    if r then
      for _, ing in pairs(r.ingredients) do
        if ing.name == h.name then used = true break end
      end
    end
    if not used then out[#out + 1] = {{e.name, e.position.x, e.position.y, h.name}} end
  end
end
rcon.print(#out > 0 and helpers.table_to_json(out) or "[]")
"""


def lua_stale_crafters(surface, area):
    """A recipe switch's leftovers in ``area`` (1.7, Rory 2026-10-21: ``fk fresh`` also deals with
    a one-off crafter whose output slot is full of the old product): an assembling machine whose
    output holds an item its recipe doesn't make, and a chest that holds an item none of the
    machines whose inserters drop into it makes now (the 2005 player's shop: a 1-slot provider
    full of stone furnaces after its crafter went on to labs). [[name, x, y, kind, items]] as JSON,
    kind ``crafter`` or ``chest`` (a free read)."""
    return f"""
local s = game.get_surface({_q(surface)})
local function makes(m)
  local ok, r = pcall(m.get_recipe)
  local out = {{}}
  if ok and r then for _, p in pairs(r.products) do out[p.name] = true end end
  return out, ok and r ~= nil
end
local out, feeds, other = {{}}, {{}}, {{}}
for _, m in pairs(s.find_entities_filtered{{area = {_area(area)}, type = "assembling-machine"}}) do
  local made, has = makes(m)
  local inv = m.get_output_inventory()
  if has and inv then
    local odd = {{}}
    for _, c in pairs(inv.get_contents()) do
      if not made[c.name] then odd[#odd + 1] = c.name end
    end
    if #odd > 0 then out[#out + 1] = {{m.name, m.position.x, m.position.y, "crafter", odd}} end
  end
end
for _, i in pairs(s.find_entities_filtered{{area = {_area(area)}, type = "inserter"}}) do
  local src, dst = i.pickup_target, i.drop_target
  if dst and dst.valid and (dst.type == "container" or dst.type == "logistic-container") then
    local key = dst.unit_number
    if src and src.valid and src.type == "assembling-machine" then
      feeds[key] = feeds[key] or {{chest = dst, made = {{}}}}
      for name in pairs((makes(src))) do feeds[key].made[name] = true end
    else
      other[key] = true          -- fed from a belt or a chest too: what belongs there is unknown
    end
  end
end
for key, f in pairs(feeds) do
  local c = f.chest
  local inv = not other[key] and c.get_inventory(defines.inventory.chest)
  local odd = {{}}
  if inv then
    for _, it in pairs(inv.get_contents()) do
      if not f.made[it.name] then odd[#odd + 1] = it.name end
    end
  end
  if #odd > 0 then out[#out + 1] = {{c.name, c.position.x, c.position.y, "chest", odd}} end
end
rcon.print(#out > 0 and helpers.table_to_json(out) or "[]")
"""


def lua_rip_load(surface, force, points):
    """What taking up the entities at ``points`` [(x, y)] costs the robots (1.1, a free read): how
    many there are and the items they hold (inventories, belt lines, inserter hands), the
    construction robots of the network there, how far its nearest storage is, and a robot's speed
    (tiles/s) and cargo. JSON."""
    data = json.dumps([[float(x), float(y)] for x, y in points])
    return f"""
local s, f = game.get_surface({_q(surface)}), game.forces[{_q(force)}]
local skip = {{["entity-ghost"] = true, ["tile-ghost"] = true, resource = true, character = true,
  ["construction-robot"] = true, ["logistic-robot"] = true, fish = true, corpse = true}}
local belts = {{["transport-belt"] = true, ["underground-belt"] = true, splitter = true,
  loader = true, ["loader-1x1"] = true}}
local seen, n, items, sx, sy = {{}}, 0, 0, 0, 0
for _, t in pairs(helpers.json_to_table({_q(data)})) do
  for _, e in pairs(s.find_entities_filtered{{position = {{t[1], t[2]}}, radius = 0.5}}) do
    local id = e.name .. "@" .. e.position.x .. "," .. e.position.y
    if not skip[e.type] and not seen[id] then
      seen[id] = true
      n, sx, sy = n + 1, sx + e.position.x, sy + e.position.y
      for i = 1, e.get_max_inventory_index() do
        local inv = e.get_inventory(i)
        if inv then items = items + inv.get_item_count() end
      end
      if belts[e.type] then
        for i = 1, e.get_max_transport_line_index() do
          items = items + e.get_transport_line(i).get_item_count()
        end
      end
      if e.type == "inserter" and e.held_stack.valid_for_read then
        items = items + e.held_stack.count
      end
    end
  end
end
local out = {{n = n, items = items}}
if n > 0 then
  local c = {{sx / n, sy / n}}
  local net = s.find_logistic_network_by_position(c, f)
  if net then
    out.robots, out.idle = net.all_construction_robots, net.available_construction_robots
    local best
    for _, st in pairs(net.storages) do
      local d = math.sqrt((st.position.x - c[1]) ^ 2 + (st.position.y - c[2]) ^ 2)
      if not best or d < best then best = d end
    end
    out.dist = best
  end
  local p = prototypes.entity["construction-robot"]
  out.speed = p.speed * 60 * (1 + f.worker_robots_speed_modifier)
  out.cargo = (p.max_payload_size or 1) + f.worker_robots_storage_bonus
end
rcon.print(helpers.table_to_json(out))
"""


_GHOSTS = r"""
local s = game.get_surface(__SURFACE__)
local F = __FORCE__
local d = helpers.json_to_table(__DATA__)
local missed, n, laid = {}, 0, 0
local function miss(k) missed[k] = (missed[k] or 0) + 1 end
local function try(k, fn) if not pcall(fn) then miss(k) end end
-- a blueprint field's runtime name where the two differ
local CB = {circuit_enabled = 'circuit_enable_disable'}
local CB_OF = {
  ['transport-belt'] = {circuit_read_hand_contents = 'read_contents',
    circuit_contents_read_mode = 'read_contents_mode'},
  ['assembling-machine'] = {read_contents = 'circuit_read_contents',
    read_ingredients = 'circuit_read_ingredients'},
}
local FIELD = {input_priority = 'splitter_input_priority', output_priority = 'splitter_output_priority',
  filter = 'splitter_filter'}
local VEC = {pickup_position = 1, drop_position = 1}
local DONE = {entity_number = 1, name = 1, position = 1, direction = 1, tags = 1, recipe = 1, type = 1,
  quality = 1, control_behavior = 1, use_filters = 1, filters = 1, request_filters = 1, items = 1}
local function slot(f, min, max)
  return {value = {type = f.type or 'item', name = f.name, quality = f.quality or 'normal'}, min = min, max = max}
end
local function behaviour(g, cb)
  local c = g.get_or_create_control_behavior()
  if not c then miss('control_behavior') return end
  local of = CB_OF[g.ghost_type] or {}
  for k, v in pairs(cb) do
    if k == 'sections' then
      try('control_behavior.sections', function()
        for _, sec in pairs(v.sections or {}) do
          local x = c.get_section(sec.index) or c.add_section()
          for _, f in pairs(sec.filters or {}) do x.set_slot(f.index, slot(f, f.count or 0)) end
        end
      end)
    else
      try('control_behavior.' .. k, function() c[of[k] or CB[k] or k] = v end)
    end
  end
end
local function requests(g, rf)
  try('request_filters', function()
    local ls = g.get_logistic_sections()
    while #ls.sections > 0 do ls.remove_section(1) end
    for _, sec in pairs(rf.sections or {}) do
      local x = ls.add_section(sec.group)
      for _, f in pairs(sec.filters or {}) do
        local min, max = f.count or 0, f.max_count
        if max and min > max then min = max end
        x.set_slot(f.index, slot(f, min, max))
      end
    end
  end)
  if rf.request_from_buffers ~= nil then
    try('request_filters.request_from_buffers', function() g.request_from_buffers = rf.request_from_buffers end)
  end
  if rf.trash_not_requested then miss('request_filters.trash_not_requested') end
end
-- a pack with landfill: landfill under a ghost on water, as a paste lays it (an offshore pump: its
-- own tile only; the side it pumps from stays water)
local function landfill(g)
  local at = {}
  if g.ghost_type == 'offshore-pump' then
    at[1] = {math.floor(g.position.x), math.floor(g.position.y)}
  else
    local b = g.bounding_box
    for x = math.floor(b.left_top.x), math.ceil(b.right_bottom.x) - 1 do
      for y = math.floor(b.left_top.y), math.ceil(b.right_bottom.y) - 1 do at[#at + 1] = {x, y} end
    end
  end
  for _, p in pairs(at) do
    local t = s.get_tile(p[1], p[2])
    if t.valid and t.collides_with('water_tile') and not t.has_tile_ghost() then
      if s.create_entity{name = 'tile-ghost', inner_name = d.l, position = p, force = F} then laid = laid + 1 end
    end
  end
end
for _, e in ipairs(d.e) do
  local g = s.create_entity{name = 'entity-ghost', inner_name = e.name, position = e.position,
    direction = e.direction, force = F, recipe = e.recipe, type = e.type, quality = e.quality}
  if g then
    n = n + 1
    if d.l then try('landfill', function() landfill(g) end) end
    if e.tags then try('tags', function() g.tags = e.tags end) end
    if e.control_behavior then behaviour(g, e.control_behavior) end
    if e.use_filters ~= nil then try('use_filters', function() g.use_filters = e.use_filters end) end
    for _, f in pairs(e.filters or {}) do
      try('filters', function() g.set_filter(f.index, {name = f.name, quality = f.quality, comparator = f.comparator}) end)
    end
    if e.request_filters then requests(g, e.request_filters) end
    if e.items then try('items', function() g.insert_plan = e.items end) end
    for k, v in pairs(e) do
      if VEC[k] then try(k, function() g[k] = {g.position.x + v[1], g.position.y + v[2]} end)
      elseif not DONE[k] then try(k, function() g[FIELD[k] or k] = v end) end
    end
  else
    miss('ghost not placed: ' .. e.name)
  end
end
local function find(t)
  local pos = {t[2], t[3]}
  for _, x in pairs(s.find_entities_filtered{name = t[1], position = pos}) do
    if not x.to_be_deconstructed() then return x end
  end
  return s.find_entities_filtered{ghost_name = t[1], position = pos}[1]
end
for _, w in ipairs(d.w) do
  local a, b = find(w[1]), find(w[3])
  if a and b then
    try('wires', function()
      local ca, cb = a.get_wire_connector(w[2], true), b.get_wire_connector(w[4], true)
      if not ca.is_connected_to(cb) and not ca.connect_to(cb) then error('refused') end
    end)
  else
    miss('wires')
  end
end
rcon.print(helpers.table_to_json({n = n, missed = missed, landfill = laid}))
"""


def lua_ghosts(surface, force, entities, wires=()):
    """Single ghosts for what a blueprint paste refuses (an offshore pump: the kickoff found it,
    2026-10-18; anything on uncharted ground: the 2.0 run, 2026-10-22), each with what the paste
    would have given it. ``entities``: blueprint entities (``codec.entity_json``): recipe,
    underground end, quality, tags, control behaviour, filters, requests and item requests (fuel)
    go on the ghost, and a field the game won't take on a ghost is counted. ``wires``: [[end,
    connector, end, connector]], each end [name, x, y], found built (not ordered out) or as a
    ghost. Every one of these was checked on a laptop test server (2.0.77, 2026-10-22): a ghost
    keeps them when robots (or a revive) build it. A pack with landfill (``fkcore.pack``): a ghost
    on water gets landfill tile ghosts under it, as a paste lays them (checked on the Sea Block test
    server, 2026-11-01: robots lay the landfill, then build the ghost on it).
    -> JSON {n: ghosts placed, missed: {field: n}, landfill: tile ghosts laid}."""
    data = json.dumps({"e": list(entities), "w": [list(w) for w in wires],
                       "l": _pack.landfill()}, separators=(",", ":"))
    return (_GHOSTS.replace("__SURFACE__", _q(surface)).replace("__FORCE__", _q(force))
            .replace("__DATA__", _q(data)))


def ghosts(rcon, surface, force, entities, wires=(), chunk=None):
    """:func:`lua_ghosts` in RCON-sized calls: the entities in batches of about ``chunk``
    characters, then the wires (both ends placed by then). -> {n, missed, landfill} summed."""
    n, missed, laid = 0, {}, 0
    chunk = chunk or CHUNK

    def call(es, ws):
        nonlocal n, laid
        reply = rcon.lua(lua_ghosts(surface, force, es, ws)).strip()
        try:
            got = json.loads(reply)
            n += int(got.get("n") or 0)
            laid += int(got.get("landfill") or 0)
            m = got.get("missed")           # Lua's empty table comes back as a JSON list
            for k, v in (m.items() if isinstance(m, dict) else ()):
                missed[k] = missed.get(k, 0) + int(v)
        except (ValueError, TypeError, AttributeError):
            raise LinkError(f"single ghosts failed: {reply[:300]}") from None

    for batch in _batches(entities, chunk):
        call(batch, [])
    for batch in _batches(wires, chunk):
        call([], batch)
    return {"n": n, "missed": missed, "landfill": laid}


def _batches(items, chunk):
    batch, size = [], 0
    for it in items:
        k = len(json.dumps(it, separators=(",", ":")))
        if batch and size + k > chunk:
            yield batch
            batch, size = [], 0
        batch.append(it)
        size += k
    if batch:
        yield batch


def lua_say(text):
    return f"game.print({_q(text)}) rcon.print('ok')"


def lua_destroy(surface, area, names=None, players=False):
    """Lab only: remove the area's entities (never characters). What a player placed (it has a
    ``last_user``: Rory's editor power on the lab, 2026-10-20) stays unless ``players``: a tool
    clearing its own test area never takes a person's change with it."""
    filt = f", name = {{{', '.join(_q(n) for n in names)}}}" if names else ""
    keep = "" if players else " and not e.last_user"
    return f"""
local s = game.get_surface({_q(surface)})
local n = 0
for _, e in pairs(s.find_entities_filtered{{area = {_area(area)}{filt}}}) do
  if e.type ~= 'character'{keep} and e.destroy() then n = n + 1 end
end
rcon.print(n)
"""


def lua_generate(surface, force, center, radius_chunks):
    """Generate (and chart for ``force``) the chunks around cell ``center``: a paste can only
    build on generated ground, and a new surface has almost none."""
    center = _cells.area(_cells.area_text((*center, *center)))[:2]
    return f"""
local s = game.get_surface({_q(surface)})
s.request_to_generate_chunks({{{center[0]}, {center[1]}}}, {radius_chunks})
s.force_generate_chunk_requests()
local r = {radius_chunks} * 32
game.forces[{_q(force)}].chart(s, {{{{{center[0]} - r, {center[1]} - r}}, {{{center[0]} + r, {center[1]} + r}}}})
local n = 0
for _ in s.get_chunks() do n = n + 1 end
rcon.print(n)
"""


def lua_generate_area(surface, force, area):
    """Generate (and chart for ``force``) exactly the chunks under ``area`` (a box of cells) and
    no others, so a paste in a lab region generates nothing outside it; prints how many of them
    are generated."""
    x0, y0, x1, y1 = _cells.area(_cells.area_text(area))
    cx0, cy0, cx1, cy1 = x0 // 32, y0 // 32, x1 // 32, y1 // 32
    return f"""
local s = game.get_surface({_q(surface)})
local n = 0
for cx = {cx0}, {cx1} do
  for cy = {cy0}, {cy1} do
    if not s.is_chunk_generated({{cx, cy}}) then s.request_to_generate_chunks({{cx * 32 + 16, cy * 32 + 16}}, 0) end
  end
end
s.force_generate_chunk_requests()
game.forces[{_q(force)}].chart(s, {_area(area)})
for cx = {cx0}, {cx1} do
  for cy = {cy0}, {cy1} do
    if s.is_chunk_generated({{cx, cy}}) then n = n + 1 end
  end
end
rcon.print(n)
"""


def lua_seed(surface, tiles, amount=100000):
    """Lab only: put resource ``name`` under the given tiles {name: [(x, y)]} (lab terrain: a
    drill can only be placed on ore). A tile that has ore already keeps it (2.0.56: ore copied
    from the world with ``fk lab --copy-ore``; the game would stack a second resource on it)."""
    data = json.dumps({k: [[int(x), int(y)] for x, y in v] for k, v in tiles.items()})
    return f"""
local s = game.get_surface({_q(surface)})
local n = 0
for name, ts in pairs(helpers.json_to_table({_q(data)})) do
  for _, t in pairs(ts) do
    local area = {{{{t[1] + 0.1, t[2] + 0.1}}, {{t[1] + 0.9, t[2] + 0.9}}}}
    if s.count_entities_filtered{{area = area, type = 'resource'}} == 0 and
        s.create_entity{{name = name, position = {{t[1] + 0.5, t[2] + 0.5}}, amount = {amount}}} then
      n = n + 1
    end
  end
end
rcon.print(n)
"""


def lua_grid(surface, area):
    """'<poles> <poles with a copper wire> <electric networks>' in the area."""
    return f"""
local s = game.get_surface({_q(surface)})
local wired, nets, n = 0, {{}}, 0
for _, p in pairs(s.find_entities_filtered{{area = {_area(area)}, type = 'electric-pole'}}) do
  n = n + 1
  local c = p.get_wire_connector(defines.wire_connector_id.pole_copper, false)
  if c and c.connection_count > 0 then wired = wired + 1 end
  if p.electric_network_id then nets[p.electric_network_id] = true end
end
local k = 0
for _ in pairs(nets) do k = k + 1 end
rcon.print(n .. ' ' .. wired .. ' ' .. k)
"""


def lua_alerts(force, tag="alerts"):
    """The alert panel of every player of ``force``, connected or not: one row per alert and
    player (type name, surface, tick, target or prototype name, position; message and icon for a
    custom alert), and every force's player count. Written to script-output; the reply is the
    number of rows."""
    return f"""
local f = game.forces[{_q(force)}]
if not f then rcon.print('no force ' .. {_q(force)}) return end
local names = {{}}
for k, v in pairs(defines.alert_type) do names[v] = k end
local forces = {{}}
for _, g in pairs(game.forces) do forces[g.name] = {{players = #g.players, connected = #g.connected_players}} end
local rows, players = {{}}, {{}}
for _, p in pairs(f.players) do
  local n = 0
  for si, by_type in pairs(p.get_alerts{{}}) do
    local surface = game.get_surface(si)
    for t, list in pairs(by_type) do
      for _, a in pairs(list) do
        n = n + 1
        local row = {{type = names[t] or tostring(t), surface = surface and surface.name or tostring(si), tick = a.tick, player = p.name}}
        local target = a.target
        if target and target.valid then
          if target.type == 'entity-ghost' then row.target = target.ghost_name row.ghost = true else row.target = target.name end
        elseif a.prototype then row.target = a.prototype.name end
        local pos = a.position
        if not pos and target and target.valid then pos = target.position end
        if pos then row.x = pos.x row.y = pos.y end
        if a.message then row.message = a.message end
        if a.icon then row.icon = (a.icon.type or 'item') .. '/' .. a.icon.name end
        rows[#rows + 1] = row
      end
    end
  end
  players[#players + 1] = {{name = p.name, connected = p.connected, alerts = n}}
end
helpers.write_file('fk5/{tag}.json', helpers.table_to_json({{tick = game.tick, force = f.name, players = players, forces = forces, alerts = rows}}), false)
rcon.print(#rows)
"""


#: Statistics windows -> defines.flow_precision_index names.
WINDOWS = {"5s": "five_seconds", "1min": "one_minute", "10min": "ten_minutes",
           "1h": "one_hour", "10h": "ten_hours", "50h": "fifty_hours",
           "250h": "two_hundred_fifty_hours", "1000h": "one_thousand_hours"}


#: what ``fk stats`` can read (4.3.0): each a LuaFlowStatistics, and which of its categories is
#: the "made" side (the panel's left column) and which the "used" side
SOURCES = {"item": ("f.get_item_production_statistics(s)", "input", "output"),
           "fluid": ("f.get_fluid_production_statistics(s)", "input", "output"),
           "pollution": ("game.get_pollution_statistics(s)", "input", "output"),
           "kills": ("f.get_kill_count_statistics(s)", "input", "output"),
           "built": ("f.get_entity_build_count_statistics(s)", "input", "output"),
           "power": ("pole.electric_network_statistics", "output", "input")}


def lua_stats(force, surface, items=None, window="1min", tag="stats", fluids=False, series=0,
              source=None, network=None, at=None):
    """The game's own statistics on ``surface`` over ``window``, the graphs a player opens:
    ``source`` "item" (default; ``fluids``: "fluid") the production panel, "pollution" the
    pollution graph (made = emitted, used = absorbed, per entity or tile), "kills" (made = what
    the force killed, used = what it lost), "built" (made = built, used = mined), "power" an
    electric network's graph (made = produced per entity, used = consumed; the flows are J per
    tick). Per name: the flow over the window per minute (power: J/tick) and as a count, and the
    totals since the map began; every name with a total when ``items`` is None. ``series``
    (2.0.70): also the window's 300 samples in that many points, oldest first (``made_series``,
    ``used_series``: counts per point; power: mean J/tick per point). Power reads the network of
    the force's pole nearest ``at`` (within 1.5 tiles) or the network ``network``; with neither it
    lists the surface's networks (``networks``: id, poles, one pole, made and used J/tick) and
    reads none. Written to script-output."""
    source = source or ("fluid" if fluids else "item")
    stat, made_c, used_c = SOURCES[source]
    want = "nil" if not items else "{" + ", ".join(_q(i) for i in items) + "}"
    proto = {"item": "item", "fluid": "fluid"}.get(source)
    check = f"prototypes.{proto}[n]" if proto else "true"
    power = source == "power"
    if power:
        if at is not None:
            x, y = (float(v) for v in at)
            pick = (f"for _, e in pairs(s.find_entities_filtered{{type = 'electric-pole', force = f, "
                    f"area = {{{{{x} - 1.5, {y} - 1.5}}, {{{x} + 1.5, {y} + 1.5}}}}}}) do\n"
                    f"  local d = (e.position.x - {x}) ^ 2 + (e.position.y - {y}) ^ 2\n"
                    f"  if d <= 2.25 + 1e-6 and (bd == nil or d < bd) then pole, bd = e, d end\n"
                    f"end\n"
                    f"if not pole then out.why = 'no electric pole of force ' .. f.name .. "
                    f"' within 1.5 tiles of {x:g},{y:g}' return done() end")
        else:
            pick = f"""local nets, want = {{}}, {int(network) if network is not None else 'nil'}
for _, e in pairs(s.find_entities_filtered{{type = 'electric-pole', force = f}}) do
  local id = e.electric_network_id
  if id then
    if id == want then pole = e break end
    local n = nets[id]
    if not n then n = {{id = id, poles = 0, pole = {{e.name, e.position.x, e.position.y}}, e = e}} nets[id] = n end
    n.poles = n.poles + 1
  end
end
if want and not pole then out.why = 'no electric network ' .. want .. ' on ' .. s.name .. ' (fk stats with power and no network lists them)' return done() end
if not want then
  local list = {{}}
  for _, n in pairs(nets) do
    local es, made, used = n.e.electric_network_statistics, 0, 0
    for k in pairs(es.output_counts) do made = made + es.get_flow_count{{name = k, category = 'output', precision_index = p, count = false}} end
    for k in pairs(es.input_counts) do used = used + es.get_flow_count{{name = k, category = 'input', precision_index = p, count = false}} end
    list[#list + 1] = {{id = n.id, poles = n.poles, pole = n.pole, made = made, used = used}}
  end
  out.networks = list
  return done()
end"""
        pick = ("local pole, bd = nil, nil\n" + pick + "\n"
                "out.pole = {pole.name, pole.position.x, pole.position.y}\n"
                "out.network = pole.electric_network_id\n"
                "if not out.network then out.why = 'the pole there is on no electric network' "
                "return done() end")
    else:
        pick = ""
    count = "false" if power else "true"
    return f"""
local f = game.forces[{_q(force)}]
local s = game.get_surface({_q(surface)})
if not f or not s then rcon.print('no force or surface') return end
local p = defines.flow_precision_index[{_q(WINDOWS[window])}]
local out = {{tick = game.tick, force = f.name, surface = s.name, window = {_q(window)}, source = {_q(source)}, items = {{}}}}
local function done()
  helpers.write_file('fk5/{tag}.json', helpers.table_to_json(out), false)
  rcon.print(#out.items)
end
{pick}
local st = {stat}
{"out.pollution = s.get_total_pollution()" if source == "pollution" else ""}
local names, want, points = {{}}, {want}, {int(series)}
if want then for _, n in pairs(want) do names[n] = true end else
  for n in pairs(st.input_counts) do names[n] = true end
  for n in pairs(st.output_counts) do names[n] = true end
end
local function graph(n, c)
  local out, per = {{}}, {{}}
  for k = 1, points do out[k] = 0 per[k] = 0 end
  for i = 1, 300 do
    local k = points - math.floor((i - 1) * points / 300)
    out[k] = out[k] + st.get_flow_count{{name = n, category = c, precision_index = p, sample_index = i, count = {count}}}
    per[k] = per[k] + 1
  end
  if {'true' if power else 'false'} then for k = 1, points do out[k] = out[k] / per[k] end end
  return out
end
local rows = out.items
for n in pairs(names) do
  if {check} then
    local function flow(c, count) return st.get_flow_count{{name = n, category = c, precision_index = p, count = count}} end
    local row = {{name = n, made_total = st.get_{made_c}_count(n), used_total = st.get_{used_c}_count(n), made_per_min = flow('{made_c}', false), used_per_min = flow('{used_c}', false)}}
    if not {'true' if power else 'false'} then row.made, row.used = flow('{made_c}', true), flow('{used_c}', true) end
    if points > 0 then row.made_series, row.used_series = graph(n, '{made_c}'), graph(n, '{used_c}') end
    rows[#rows + 1] = row
  else
    rows[#rows + 1] = {{name = n, unknown = true}}
  end
end
done()
"""


def lua_chart(force, surface):
    """How many of the surface's generated chunks ``force`` has charted, and their chunk box."""
    return f"""
local f = game.forces[{_q(force)}]
local s = game.get_surface({_q(surface)})
if not f or not s then rcon.print('no force or surface') return end
local n, total, x0, y0, x1, y1 = 0, 0, nil, nil, nil, nil
for c in s.get_chunks() do
  total = total + 1
  if f.is_chunk_charted(s, {{c.x, c.y}}) then
    n = n + 1
    if not x0 or c.x < x0 then x0 = c.x end
    if not y0 or c.y < y0 then y0 = c.y end
    if not x1 or c.x > x1 then x1 = c.x end
    if not y1 or c.y > y1 then y1 = c.y end
  end
end
rcon.print(helpers.table_to_json({{tick = game.tick, force = f.name, surface = s.name, charted = n, chunks = total, box = x0 and {{x0, y0, x1, y1}} or nil}}))
"""


def lua_produced(force, surface, items):
    names = ", ".join(_q(i) for i in items)
    return f"""
local st = game.forces[{_q(force)}].get_item_production_statistics({_q(surface)})
local out = {{tick = game.tick}}
for _, n in pairs({{{names}}}) do out[n] = st.get_input_count(n) end
rcon.print(helpers.table_to_json(out))
"""


CHUNK = 3000


def paste(rcon, surface, force, bp, at, chunk=CHUNK):
    """A named paste of any size: a long blueprint string travels in RCON-sized chunks into
    ``storage.fk5_bp`` (save data only; nothing is registered), then one superforced build reads
    it and clears it. -> the reply of the build (the number of entities placed)."""
    if len(bp) <= chunk:
        return rcon.lua(lua_paste(surface, force, bp, at))
    parts = [bp[i:i + chunk] for i in range(0, len(bp), chunk)]
    rcon.lua(f"storage.fk5_bp = {_q(parts[0])} rcon.print(#storage.fk5_bp)")
    for p in parts[1:]:
        rcon.lua(f"storage.fk5_bp = storage.fk5_bp .. {_q(p)} rcon.print(#storage.fk5_bp)")
    got = rcon.lua("rcon.print(#storage.fk5_bp)").strip()
    if got != str(len(bp)):
        rcon.lua("storage.fk5_bp = nil rcon.print('cleared')")
        raise LinkError(f"blueprint arrived with {got} of {len(bp)} characters")
    body = lua_paste(surface, force, "__BP__", at).replace(_q("__BP__"), "storage.fk5_bp")
    reply = rcon.lua(body)
    rcon.lua("storage.fk5_bp = nil rcon.print('cleared')")
    return reply


def read_output(rcon, lua, tag, what, keep=True):
    """Run Lua that writes ``fk5/<tag>.json`` into script-output and replies with a count; ->
    the file's JSON. ``keep=False`` removes the file once read (best effort: the game server's
    user owns it), for reads made on every agent command, like the alert panel."""
    n = rcon.lua(lua)
    if not n.strip().isdigit():
        raise LinkError(f"{what} failed: {n.strip()[:300]}")
    # 46-pairbox: the game writes the file on its own thread after the reply, and a big one over
    # a network share (the T6 flower's paste answer, 8.8 MB, 48000 ghosts) lands a second or two
    # later: read_answer waits for it (3.3: through the gateway for a Relay)
    return read_answer(rcon, f"fk5/{tag}.json", what, keep=keep)


def snapshot(rcon, surface, area, tag="snap", keep=True):
    """Capture ``area``; -> the capture dict (read back from script-output). The file name
    carries the process id, so several tools can snapshot at once; ``keep=False`` removes it
    once read (a look, made on every agent command)."""
    tag = f"{tag}-{os.getpid()}"
    return read_output(rcon, lua_snapshot(surface, area, tag), tag, "snapshot", keep)


def alerts(rcon, force, tag="alerts"):
    """The raw alert panel read of ``force`` (``lua_alerts``); ``fkcore.alerts.normalise`` it."""
    tag = f"{tag}-{os.getpid()}"
    return read_output(rcon, lua_alerts(force, tag), tag, "alerts", keep=False)


def stats(rcon, force, surface, items=None, window="1min", tag="stats", fluids=False, series=0,
          source=None, network=None, at=None):
    """The raw statistics read (``lua_stats``)."""
    if window not in WINDOWS:
        raise LinkError(f"a statistics window is one of {', '.join(WINDOWS)}, got {window!r}")
    if source is not None and source not in SOURCES:
        raise LinkError(f"a statistics source is one of {', '.join(SOURCES)}, got {source!r}")
    tag = f"{tag}-{os.getpid()}"
    return read_output(rcon, lua_stats(force, surface, items, window, tag, fluids, series, source,
                                       network, at), tag, "stats", keep=False)


def chart(rcon, force, surface):
    """The raw chart read (``lua_chart``): a small reply, no file."""
    text = rcon.lua(lua_chart(force, surface)).strip()
    try:
        return json.loads(text)
    except ValueError:
        raise LinkError(f"chart failed: {text[:300]}") from None


def lua_stock(force, surface):
    """What the base holds, per item: the chests' inventories, the roboports' (robots in their
    robot slots, repair packs in their material slots) and the character's own pack, summed apart.
    A robot in a chest is an item: it flies only from a roboport (2.0.18: the 0928 player needed
    three Lua probes to find 28 of the kit's 50 logistic robots sitting in a storage chest)."""
    return f"""
local f = game.forces[{_q(force)}]
local s = game.get_surface({_q(surface)})
if not f or not s then rcon.print('no force or surface') return end
local chest, port, pack, flying = {{}}, {{}}, {{}}, {{}}
local function add(into, inv)
  if not inv or not inv.valid then return end
  for _, it in pairs(inv.get_contents()) do into[it.name] = (into[it.name] or 0) + it.count end
end
for _, e in pairs(s.find_entities_filtered{{force = f, type = {{'logistic-container', 'container'}}}}) do
  add(chest, e.get_inventory(defines.inventory.chest))
end
for _, r in pairs(s.find_entities_filtered{{force = f, type = 'roboport'}}) do
  add(port, r.get_inventory(defines.inventory.roboport_robot))
  add(port, r.get_inventory(defines.inventory.roboport_material))
end
for _, p in pairs(game.players) do
  if p.character and p.force == f then
    add(pack, p.character.get_inventory(defines.inventory.character_main))
  end
end
for _, e in pairs(s.find_entities_filtered{{force = f, type = {{'logistic-robot', 'construction-robot'}}}}) do
  flying[e.name] = (flying[e.name] or 0) + 1
end
rcon.print(helpers.table_to_json({{tick = game.tick, force = f.name, surface = s.name,
                                   chest = chest, port = port, pack = pack, flying = flying}}))
"""


def stock(rcon, force, surface):
    """The raw stock read (``lua_stock``): a small reply, no file."""
    text = rcon.lua(lua_stock(force, surface)).strip()
    try:
        return json.loads(text)
    except ValueError:
        raise LinkError(f"stock failed: {text[:300]}") from None
