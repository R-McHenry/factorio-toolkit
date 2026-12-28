"""The planner game (K10-K13).

A private game on the player's machine, started from the run's own map at its first tick. It
never touches the live game (K10). Time stands still in it except while a play moves it on; the
same save with the same actions gives the same game (K11). A save state is named, and can be
saved, loaded and listed (K12). Every write and read of part 18 works on it by the same calls;
the planner adds only time control, save states and free building (K13).

Its files are in ``<folder>/planner``: ``config.ini``, ``server-settings.json``, ``rcon.pw``,
``state.json`` (the server's process and ports), ``server.log`` and ``write/`` (the game's
write-data: ``saves/``, ``mods/``, ``script-output/``). A save state ``NAME`` is
``write/saves/NAME.zip``, with the game folder's record kept beside it as ``NAME.record.jsonl``
and put back when it loads (X17).

A planner started with ``kickoff`` begins fresh (K10): a new nauvis from map-gen settings and a
seed, nothing researched (the ``fk-fresh`` scenario), saved as ``bare``; then the kit is set up
by one generic Lua call (a Lua file: the library's ``kit/kickoff.lua`` unless another is given)
and the result saved as ``start``. ``world.json`` beside the server's files says which surface
and force the planner plays on, and how it was started; ``attach`` and a later ``start`` read it.

A fresh start holds one player (K10). A headless game whose force has no player charts nothing:
its radars work and reveal no ground. A player record is made only by a game client joining, so
the library keeps one bare ``fk-fresh`` map that already holds a player of force ``player``
(offline, a spectator with no character): ``kit/player-map.zip``, made by
``tools/player_map.py``. A kickoff loads it, gives nauvis the map-gen settings and the seed asked
for, clears the surface and generates the start again (``remake``), and that is ``bare``. With
``player_map=False`` the map is made from the scenario instead and has no player.
"""
from __future__ import annotations

import json
import os
import shutil
import time

from ..game import link
from ..game import server as srv
from ..game.game import Game
from ..game.server import Server, alive as _alive, default_factorio
from ..report import Misuse
from . import rest

__all__ = ["PlannerGame", "start", "attach", "running", "default_factorio", "MAX_SPEED",
           "read_world", "kickoff_map_gen", "run_kit", "remake", "KIT_LUA", "KIT_MAP_GEN",
           "KIT_PLAYER_MAP", "NO_PLAYER"]

#: the speed the planner's ticks run at unless ``speed`` sets another: as fast as the machine
#: allows. With nothing moving its time the game is at ``rest.REST_SPEED``
MAX_SPEED = 1000
BOOT_S = 90
#: how long a save may take
SAVE_S = 60
STEAM_EXE = srv.STEAM_EXE
#: the planner's own scenario, in ``fk/planner/scenario``
SCENARIO = "fk-planner"
#: the scenario of a planner started fresh: the map-gen settings' nauvis and nothing else
FRESH_SCENARIO = "fk-fresh"
#: a fresh start's map-gen settings and kit setup, unless others are given: library files a
#: player copies to change (``fk/library/kit``)
KIT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library",
                       "kit")
KIT_LUA = os.path.join(KIT_DIR, "kickoff.lua")
KIT_MAP_GEN = os.path.join(KIT_DIR, "map-gen.json")
#: the bare map a fresh start is made from: ``fk-fresh``'s nauvis holding one player of force
#: ``player``, offline, a spectator with no character (``tools/player_map.py`` makes it)
KIT_PLAYER_MAP = os.path.join(KIT_DIR, "player-map.zip")
#: what a start with no player is told
NO_PLAYER = ("no player on the force: this game charts nothing, and its radars reveal no "
             "ground")
#: the chunks a new map generates round its start, and the chunks a player who joins there
#: charts: each way from the start's own chunk
_START_CHUNKS = (-7, 6)
_START_CHART = (-2, 2)
#: a new map takes longer to answer than a save does: the starting area is generated first
FRESH_BOOT_S = 240
#: the game's own mods, on or off in a mod list, never in a mods folder
BUILT_IN = ("base", "elevated-rails", "quality", "space-age")
_NO_WINDOW = srv.NO_WINDOW


class PlannerGame(Game):
    kind = "planner"

    #: a paste on the planner is built at once, at no cost, when asked (K13)
    free = True
    #: what the kit printed when the planner began from a kickoff (K10), else None
    kickoff_report = None

    def __init__(self, rcon, folder: str, surface: str = "lab", force: str = "lab", *,
                 root: str | None = None, exe: str | None = None):
        super().__init__(rcon, folder, surface, force)
        self.root = root or os.path.join(folder, "planner")
        self.exe = exe
        self.server = Server(self.root, name="fk planner", description="the run's own map, planned",
                             exe=exe, own_mods=os.path.join(folder, "mods"))
        self.save_name = "start"
        self._pace = None           # the speed ticks run at, once it is read or set (``pace``)
        self._awake = False         # whether this handle has moved the planner's time (``wake``)

    @property
    def proc(self):
        return self.server.proc

    @property
    def pid(self):
        """The game's process, or None while there is none: what it holds can be read there
        (X23)."""
        return (self.server.state or self._state() or {}).get("pid")

    # -- paths ----------------------------------------------------------------------------------

    @property
    def write_dir(self) -> str:
        return os.path.join(self.root, "write")

    @property
    def saves_dir(self) -> str:
        return os.path.join(self.write_dir, "saves")

    @property
    def script_output(self) -> str:
        return os.path.join(self.write_dir, "script-output")

    def save_path(self, name: str) -> str:
        return os.path.join(self.saves_dir, f"{name}.zip")

    def record_path(self, name: str) -> str:
        return os.path.join(self.saves_dir, f"{name}.record.jsonl")

    def read_script_output(self, tag: str, wait_s: float = 10.0) -> str:
        """A JSON file the game wrote with ``helpers.write_file`` (it lands on the game's own
        thread, just after the reply), read once it is whole, and removed."""
        return json.dumps(link.read_file(self.script_output, tag, keep=False, wait=wait_s))

    # -- the process -----------------------------------------------------------------------------

    def _state(self) -> dict | None:
        return self.server.read_state()

    def tick(self) -> int:
        return int(self.lua("rcon.print(game.tick)").strip())

    def version(self) -> str:
        return self.lua("rcon.print(helpers.game_version or game.active_mods['base'])").strip()

    def _boot(self, name: str, scenario: str | None = None, boot_s: float = BOOT_S):
        """The server from save state ``name`` (or, with ``scenario``, from that scenario of
        ``write/scenarios``), paused: at rest, or fast where this process moves its time
        already (``wake``)."""
        if not self.exe or not os.path.exists(self.exe):
            raise Misuse(f"no Factorio at {self.exe!r}: give factorio= or set FK_FACTORIO")
        if not scenario and not os.path.exists(self.save_path(name)):
            raise Misuse(f"no save state {name} in {self.saves_dir}")
        self.server.exe = self.exe
        speed = (f"game.speed = {self.pace:g} {rest.MOVER} = {os.getpid()}" if self._awake
                 else f"game.speed = {rest.REST_SPEED}")
        try:
            self.rcon = self.server.start(
                save=None if scenario else self.save_path(name), scenario=scenario,
                boot_s=boot_s, probe=f"game.tick_paused = true {speed} rcon.print(game.tick)")
        except srv.ServerError as exc:
            raise link.LinkError(str(exc)) from None
        self.save_name = name

    # -- time control (K11) ------------------------------------------------------------------

    @property
    def pace(self) -> float:
        """The speed this planner's ticks run at: ``MAX_SPEED``, or what ``speed`` set
        (``state.json`` keeps it for the processes after this one)."""
        if self._pace is None:
            self._pace = float((self._state() or {}).get("pace") or MAX_SPEED)
        return self._pace

    def wake(self) -> float:
        """Have the planner fast from now until this process is gone (``fk.planner.rest``);
        returns the speed its ticks run at. ``run_to`` does it; a play does it before its first
        reads, which come before any run of time."""
        if not self._awake:
            if self._state() is not None:
                rest.mind(self.root)
            self._awake = True
        me = os.getpid()
        return float(self.lua(f"if {rest.MOVER} ~= {me} then {rest.MOVER} = {me} "
                              f"game.speed = {self.pace:g} end rcon.print(game.speed)").strip()
                     or 1)

    def run_to(self, tick: int, wait_s: float | None = None):
        """Move time on to ``tick`` and stop. A game that stands still for the time these ticks may
        take is given up; one that only runs slowly, on a busy computer, is waited for. With
        ``wait_s`` that is the whole time it gets."""
        now = self.tick()
        n = int(tick) - now
        if n < 0:
            raise Misuse(f"tick {tick} is past: the game is at {now}")
        if n == 0:
            return now
        speed = self.wake()
        budget = wait_s if wait_s is not None else max(30.0, n / 60.0 / max(speed, 0.01) * 3 + 30)
        self.lua(f"game.tick_paused = true game.ticks_to_run = {n} rcon.print('ok')")
        began = since = time.monotonic()
        least = n
        while time.monotonic() - since < budget:
            left = int((self.lua("rcon.print(game.ticks_to_run)").strip() or "0"))
            if left == 0:
                return self.tick()
            if left < least and wait_s is None:
                least, since = left, time.monotonic()
            # not before it can be there at its speed; most games are slower than MAX_SPEED
            time.sleep(link.pause(began, min(1.0, max(0.002, left / 60.0 / max(speed, 0.01))),
                                  1.0))
        raise link.LinkError(f"the game did not run {n} ticks within {budget:.0f} s")

    def hold(self) -> int:
        """Stop time where it is (K6): the ticks a ``run_to`` still had to run are dropped, and
        it returns at the tick the game stands at. Returns that tick."""
        return int(self.lua("game.tick_paused = true game.ticks_to_run = 0 "
                            "rcon.print(game.tick)").strip())

    def speed(self, factor: float):
        """Ticks run ``factor`` times as fast (1 is real time), from now on: in this process, in
        one that is moving the planner's time, and in those after it."""
        factor = float(factor)
        if not 0.01 <= factor <= MAX_SPEED:
            raise Misuse(f"speed {factor}: from 0.01 to {MAX_SPEED} (1 is real time)")
        self._pace = factor
        self._note(pace=factor)
        return self.lua(f"if {rest.MOVER} then game.speed = {factor} end "
                        f"rcon.print({factor})").strip()

    # -- save states (K12) ---------------------------------------------------------------------

    def save(self, name: str):
        """Save state ``name`` (one word)."""
        if not name or any(c in name for c in "\\/:*?\"<>| "):
            raise Misuse(f"a save state's name is one word, got {name!r}")
        path = self.save_path(name)

        def there():
            """What tells one file of that name from the next, None where there is none."""
            try:
                s = os.stat(path)
            except OSError:
                return None
            return s.st_mtime_ns, s.st_ino, s.st_size

        def whole():
            """Whether a new file is there and the game has let go of it."""
            if there() in (None, before):
                return False
            try:
                open(path, "rb").close()
            except OSError:
                return False
            return True
        before = there()
        ask = f"game.server_save('{name}') rcon.print(game.tick)"
        tick = self.lua(ask).strip()
        # the game writes NAME.tmp.zip and moves it here whole
        began = asked = time.monotonic()
        while not whole():
            now = time.monotonic()
            if now - began > SAVE_S:
                raise link.LinkError(f"the game did not write {path}")
            # it passes over a save asked for while it ends the one before
            if now - asked > 1 and not os.path.exists(path[:-4] + ".tmp.zip"):
                self.lua(ask)
                asked = now
            time.sleep(link.pause(began, 0.005))
        rec = os.path.join(self.folder, "record.jsonl")
        if os.path.exists(rec):
            shutil.copyfile(rec, self.record_path(name))
        elif os.path.exists(self.record_path(name)):
            os.remove(self.record_path(name))
        return int(tick)

    def load(self, name: str):
        """Load save state ``name``: the server is restarted from it, paused, its ticks to run
        at the speed they had. Refused while a play of another process runs on this planner
        (K36)."""
        from . import background, checkpoints
        background.refuse_load(self.folder, name)
        if not os.path.exists(self.save_path(name)):
            raise Misuse(f"no save state {name} (saves: {', '.join(self.saves()) or 'none'})")
        pace = self.pace                            # read before the server's new state is written
        self.stop()
        self._boot(name)
        self._note_save(name)
        if pace != MAX_SPEED:
            self._note(pace=pace)
        self._restore_record(name)
        checkpoints.used(self.folder, name)         # K38

    def _restore_record(self, name: str):
        """The game folder's record (X17) as it was when save state ``name`` was saved."""
        rec = os.path.join(self.folder, "record.jsonl")
        if os.path.exists(self.record_path(name)):
            shutil.copyfile(self.record_path(name), rec)
        elif os.path.exists(rec):
            os.remove(rec)

    def _note_save(self, name: str):
        """``state.json`` says which save state the running game came from."""
        self._note(save=name)

    def _note(self, **fields):
        """Fields of ``state.json`` while the planner runs."""
        st = self.server.state or self._state() or {}
        if st:
            st = dict(st, **fields)
            self.server.state = st
            with open(self.server.state_path, "w", encoding="utf-8") as f:
                json.dump(st, f)

    def saves(self) -> tuple:
        if not os.path.isdir(self.saves_dir):
            return ()
        return tuple(sorted(f[:-4] for f in os.listdir(self.saves_dir) if f.endswith(".zip")))

    def stop(self):
        """Stop the planner game's process."""
        st = self._state()
        self.server.close_rcon()
        if getattr(self.rcon, "close", None):
            try:
                self.rcon.close()
            except Exception:                       # noqa: BLE001: it is being stopped
                pass
        if self.server.proc is None and st:
            srv.kill(st.get("pid"), wait_s=30)
        else:
            self.server.stop()


def _world_path(root: str) -> str:
    return os.path.join(root, "world.json")


def read_world(folder: str) -> dict | None:
    """``<folder>/planner/world.json``: the surface and force the planner plays on and how it
    was started (``{"surface", "force", "kickoff": {"seed", "kit", "report"}}``), or None for a
    planner started before the file or from the lab scenario."""
    try:
        with open(_world_path(os.path.join(os.path.abspath(folder), "planner")),
                  encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def kickoff_map_gen(seed=None, map_gen: dict | None = None) -> dict:
    """The map-gen settings of a fresh start: ``map_gen`` (default the library's
    ``kit/map-gen.json``) with ``seed`` in place of its own where one is given."""
    if map_gen is None:
        with open(KIT_MAP_GEN, encoding="utf-8") as f:
            map_gen = json.load(f)
    gen = dict(map_gen)
    if seed is not None and seed is not True:
        if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed < 2 ** 32:
            raise Misuse(f"a map seed is a whole number from 0 to 2^32-1, got {seed!r}")
        gen["seed"] = seed
    return gen


def run_kit(game, kit: str | None = None) -> dict:
    """Set the kit up on ``game`` (a fresh map): the Lua file ``kit`` (default the library's
    ``kit/kickoff.lua``) run once as a generic Lua call (X14, logged as any write, X16). -> the
    JSON it printed: ``ok``, ``failed`` (what it could not build, and where), what it built."""
    from ..game import write as gwrite
    path = kit or KIT_LUA
    with open(path, encoding="utf-8") as f:
        text = f.read()
    ch = gwrite.lua(game, text)
    line = ch.lines[-1] if ch.lines else ""
    try:
        rep = json.loads(line)
    except ValueError:
        return {"ok": False, "failed": [], "why": f"the kit printed no report: {line[:300]!r}"}
    if not isinstance(rep, dict):
        return {"ok": False, "failed": [], "why": f"the kit printed no report: {line[:300]!r}"}
    for k in ("failed", "short"):
        if rep.get(k) == {}:            # Lua's empty table reads as an empty object
            rep[k] = []
    return rep


_REMAKE_LUA = """
local s = game.surfaces['nauvis']
local function over(into, from)
  for k, v in pairs(from) do
    if type(v) == 'table' and type(into[k]) == 'table' and #v == 0 then over(into[k], v)
    else into[k] = v end
  end
end
local m = s.map_gen_settings
over(m, helpers.json_to_table([==[@GEN@]==]))
s.map_gen_settings = m
s.clear(true)
rcon.print(helpers.table_to_json({seed = s.map_gen_settings.seed}))
"""

_REGENERATE_LUA = """
local s, f = game.surfaces['nauvis'], game.forces['player']
local at = (s.map_gen_settings.starting_points or {})[1] or {x = 0, y = 0}
local ox, oy = math.floor(at.x / 32), math.floor(at.y / 32)
for cx = ox + @C0@, ox + @C1@ do
  for cy = oy + @C0@, oy + @C1@ do s.request_to_generate_chunks({cx * 32 + 16, cy * 32 + 16}, 0) end
end
s.force_generate_chunk_requests()
f.set_spawn_position({at.x, at.y}, s)
f.chart(s, {{(ox + @V0@) * 32, (oy + @V0@) * 32}, {(ox + @V1@) * 32 + 31, (oy + @V1@) * 32 + 31}})
local n = 0
for c in s.get_chunks() do if s.is_chunk_generated({c.x, c.y}) then n = n + 1 end end
local on = 0
for _, p in pairs(f.players) do if p.connected then on = on + 1 end end
rcon.print(helpers.table_to_json({seed = s.map_gen_settings.seed, generated = n,
  players = #f.players, connected = on}))
"""


def remake(game, gen: dict) -> dict:
    """Make ``game``'s nauvis again from the map-gen settings ``gen`` (K10): the settings
    written over the surface's own, the surface cleared, the chunks a new map generates round
    its start generated, the force's spawn set and the chunks round it charted as a joining
    player charts them. Players of the game stay as they are. -> ``{"seed", "generated",
    "players", "connected"}``."""
    def fill(text, **subst):
        for key, value in subst.items():
            text = text.replace(f"@{key}@", str(value))
        return text
    blob = json.dumps(gen)
    if "]==]" in blob:
        raise Misuse("map-gen settings may not hold the text ]==]")
    game.lua(fill(_REMAKE_LUA, GEN=blob))
    out = game.lua(fill(_REGENERATE_LUA, C0=_START_CHUNKS[0], C1=_START_CHUNKS[1],
                        V0=_START_CHART[0], V1=_START_CHART[1])).strip()
    try:
        return json.loads(out)
    except ValueError:
        raise link.LinkError(f"the game did not make nauvis again: {out[:300]!r}") from None


def _kickoff(g: PlannerGame, seed, map_gen, kit, player_map=None) -> PlannerGame:
    """A fresh map saved as ``bare``, the kit set up on it, and the result saved as ``start``
    (K10). The map is the library's player map (or ``player_map``) made again for the settings
    and the seed, so it holds a player; ``player_map=False`` makes it from the ``fk-fresh``
    scenario, with none. The planner is left running at ``start``."""
    gen = kickoff_map_gen(seed, map_gen)
    g.surface, g.force = "nauvis", "player"
    made = None
    if player_map is False:
        g.server.scenario_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                             "scenario", FRESH_SCENARIO)
        g.server.scenario = FRESH_SCENARIO
        g.server.map_gen = gen
        g.server.write_files()
        g._boot("bare", scenario=FRESH_SCENARIO, boot_s=FRESH_BOOT_S)
        # every later start or load is from a save: the scenario and the map-gen settings are
        # done
        g.server.scenario_dir = g.server.scenario = g.server.map_gen = None
    else:
        source = player_map or KIT_PLAYER_MAP
        if not os.path.exists(source):
            raise Misuse(f"start: no player map at {source}. A fresh start is made from a bare "
                         "map that holds a player, so that the game charts: give player_map=FILE "
                         "(`tools/player_map.py` makes one), or player_map=False (`--no-player`) "
                         "for a map with none")
        os.makedirs(g.saves_dir, exist_ok=True)
        shutil.copyfile(source, g.save_path("bare"))
        try:
            g._boot("bare", boot_s=FRESH_BOOT_S)
        except link.LinkError as exc:
            os.remove(g.save_path("bare"))
            raise link.LinkError(
                f"{exc}\nthe player map {source} did not load in this game (a map loads in the "
                "game version that made it and in later ones): `tools/player_map.py` makes one "
                "with this game, and `--no-player` starts with none") from None
        try:
            made = remake(g, gen)
        except BaseException:
            g.stop()
            raise
    try:
        g.save("bare")
        g._note_save("bare")
        report = run_kit(g, kit)
        world = {"surface": g.surface, "force": g.force,
                 "kickoff": {"seed": gen.get("seed"), "kit": os.path.abspath(kit or KIT_LUA),
                             "player": bool(made and made.get("players")), "report": report}}
        with open(_world_path(g.root), "w", encoding="utf-8") as f:
            json.dump(world, f, indent=1)
        g.save("start")
        g._note_save("start")
    except BaseException:
        g.stop()
        raise
    g.kickoff_report = report
    return g


def start(folder: str, *, map_file: str | None = None, factorio=None,
          surface: str | None = None, force: str | None = None, kickoff=None,
          map_gen: dict | None = None, kit: str | None = None, player_map=None) -> PlannerGame:
    """Start the planner from the run's own map at its first tick (K10): a headless server in
    ``<folder>/planner`` on local ports, with time stopped. ``map_file`` is the run's map (a save
    zip), default ``<folder>/map.zip``; where the run has none the planner's own scenario
    (``fk/planner/scenario/fk-planner``: a ``lab`` surface on a ``lab`` force) is started and
    saved as the first state. ``factorio`` is the executable, default env ``FK_FACTORIO`` or the
    Steam install.

    ``kickoff`` (True, or a map seed): begin fresh where the planner has no ``start`` yet: a new
    nauvis from ``map_gen`` (default the library's ``kit/map-gen.json``, its seed replaced by
    ``kickoff`` when that is a number), nothing researched, saved as ``bare``; then the kit (the
    Lua file ``kit``, default the library's ``kit/kickoff.lua``) set up on it and saved as
    ``start``. The game's ``kickoff_report`` is what the kit printed. Where ``start`` exists the
    planner starts from it, as always. ``surface`` and ``force`` default to what ``world.json``
    says, else ``lab``.

    ``player_map``: the bare map a kickoff makes its map from, one that holds a player so that
    the game charts (default the library's ``kit/player-map.zip``); False makes the map from the
    scenario, with no player."""
    exe = factorio or default_factorio()
    root = os.path.join(os.path.abspath(folder), "planner")
    os.makedirs(root, exist_ok=True)
    world = read_world(folder) or {}
    g = PlannerGame(None, os.path.abspath(folder), surface or world.get("surface", "lab"),
                    force or world.get("force", "lab"), root=root, exe=exe)
    g.kickoff_report = (world.get("kickoff") or {}).get("report")
    st = g._state()
    if st is not None:
        raise Misuse(f"the planner of {folder} is already running (pid {st['pid']}): attach() "
                     "to it, or stop it first")
    g.server.write_files()
    src = map_file or os.path.join(folder, "map.zip")
    if kickoff is not None and kickoff is not False:
        if map_file:
            raise Misuse("start: a kickoff makes its own map; give map_file or kickoff, not both")
        if not os.path.exists(g.save_path("start")):
            return _kickoff(g, kickoff, map_gen, kit, player_map)
        if not world.get("kickoff"):
            raise Misuse(f"start: the planner of {folder} has a start that was not a kickoff; "
                         "a kickoff needs a folder of its own")
    if not os.path.exists(g.save_path("start")):
        if os.path.exists(src):
            shutil.copyfile(src, g.save_path("start"))
        elif map_file:
            raise Misuse(f"no map for the planner: {src}")
        else:
            # no map of the run's own: the planner's scenario, kept as the first save state
            g.server.scenario_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                 "scenario", SCENARIO)
            g.server.scenario = SCENARIO
            g.server.write_files()
            g._boot("start", scenario=SCENARIO)
            try:
                g.save("start")
                g._note_save("start")
            except BaseException:
                g.stop()
                raise
            return g
    g._boot("start")
    try:
        g._note_save("start")
        g._restore_record("start")
    except BaseException:
        g.stop()
        raise
    return g


def running(folder: str) -> dict | None:
    """The planner of ``folder``'s process and ports (``state.json``) while it runs, else None."""
    return Server(os.path.join(os.path.abspath(folder), "planner")).read_state()


def attach(folder: str, *, factorio=None, surface: str | None = None,
           force: str | None = None) -> PlannerGame:
    """A handle on the planner of ``folder`` that is already running. ``surface`` and ``force``
    default to what ``world.json`` says, else ``lab``."""
    root = os.path.join(os.path.abspath(folder), "planner")
    world = read_world(folder) or {}
    g = PlannerGame(None, os.path.abspath(folder), surface or world.get("surface", "lab"),
                    force or world.get("force", "lab"), root=root,
                    exe=factorio or default_factorio())
    g.kickoff_report = (world.get("kickoff") or {}).get("report")
    g.server.apart = True           # it was up before this process and outlives it (K10)
    st = g._state()
    if st is None:
        raise Misuse(f"the planner of {folder} is not running (start it)")
    with open(os.path.join(root, "rcon.pw"), encoding="utf-8") as f:
        g.rcon = link.connect("127.0.0.1", st["rcon_port"], f.read().strip(),
                              script_output=g.script_output)
    g.save_name = st.get("save", "start")
    return g


# TEST: K10 the live game's save and process are untouched by a play
# TEST: K11 the same save and actions give the same game (compare two readings)
# TEST: K12 save, load and list by name
# TEST: K10 a kickoff start is a fresh nauvis, nothing researched but the kit's, with the kit set
#       up, saved as bare and start; a second start begins from start
# TEST: K13 fk.game.read and every fk.game.write call run on a PlannerGame unchanged
