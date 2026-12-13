"""The planner game (K10-K13).

A private game on the player's machine, started from the run's own map at its first tick. It
never touches the live game (K10). Time stands still in it except while a play moves it on; the
same save with the same actions gives the same game (K11). A save state is named, and can be
saved, loaded and listed (K12). Every write and read of part 18 works on it by the same calls;
the planner adds only time control, save states and free placement (K13).

Its files are in ``<folder>/planner``: ``config.ini``, ``server-settings.json``, ``rcon.pw``,
``state.json`` (the server's process and ports), ``server.log`` and ``write/`` (the game's
write-data: ``saves/``, ``mods/``, ``script-output/``). A save state ``NAME`` is
``write/saves/NAME.zip``, with the game folder's record kept beside it as ``NAME.record.jsonl``
and put back when it loads (X17).
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import time

from ..game import link
from ..game.game import Game
from ..report import Misuse

__all__ = ["PlannerGame", "start", "attach", "default_factorio", "MAX_SPEED"]

#: the planner's speed when it starts: as fast as the machine allows
MAX_SPEED = 1000
BOOT_S = 90
STEAM_EXE = r"C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe"
#: the planner's own scenario, in ``fk/planner/scenario``
SCENARIO = "fk-planner"
#: the game's own mods, on or off in a mod list, never in a mods folder
BUILT_IN = ("base", "elevated-rails", "quality", "space-age")
_NO_WINDOW = 0x08000000


def _free_port(kind=socket.SOCK_STREAM) -> int:
    with socket.socket(socket.AF_INET, kind) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _alive(pid) -> bool:
    if not pid:
        return False
    if os.name == "nt":
        r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True,
                           text=True, creationflags=_NO_WINDOW)
        return str(pid) in r.stdout.split()[:] or any(str(pid) == t for line in r.stdout.splitlines() for t in line.split())
    try:
        os.kill(int(pid), 0)
        return True
    except OSError:
        return False


class PlannerGame(Game):
    kind = "planner"

    #: a paste or place on the planner builds at once, at no cost, when asked (K13)
    free = True

    def __init__(self, rcon, folder: str, surface: str = "lab", force: str = "lab", *,
                 root: str | None = None, exe: str | None = None):
        super().__init__(rcon, folder, surface, force)
        self.root = root or os.path.join(folder, "planner")
        self.exe = exe
        self.proc = None
        self.save_name = "start"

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
        try:
            with open(os.path.join(self.root, "state.json"), encoding="utf-8") as f:
                st = json.load(f)
        except (OSError, ValueError):
            return None
        return st if _alive(st.get("pid")) else None

    def tick(self) -> int:
        return int(self.lua("rcon.print(game.tick)").strip())

    def version(self) -> str:
        return self.lua("rcon.print(helpers.game_version or game.active_mods['base'])").strip()

    def _boot(self, name: str, scenario: str | None = None):
        """The server from save state ``name`` (or, with ``scenario``, from that scenario of
        ``write/scenarios``), paused, at full speed."""
        if not self.exe or not os.path.exists(self.exe):
            raise Misuse(f"no Factorio at {self.exe!r}: give factorio= or set FK_FACTORIO")
        if not scenario and not os.path.exists(self.save_path(name)):
            raise Misuse(f"no save state {name} in {self.saves_dir}")
        port, rcon_port = _free_port(socket.SOCK_DGRAM), _free_port()
        with open(os.path.join(self.root, "rcon.pw"), encoding="utf-8") as f:
            pw = f.read().strip()
        args = [self.exe, "--config", os.path.join(self.root, "config.ini"), "--port", str(port),
                "--rcon-bind", f"127.0.0.1:{rcon_port}", "--rcon-password", pw,
                "--server-settings", os.path.join(self.root, "server-settings.json"),
                *(("--start-server-load-scenario", scenario) if scenario
                  else ("--start-server", self.save_path(name)))]
        log = open(os.path.join(self.root, "server.log"), "w", encoding="utf-8")
        kw = {"creationflags": _NO_WINDOW} if os.name == "nt" else {}
        self.proc = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                                     stdin=subprocess.DEVNULL, **kw)
        log.close()
        with open(os.path.join(self.root, "state.json"), "w", encoding="utf-8") as f:
            json.dump({"pid": self.proc.pid, "port": port, "rcon_port": rcon_port,
                       "save": name}, f)
        t0 = time.time()
        while time.time() - t0 < BOOT_S:
            if self.proc.poll() is not None:
                raise link.LinkError(f"the server exited ({self.proc.returncode}): "
                                     f"{os.path.join(self.root, 'server.log')}")
            try:
                self.rcon = link.connect("127.0.0.1", rcon_port, pw,
                                         script_output=self.script_output)
                got = self.lua("game.tick_paused = true game.speed = "
                               f"{MAX_SPEED} rcon.print(game.tick)").strip()
                if got.isdigit():
                    self.save_name = name
                    return
            except (OSError, link.LinkError):
                pass
            time.sleep(1)
        self.stop()
        raise link.LinkError(f"no RCON answer within {BOOT_S} s: "
                             f"{os.path.join(self.root, 'server.log')}")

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
        had."""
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
        rec = os.path.join(self.folder, "record.jsonl")
        if os.path.exists(self.record_path(name)):
            shutil.copyfile(self.record_path(name), rec)
        elif os.path.exists(rec):
            os.remove(rec)
        if speed and speed != 1:
            self.speed(speed)

    def saves(self) -> tuple:
        if not os.path.isdir(self.saves_dir):
            return ()
        return tuple(sorted(f[:-4] for f in os.listdir(self.saves_dir) if f.endswith(".zip")))

    def stop(self):
        """Stop the planner game's process."""
        st = self._state()
        try:
            if getattr(self.rcon, "close", None):
                self.rcon.close()
        except Exception:                           # noqa: BLE001: it is being stopped
            pass
        pid = (st or {}).get("pid") or (self.proc.pid if self.proc else None)
        if pid and _alive(pid):
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True,
                               creationflags=_NO_WINDOW)
            else:
                os.kill(int(pid), 9)
            for _ in range(40):
                if not _alive(pid):
                    break
                time.sleep(0.25)
        self.proc = None


def _files(root: str, write: str, run_folder: str):
    os.makedirs(os.path.join(write, "saves"), exist_ok=True)
    with open(os.path.join(root, "config.ini"), "w", encoding="utf-8") as f:
        f.write("[path]\nread-data=__PATH__executable__/../../data\n"
                f"write-data={write.replace(os.sep, '/')}\n")
    with open(os.path.join(root, "server-settings.json"), "w", encoding="utf-8") as f:
        json.dump({"name": "fk planner", "description": "the run's own map, planned",
                   "visibility": {"public": False, "lan": False},
                   "require_user_verification": False, "max_players": 0, "auto_pause": False,
                   "autosave_interval": 0}, f)
    pw = os.path.join(root, "rcon.pw")
    if not os.path.exists(pw):
        with open(pw, "w", encoding="utf-8") as f:
            f.write(os.urandom(12).hex())
    # mods: the run's own ``<folder>/mods`` (zips and a mod-list.json) where it has them, else
    # the game's built-in mods on
    mods = os.path.join(write, "mods")
    shutil.rmtree(mods, ignore_errors=True)
    os.makedirs(mods, exist_ok=True)
    own = os.path.join(run_folder, "mods")
    if os.path.isdir(own):
        for f in os.listdir(own):
            shutil.copy2(os.path.join(own, f), os.path.join(mods, f))
    if not os.path.exists(os.path.join(mods, "mod-list.json")):
        with open(os.path.join(mods, "mod-list.json"), "w", encoding="utf-8") as f:
            json.dump({"mods": [{"name": n, "enabled": True} for n in BUILT_IN]}, f)


def default_factorio() -> str | None:
    """The game's executable: env ``FK_FACTORIO``, else the Steam install where it stands."""
    exe = os.environ.get("FK_FACTORIO")
    if exe:
        return exe
    return STEAM_EXE if os.path.exists(STEAM_EXE) else None


def start(folder: str, *, map_file: str | None = None, factorio=None,
          surface: str = "lab", force: str = "lab") -> PlannerGame:
    """Start the planner from the run's own map at its first tick (K10): a headless server in
    ``<folder>/planner`` on local ports, with time stopped. ``map_file`` is the run's map (a save
    zip), default ``<folder>/map.zip``; where the run has none the planner's own scenario
    (``fk/planner/scenario/fk-planner``: a ``lab`` surface on a ``lab`` force) is started and
    saved as the first state. ``factorio`` is the executable, default env ``FK_FACTORIO`` or the
    Steam install."""
    exe = factorio or default_factorio()
    root = os.path.join(os.path.abspath(folder), "planner")
    write = os.path.join(root, "write")
    os.makedirs(root, exist_ok=True)
    g = PlannerGame(None, os.path.abspath(folder), surface, force, root=root, exe=exe)
    st = g._state()
    if st is not None:
        raise Misuse(f"the planner of {folder} is already running (pid {st['pid']}): attach() "
                     "to it, or stop it first")
    _files(root, write, os.path.abspath(folder))
    src = map_file or os.path.join(folder, "map.zip")
    if not os.path.exists(g.save_path("start")):
        if os.path.exists(src):
            shutil.copyfile(src, g.save_path("start"))
        elif map_file:
            raise Misuse(f"no map for the planner: {src}")
        else:
            # no map of the run's own: the planner's scenario, kept as the first save state
            dst = os.path.join(write, "scenarios", SCENARIO)
            shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                         "scenario", SCENARIO), dst)
            g._boot("start", scenario=SCENARIO)
            try:
                g.save("start")
            except Exception:
                g.stop()
                raise
            return g
    g._boot("start")
    return g


def attach(folder: str, *, factorio=None, surface: str = "lab",
           force: str = "lab") -> PlannerGame:
    """A handle on the planner of ``folder`` that is already running."""
    root = os.path.join(os.path.abspath(folder), "planner")
    g = PlannerGame(None, os.path.abspath(folder), surface, force, root=root,
                    exe=factorio or default_factorio())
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
# TEST: K13 fk.game.read and every fk.game.write call run on a PlannerGame unchanged
