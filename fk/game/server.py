"""The one launcher of a private headless Factorio server.

The planner game (``fk.planner.game``) and the oracle (``fk.oracle.oracle``) both start a
private server the same way: write a config, server settings, a mod list and an RCON password
under a folder of their own, pick free ports, start the game with no window, wait until RCON
answers, and stop it by pid. This module does that once. What differs stays with the caller:
where the folder is, which scenario or save loads, what the game is told after it answers.

    srv = Server(root, name="fk oracle", scenario_dir=SCENARIO_PATH, mods=BUILT_IN)
    rcon = srv.start(scenario="fk-oracle")          # or save=PATH
    ...
    srv.stop()

Write-data goes under ``root/write`` (the callers keep ``root`` under ``C:\\fk\\.game``), never in
the user's own Factorio folder. The game is only ever killed by the pid this module started.

``default_factorio``, ``alive`` and ``kill`` are also what the picture viewer (a client under
Frida, not a headless server) uses to find the game and to stop its process.
"""
from __future__ import annotations

import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time

from . import link

__all__ = ["Server", "ServerError", "default_factorio", "free_port", "alive", "kill", "game_root",
           "image_of", "runs_game",
           "STEAM_EXE", "NO_WINDOW", "BUILT_IN"]

STEAM_EXE = r"C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe"
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
#: the game's own mods, on or off in a mod list, never in a mods folder
BUILT_IN = ("elevated-rails", "quality", "space-age")


class ServerError(RuntimeError):
    """The server could not start or did not answer."""


def default_factorio(explicit: str | None = None) -> str | None:
    """The game's executable: ``explicit``, else env ``FK_FACTORIO``, else the Steam install
    where it stands."""
    exe = explicit or os.environ.get("FK_FACTORIO")
    if exe:
        return exe
    return STEAM_EXE if os.path.exists(STEAM_EXE) else None


def game_root() -> str:
    """``<repo>/.game``: where private games keep their write-data (git-ignored)."""
    return os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                        ".game")


_PORTS_LOCK = threading.Lock()
_PORTS_GIVEN: set = set()           # ports handed out by this process (never twice)


def free_port(kind=socket.SOCK_STREAM) -> int:
    """A port the OS has free now and this process has not handed out before."""
    with _PORTS_LOCK:
        for _ in range(50):
            with socket.socket(socket.AF_INET, kind) as s:
                s.bind(("127.0.0.1", 0))
                port = s.getsockname()[1]
            if (kind, port) not in _PORTS_GIVEN:
                _PORTS_GIVEN.add((kind, port))
                return port
    raise ServerError("no free port")


def alive(pid) -> bool:
    """Whether process ``pid`` still runs."""
    if not pid:
        return False
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, int(pid))        # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259             # STILL_ACTIVE
    try:
        os.kill(int(pid), 0)
    except OSError:
        return False
    try:        # one that has ended is listed until what started it waits for it: state Z
        with open(f"/proc/{int(pid)}/stat", "rb") as f:
            return f.read().rpartition(b")")[2].split()[0] != b"Z"
    except (OSError, IndexError):
        return True


def image_of(pid) -> str | None:
    """The executable process ``pid`` runs, or None where it cannot be told."""
    if not pid:
        return None
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, int(pid))        # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return None
        try:
            buf = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(len(buf))
            ok = k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))
            return buf.value if ok else None
        finally:
            k.CloseHandle(h)
    try:
        return os.readlink(f"/proc/{int(pid)}/exe")
    except OSError:
        return None


def runs_game(pid, exe: str | None = None) -> bool:
    """Whether process ``pid`` runs and is the game: ``exe``'s executable where it is given,
    else one named factorio. A pid the system has since given to another program is not the
    game, so a server's old state file never holds a folder or has another program killed.
    Where the executable cannot be read, a live pid counts."""
    if not alive(pid):
        return False
    img = image_of(pid)
    if img is None:
        return True
    name = os.path.basename(img).lower()
    if exe:
        return name == os.path.basename(exe).lower()
    return name.startswith("factorio")


def kill(pid, wait_s: float = 10.0) -> bool:
    """Kill process ``pid`` and its children; True once it is gone."""
    if not pid or not alive(pid):
        return True
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True,
                       creationflags=NO_WINDOW)
    else:
        try:
            os.kill(int(pid), 9)
        except OSError:
            pass
    t0 = time.time()
    while alive(pid) and time.time() - t0 < wait_s:
        time.sleep(0.1)
    return not alive(pid)


#: starts the game and exits, so the game is no child of the process that asked for it; writes
#: the state file with the game's pid itself, so a game that started is always one a stop finds
_LAUNCH = """
import json, subprocess, sys
ask = json.load(sys.stdin)
with open(ask["log"], "w", encoding="utf-8") as log:
    p = subprocess.Popen(ask["args"], stdout=log, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, **ask["flags"])
with open(ask["state_path"], "w", encoding="utf-8") as f:
    json.dump(dict(ask["state"], pid=p.pid), f)
print(p.pid, flush=True)
p.returncode = 0
"""


class _Apart:
    """A process that is not this one's child: what ``Server`` asks of a ``Popen``, by pid."""

    def __init__(self, pid: int):
        self.pid, self.returncode = pid, None

    def poll(self):
        if self.returncode is None and not alive(self.pid):
            self.returncode = "exit code unknown"
        return self.returncode

    def wait(self, timeout: float | None = None):
        t0 = time.time()
        while self.poll() is None:
            if timeout is not None and time.time() - t0 > timeout:
                raise subprocess.TimeoutExpired(f"pid {self.pid}", timeout)
            time.sleep(0.05)
        return self.returncode


def _launch_apart(args, log: str, state: dict, state_path: str) -> _Apart:
    """Start ``args`` through a process that exits at once. A kill of the caller with its
    children (a shell's ``timeout``, an agent's command limit) does not reach it."""
    flags = {"creationflags": NO_WINDOW} if os.name == "nt" else {"start_new_session": True}
    ask = {"args": args, "log": log, "state": state, "state_path": state_path, "flags": flags}
    got = subprocess.run([sys.executable, "-I", "-S", "-c", _LAUNCH], input=json.dumps(ask),
                         capture_output=True, text=True, creationflags=NO_WINDOW)
    if got.returncode or not got.stdout.strip().isdigit():
        raise ServerError(f"the game could not be started: {got.stderr.strip()[-400:]}")
    return _Apart(int(got.stdout))


def write_config(path: str, write_dir: str, extra: str = ""):
    """A game ``config.ini`` that reads the install's data and writes under ``write_dir``;
    ``extra`` is more sections (a client's graphics and sound)."""
    with open(path, "w", encoding="utf-8") as f:
        f.write("[path]\nread-data=__PATH__executable__/../../data\n"
                f"write-data={write_dir.replace(os.sep, '/')}\n{extra}")


class Server:
    """One private headless server and its files, all under ``root``.

    ``name``/``description``: the server's own. ``mods``: the built-in mods that are on besides
    base (a mod list is written); ``own_mods``: a folder whose files are copied into the mods
    folder first (a mod-list.json there is kept). ``scenario_dir``: a folder holding the
    scenario to run as ``<write>/scenarios/<scenario>``. ``map_gen``: map-gen settings, written
    when given. ``password``: kept in ``rcon.pw`` and reused when that file exists.

    ``apart``: False, the game is this process's child. True, it is started outside this
    process's children, so it outlives a kill of them (a planner a play only attached to).
    """

    def __init__(self, root: str, *, name: str = "fk", description: str = "private game",
                 exe: str | None = None, mods=BUILT_IN, own_mods: str | None = None,
                 scenario_dir: str | None = None, scenario: str | None = None,
                 map_gen: dict | None = None, keep_password: bool = True,
                 settings: dict | None = None):
        self.root = os.path.abspath(root)
        self.name, self.description = name, description
        self.exe = default_factorio(exe)
        self.mods, self.own_mods = tuple(mods), own_mods
        self.scenario_dir, self.scenario = scenario_dir, scenario
        self.map_gen, self.keep_password = map_gen, keep_password
        self.settings = settings or {}
        self.apart = False
        self.proc = None
        self.rcon = None
        self.state: dict = {}

    # -- paths ---------------------------------------------------------------------------------
    @property
    def write_dir(self) -> str:
        return os.path.join(self.root, "write")

    @property
    def log_path(self) -> str:
        return os.path.join(self.root, "server.log")

    @property
    def state_path(self) -> str:
        return os.path.join(self.root, "state.json")

    @property
    def script_output(self) -> str:
        return os.path.join(self.write_dir, "script-output")

    @property
    def pid(self):
        if self.proc is not None:
            return self.proc.pid
        return (self.read_state() or {}).get("pid")

    def read_state(self) -> dict | None:
        """``state.json`` (the pid and ports of the server last started here) while that process
        still runs and is the game, else None: a pid the system has given to another program
        since does not count (``runs_game``)."""
        try:
            with open(self.state_path, encoding="utf-8") as f:
                st = json.load(f)
        except (OSError, ValueError):
            return None
        return st if runs_game(st.get("pid"), st.get("exe")) else None

    # -- files ---------------------------------------------------------------------------------
    def write_files(self):
        """The config, server settings, mod list, RCON password (and map-gen settings, scenario)."""
        os.makedirs(os.path.join(self.write_dir, "saves"), exist_ok=True)
        write_config(os.path.join(self.root, "config.ini"), self.write_dir)
        settings = {"name": self.name, "description": self.description,
                    "visibility": {"public": False, "lan": False},
                    "require_user_verification": False, "max_players": 0, "auto_pause": False,
                    "autosave_interval": 0, "autosave_slots": 0}
        settings.update(self.settings)
        with open(os.path.join(self.root, "server-settings.json"), "w", encoding="utf-8") as f:
            json.dump(settings, f)
        pw = os.path.join(self.root, "rcon.pw")
        if not (self.keep_password and os.path.exists(pw)):
            with open(pw, "w", encoding="utf-8") as f:
                f.write(secrets.token_hex(12))
        mods = os.path.join(self.write_dir, "mods")
        shutil.rmtree(mods, ignore_errors=True)
        os.makedirs(mods, exist_ok=True)
        if self.own_mods and os.path.isdir(self.own_mods):
            for f in os.listdir(self.own_mods):
                src = os.path.join(self.own_mods, f)
                if os.path.isdir(src):                  # an unpacked mod is linked, not copied
                    os.symlink(os.path.realpath(src), os.path.join(mods, f))
                else:
                    shutil.copy2(src, os.path.join(mods, f))
        if not os.path.exists(os.path.join(mods, "mod-list.json")):
            data = (os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(self.exe))), "data")
                    if self.exe else None)
            have = [m for m in self.mods if data is None or os.path.isdir(os.path.join(data, m))]
            with open(os.path.join(mods, "mod-list.json"), "w", encoding="utf-8") as f:
                json.dump({"mods": [{"name": "base", "enabled": True}]
                           + [{"name": m, "enabled": m in have} for m in BUILT_IN]}, f)
        if self.map_gen is not None:
            with open(os.path.join(self.root, "map-gen-settings.json"), "w",
                      encoding="utf-8") as f:
                json.dump(self.map_gen, f)
        if self.scenario_dir and self.scenario:
            dst = os.path.join(self.write_dir, "scenarios", self.scenario)
            shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(self.scenario_dir, dst)

    def password(self) -> str:
        with open(os.path.join(self.root, "rcon.pw"), encoding="utf-8") as f:
            return f.read().strip()

    # -- the process ---------------------------------------------------------------------------
    def start(self, *, save: str | None = None, scenario: str | None = None, boot_s: float = 90,
              rcon_timeout: float = 10.0, probe: str = "rcon.print(game.tick)",
              attempts: int = 3):
        """Start the game from ``save`` (a path) or ``scenario`` (a name in ``write/scenarios``),
        and wait until RCON answers ``probe`` with a number. -> the ``link.Rcon``. The process
        is killed again when it cannot be reached, and a start that failed because a port was
        taken is tried again (``attempts``)."""
        if not self.exe or not os.path.exists(self.exe):
            raise ServerError(f"no game to start: pass factorio= or set FK_FACTORIO to the "
                              f"game's executable (got {self.exe!r})")
        if save is None and scenario is None:
            raise ServerError("start from a save or a scenario")
        if save is not None and not os.path.exists(save):
            raise ServerError(f"no save {save}")
        last = None
        for _ in range(max(1, attempts)):
            try:
                return self._start(save, scenario, boot_s, rcon_timeout, probe)
            except ServerError as exc:
                last = exc
                if "exited" not in str(exc):
                    raise
        raise last

    def _start(self, save, scenario, boot_s, rcon_timeout, probe):
        os.makedirs(self.root, exist_ok=True)
        self.write_files()
        pw = self.password()
        port, rcon_port = free_port(socket.SOCK_DGRAM), free_port()
        args = [self.exe, "--config", os.path.join(self.root, "config.ini"), "--port", str(port),
                "--rcon-bind", f"127.0.0.1:{rcon_port}", "--rcon-password", pw,
                "--server-settings", os.path.join(self.root, "server-settings.json")]
        if self.map_gen is not None:
            args += ["--map-gen-settings", os.path.join(self.root, "map-gen-settings.json")]
        args += (["--start-server-load-scenario", scenario] if scenario
                 else ["--start-server", save])
        state = {"exe": self.exe, "port": port, "rcon_port": rcon_port,
                 "save": os.path.splitext(os.path.basename(save))[0] if save else None}
        if self.apart:
            self.proc = _launch_apart(args, self.log_path, state, self.state_path)
        else:
            with open(self.log_path, "w", encoding="utf-8") as log:
                self.proc = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                                             stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
        self.state = {"pid": self.proc.pid, **state}
        with open(self.state_path, "w", encoding="utf-8") as f:
            json.dump(self.state, f)
        t0 = time.time()
        try:
            while True:
                if self.proc.poll() is not None:
                    raise ServerError(f"the game exited ({self.proc.returncode}): "
                                      + self.log_tail())
                try:
                    self.rcon = link.Rcon("127.0.0.1", rcon_port, pw, timeout=rcon_timeout,
                                          script_output=self.script_output)
                    if self.rcon.lua(probe).strip().isdigit():
                        return self.rcon
                except (OSError, link.LinkError):
                    self.close_rcon()
                if time.time() - t0 > boot_s:
                    raise ServerError(f"no RCON answer within {boot_s:.0f} s: " + self.log_tail())
                time.sleep(0.25)
        except BaseException:
            self.stop()
            raise

    def log_tail(self, n: int = 8) -> str:
        try:
            with open(self.log_path, encoding="utf-8", errors="replace") as fh:
                return "".join(fh.readlines()[-n:])
        except OSError:
            return "(no log)"

    def close_rcon(self):
        if self.rcon is not None:
            try:
                self.rcon.close()
            except Exception:                       # noqa: BLE001: it is being closed
                pass
            self.rcon = None

    def stop(self):
        """Stop the process this server started (by pid, with its children)."""
        self.close_rcon()
        pid = (self.state or {}).get("pid") or (self.proc.pid if self.proc else None)
        if pid is None:
            st = self.read_state()
            pid = (st or {}).get("pid")
        if pid:
            kill(pid, wait_s=30)
        if self.proc is not None:
            try:
                self.proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                pass
        self.proc = None
