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

__all__ = ["PlannerGame", "start", "attach", "running", "default_factorio", "MAX_SPEED",
           "read_world", "kickoff_map_gen", "run_kit", "KIT_LUA", "KIT_MAP_GEN"]

#: the planner's speed when it starts: as fast as the machine allows
MAX_SPEED = 1000
BOOT_S = 90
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

    @property
    def proc(self):
        return self.server.proc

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
        """A file the game wrote with ``helpers.write_file`` (it lands on the game's own thread,
        just after the reply), read and removed."""
        path = os.path.join(self.script_output, tag)
        t0 = time.time()
        while time.time() - t0 < wait_s:
            if os.path.exists(path):
                time.sleep(0.05)
                with open(path, encoding="utf-8") as f:
                    text = f.read()
                try:
                    os.remove(path)
                except OSError:
                    pass
                return text
            time.sleep(0.05)
        raise link.LinkError(f"the game wrote no {tag} in {wait_s:.0f} s")

    # -- the process -----------------------------------------------------------------------------

    def _state(self) -> dict | None:
        return self.server.read_state()

    def tick(self) -> int:
        return int(self.lua("rcon.print(game.tick)").strip())

    def version(self) -> str:
        return self.lua("rcon.print(helpers.game_version or game.active_mods['base'])").strip()

    def _boot(self, name: str, scenario: str | None = None, boot_s: float = BOOT_S):
        """The server from save state ``name`` (or, with ``scenario``, from that scenario of
        ``write/scenarios``), paused, at full speed."""
        if not self.exe or not os.path.exists(self.exe):
            raise Misuse(f"no Factorio at {self.exe!r}: give factorio= or set FK_FACTORIO")
        if not scenario and not os.path.exists(self.save_path(name)):
            raise Misuse(f"no save state {name} in {self.saves_dir}")
        self.server.exe = self.exe
        try:
            self.rcon = self.server.start(
                save=None if scenario else self.save_path(name), scenario=scenario,
                boot_s=boot_s, probe="game.tick_paused = true game.speed = "
                f"{MAX_SPEED} rcon.print(game.tick)")
        except srv.ServerError as exc:
            raise link.LinkError(str(exc)) from None
        self.save_name = name

    # -- time control (K11) ------------------------------------------------------------------

    def run_to(self, tick: int, wait_s: float | None = None):
        """Move time on to ``tick`` and stop."""
        now = self.tick()
        n = int(tick) - now
        if n < 0:
            raise Misuse(f"tick {tick} is past: the game is at {now}")
        if n == 0:
            return now
        speed = float(self.lua("rcon.print(game.speed)").strip() or 1)
        budget = wait_s if wait_s is not None else max(30.0, n / 60.0 / max(speed, 0.01) * 3 + 30)
        self.lua(f"game.tick_paused = true game.ticks_to_run = {n} rcon.print('ok')")
        t0 = time.time()
        while time.time() - t0 < budget:
            left = int((self.lua("rcon.print(game.ticks_to_run)").strip() or "0"))
            if left == 0:
                return self.tick()
            time.sleep(min(1.0, max(0.05, left / (60.0 * max(speed, 0.01)) / 2)))
        raise link.LinkError(f"the game did not run {n} ticks within {budget:.0f} s")

    def hold(self) -> int:
        """Stop time where it is (K6): the ticks a ``run_to`` still had to run are dropped, and
        it returns at the tick the game stands at. Returns that tick."""
        return int(self.lua("game.tick_paused = true game.ticks_to_run = 0 "
                            "rcon.print(game.tick)").strip())

    def speed(self, factor: float):
        """Ticks run ``factor`` times as fast (1 is real time)."""
        factor = float(factor)
        if not 0.01 <= factor <= MAX_SPEED:
            raise Misuse(f"speed {factor}: from 0.01 to {MAX_SPEED} (1 is real time)")
        return self.lua(f"game.speed = {factor} rcon.print(game.speed)").strip()

    # -- save states (K12) ---------------------------------------------------------------------

    def save(self, name: str):
        """Save state ``name`` (one word)."""
        if not name or any(c in name for c in "\\/:*?\"<>| "):
            raise Misuse(f"a save state's name is one word, got {name!r}")
        path = self.save_path(name)
        before = os.path.getmtime(path) if os.path.exists(path) else 0
        tick = self.lua(f"game.server_save('{name}') rcon.print(game.tick)").strip()
        for _ in range(120):
            if os.path.exists(path) and os.path.getmtime(path) > before:
                time.sleep(0.5)
                rec = os.path.join(self.folder, "record.jsonl")
                if os.path.exists(rec):
                    shutil.copyfile(rec, self.record_path(name))
                elif os.path.exists(self.record_path(name)):
                    os.remove(self.record_path(name))
                return int(tick)
            time.sleep(0.5)
        raise link.LinkError(f"the game did not write {path}")

    def load(self, name: str):
        """Load save state ``name``: the server is restarted from it, paused, at the speed it
        had. Refused while a play of another process runs on this planner (K36)."""
        from . import background
        background.refuse_load(self.folder, name)
        if not os.path.exists(self.save_path(name)):
            raise Misuse(f"no save state {name} (saves: {', '.join(self.saves()) or 'none'})")
        speed = None
        if self._state() is not None:
            try:
                speed = float(self.lua("rcon.print(game.speed)").strip())
            except (OSError, ValueError, link.LinkError):
                speed = None
        self.stop()
        self._boot(name)
        self._note_save(name)
        self._restore_record(name)
        if speed and speed != 1:
            self.speed(speed)

    def _restore_record(self, name: str):
        """The game folder's record (X17) as it was when save state ``name`` was saved."""
        rec = os.path.join(self.folder, "record.jsonl")
        if os.path.exists(self.record_path(name)):
            shutil.copyfile(self.record_path(name), rec)
        elif os.path.exists(rec):
            os.remove(rec)

    def _note_save(self, name: str):
        """``state.json`` says which save state the running game came from."""
        st = self.server.state or self._state() or {}
        if st:
            st = dict(st, save=name)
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


def _kickoff(g: PlannerGame, seed, map_gen, kit) -> PlannerGame:
    """A fresh map from the ``fk-fresh`` scenario saved as ``bare``, the kit set up on it, and
    the result saved as ``start`` (K10). The planner is left running at ``start``."""
    gen = kickoff_map_gen(seed, map_gen)
    g.surface, g.force = "nauvis", "player"
    g.server.scenario_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scenario",
                                         FRESH_SCENARIO)
    g.server.scenario = FRESH_SCENARIO
    g.server.map_gen = gen
    g.server.write_files()
    g._boot("bare", scenario=FRESH_SCENARIO, boot_s=FRESH_BOOT_S)
    # every later start or load is from a save: the scenario and the map-gen settings are done
    g.server.scenario_dir = g.server.scenario = g.server.map_gen = None
    try:
        g.save("bare")
        g._note_save("bare")
        report = run_kit(g, kit)
        world = {"surface": g.surface, "force": g.force,
                 "kickoff": {"seed": gen.get("seed"), "kit": os.path.abspath(kit or KIT_LUA),
                             "report": report}}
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
          map_gen: dict | None = None, kit: str | None = None) -> PlannerGame:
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
    says, else ``lab``."""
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
            return _kickoff(g, kickoff, map_gen, kit)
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
