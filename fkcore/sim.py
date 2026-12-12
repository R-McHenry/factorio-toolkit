"""fkcore.sim: the speedrun planner, a second game of the run's own map on this machine (2.0.61).

Rory, 2026-10-29: "a speedrun planning tool for the player ... another session of the game they
can run with the same seed, and they should be able to run deterministic playback sequences of
blueprint + destruction actions, as well as save or restore a save state, and also generate a
state by pasting down buildings for free", and "tickrate acceleration should be a feature".

The planner is a headless Factorio server on this machine (the laptop's own Factorio, as
``tools/laptop_server.py`` runs it), kept in ``<run>\\sim``: its config, its write-data (the save
states are ``sim\\write\\saves\\NAME.zip``), its RCON password and ``sim\\state.json`` (the running
server's pid and ports). It starts from a save state: ``start`` is the run's own map as it stood
right after its kickoff (``fk sim fetch`` copies it from the game host), so it is the same seed and
the same first tick. It stays up between commands, and it never touches the live game.

The game in it stands still (``game.tick_paused``) except while ``run`` moves it on, so every
action lands on a known tick and the same save with the same actions gives the same game, every
time (Factorio is deterministic). ``speed`` sets ``game.speed``: the planner runs ticks as fast as
the machine allows, not in real time.

    start [NAME]        the server from save state NAME (default start), paused
    stop                a running play ended (the server stays up, paused); with none, the server
    status              the server, the play (running, on which script, at which tick of which)
    kickoff [NAME]      the run's kickoff setup on a bare map, saved as NAME (default start)
    save NAME | load NAME | saves
    speed X             ticks run X times as fast (game.speed)
    run N | until T     move the game on N ticks, or to tick T: ticks (600) or a time with its
                        units (90s, 3m20s, 1h5m; until +3m is 3 minutes on), played as a
                        plan of one end line (sim\\run.sim, its lines in sim\\run.log)
    place FILE @X,Y     a blueprint (.txt, .json {"bp": ...}) or a laid-out design (.fkp) built at
                        once and free: no robots, no items; the modules it asks for put in
    paste FILE @X,Y     the same as ghosts, for the game's robots to build; [as NAME] names the
                        placement, and a last word ``over`` pastes over what another placement
                        has on its tiles (the old thing ordered out) where a row is held without
                        [on SURFACE] (4.0.26, place too) pastes on another surface than nauvis,
                        its records kept apart; on a space platform's (``on platform-1``) the
                        foundation goes down first as tile ghosts and what the platform will
                        not lay is said before the paste (``fkcore.platform``)
    remove X0,Y0,X1,Y1  everything there gone at once (not characters, not resources)
    decon X0,Y0,X1,Y1   everything there ordered out (the robots take it up)
    play PLAN [--fresh]
                        a plan (``plan_parse``): every statement starts at once, as a trigger;
                        ``[ ]`` blocks run their items one after another, ``( )`` blocks together;
                        a line a game minute while time runs, checkpoints (``plan_key``) so a
                        rerun plays on from the newest that still matches
    read [--all]        a play's lines since the last read, then its status line
                        4.0.13: play, run, until and read hold the caller --wait S (default 30)
                        wall seconds at most, or to the end with --to-end: the play runs in a
                        runner process of its own (``Playback``) and goes on after they return
    explore on | next | status | off | archive | best
                        Go-Explore (2.0.64, ``fkcore.explore``): the planner picks a cell to start
                        from and a goal cell, records what you do, and keeps every new cell and
                        every faster way to one

A position ``@X,Y`` is added to the blueprint's own coordinates (a design's are its factory's).
Pure but for the server: stdlib, the toolkit's link, codec and catalog.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
import shutil
import socket
import subprocess
import time

from . import codec, link

__all__ = ["SimError", "Sim", "plan_parse", "play", "plan_key", "minute_line", "EXE"]

EXE = os.environ.get("FK_LAPTOP_FACTORIO",
                     r"C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe")
BOOT_S = 60
SURFACE, FORCE = "nauvis", "player"
#: ``start --spectate``: the port Rory's client joins (a fixed one, the server listed on the LAN)
SPECTATE_PORT = 34199


#: the mods every Factorio has (the game's own, on or off in a mod list, never in a mods folder)
BUILT_IN = ("base", "elevated-rails", "quality", "space-age")
#: bundled mods a 2.1 server lists besides those
BUNDLED_21 = ("recycler",)


class SimError(RuntimeError):
    pass


def _link(src, dst):
    """A mod into the planner's mods folder: a folder as a junction (Windows) or a symlink, a
    zip as a hard link or, failing that, a copy."""
    if os.path.isdir(src):
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(src, dst)
        else:
            os.symlink(src, dst)
        return
    try:
        os.link(src, dst)
    except OSError:
        shutil.copyfile(src, dst)


#: 4.1.1: portal mods a game folder's sim runs beside the built-in ones (``sim\portal-mods.txt``:
#: ``NAME [VERSION]`` a line). Their zips stay where the Factorio client's mod manager puts a
#: portal download (``FK_PORTAL_MODS``, else ``%APPDATA%\Factorio\mods``) and are hard-linked into
#: the sim's mods folder, never copied: a portal mod's licence may limit redistribution
PORTAL_MODS_FILE = "portal-mods.txt"


def portal_mods_dir():
    env = os.environ.get("FK_PORTAL_MODS")
    if env:
        return env
    if os.name != "nt":
        # 5.0.11: Linux keeps a Factorio's user data in ~/.factorio (Windows: %APPDATA%\Factorio)
        return os.path.join(os.path.expanduser("~"), ".factorio", "mods")
    return os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "Factorio", "mods")


def portal_mods(sim_root):
    """-> [(name, version or None)] from ``sim\\portal-mods.txt`` (none: [])."""
    try:
        with open(os.path.join(sim_root, PORTAL_MODS_FILE), encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return []
    out = []
    for ln in text.splitlines():
        w = ln.split("#", 1)[0].split()
        if w:
            out.append((w[0], w[1] if len(w) > 1 else None))
    return out


def portal_zip(name, version, src):
    """The zip of ``name`` (``version``, else the newest) in ``src``, or None."""
    have = sorted(os.listdir(src)) if os.path.isdir(src) else []
    if version:
        f = f"{name}_{version}.zip"
        return f if f in have else None
    got = [f for f in have if f.startswith(f"{name}_") and f.endswith(".zip")
           and re.fullmatch(r"\d+\.\d+\.\d+", f[len(name) + 1:-4])]
    return max(got, key=_mod_version) if got else None


def _link_portal(src, dst):
    """A portal mod's zip into the sim's mods folder as a hard link only (no copy)."""
    try:
        os.link(src, dst)
    except OSError as exc:
        raise SimError(f"could not hard-link {src} into {os.path.dirname(dst)} ({exc}); a portal "
                       "mod is linked, never copied: put FK_PORTAL_MODS on the same drive") from None


def _free_port(kind=socket.SOCK_STREAM):
    with socket.socket(socket.AF_INET, kind) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


#: Windows: the helper commands (tasklist, taskkill, a game command) open no console window. Run
#: from a windowless process (pythonw, a watcher), each one used to flash a window on the screen.
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

#: 5.0.11: the niceness a POSIX host gives the planner's server and a play's runner
#: (``FK_SIM_NICE``, default 19, the lowest; 0 runs them at the caller's). The Linux game host
#: runs live servers, and a play there takes only the CPU they leave. Windows ignores it.
NICE_DEFAULT = 19


def sim_nice():
    """-> the niceness for the planner's processes on a POSIX host (None on Windows or 0)."""
    if os.name == "nt":
        return None
    try:
        n = int(os.environ.get("FK_SIM_NICE", NICE_DEFAULT))
    except ValueError:
        n = NICE_DEFAULT
    return max(0, min(19, n)) or None


def _spawn_kw():
    """Popen keywords that detach a planner process from its caller: on Windows no console and
    its own process group; on POSIX its own session (a closed ssh session or the caller's Ctrl+C
    never reaches it) at ``sim_nice()``."""
    if os.name == "nt":
        return {"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
                | _NO_WINDOW}
    kw = {"start_new_session": True}
    n = sim_nice()
    if n:
        def lower():
            # never raises a priority the caller already lowered further
            os.setpriority(os.PRIO_PROCESS, 0, max(n, os.getpriority(os.PRIO_PROCESS, 0)))
        kw["preexec_fn"] = lower
    return kw


def _alive(pid):
    if not pid:
        return False
    if os.name == "nt":
        # exp10 (12-05): tasklist cost ~1 s a call on a loaded laptop and left plays idle;
        # ask the process handle directly (STILL_ACTIVE = 259), tasklist as the fallback
        try:
            import ctypes
            k32 = ctypes.windll.kernel32
            h = k32.OpenProcess(0x1000, False, int(pid))
            if h:
                code = ctypes.c_ulong()
                ok = k32.GetExitCodeProcess(h, ctypes.byref(code))
                k32.CloseHandle(h)
                if ok:
                    return code.value == 259
            else:
                return False
        except Exception:
            pass
        out = subprocess.run(["tasklist", "/FI", f"PID eq {int(pid)}", "/NH"],
                             capture_output=True, text=True, creationflags=_NO_WINDOW).stdout
        return str(int(pid)) in out
    try:
        os.kill(int(pid), 0)
    except OSError:
        return False
    # 5.0.11: a killed child of this process (a play's runner that loaded a save stopped the
    # server it started) stays a zombie until it is reaped, and a zombie answers signal 0
    try:
        if os.waitpid(int(pid), os.WNOHANG)[0]:
            return False
    except (ChildProcessError, OSError):
        pass
    try:
        with open(f"/proc/{int(pid)}/stat", encoding="ascii", errors="replace") as fh:
            return fh.read().rsplit(")", 1)[-1].split()[0] not in ("Z", "X")
    except (OSError, IndexError):
        return True


class Sim:
    """The planner of the run folder ``run`` (its server under ``run\\sim``)."""

    def __init__(self, run, exe=None, game=None):
        self.root = os.path.join(os.path.abspath(run), "sim")
        # 4.0.9: the game folder the command was given (`fk sim GAME ...`: the timeline's is
        # design\, not a game\ beside sim\); None: the sibling game\ as before
        self.game = os.path.abspath(game) if game else None
        self.write = os.path.join(self.root, "write")
        self.saves = os.path.join(self.write, "saves")
        self.state_file = os.path.join(self.root, "state.json")
        self.pw_file = os.path.join(self.root, "rcon.pw")
        # 3.3: FK_LAPTOP_FACTORIO, else the headless server fk replica installed for this run
        # (sim\factorio.json), else the laptop's Steam Factorio
        self.exe = exe or os.environ.get("FK_LAPTOP_FACTORIO") or self._installed() or EXE
        # 4.0.13: a callable a play's runner sets: true ends the play (``fk sim stop``)
        self.halt = None
        # 4.0.13: called with the tick while time runs (the runner's heartbeat)
        self.beat = None

    def _installed(self):
        try:
            with open(os.path.join(self.root, "factorio.json"), encoding="utf-8") as fh:
                return json.load(fh).get("exe")
        except (OSError, ValueError):
            return None

    # -- files and the server ---------------------------------------------------------------------
    def _files(self, spectate=False):
        os.makedirs(self.saves, exist_ok=True)
        with open(os.path.join(self.root, "config.ini"), "w", encoding="utf-8") as fh:
            fh.write("[path]\nread-data=__PATH__executable__/../../data\n"
                     f"write-data={self.write.replace(os.sep, '/')}\n")
        with open(os.path.join(self.root, "server-settings.json"), "w", encoding="utf-8") as fh:
            json.dump({"name": "fk speedrun planner", "description": "the run's own map, planned",
                       "visibility": {"public": False, "lan": bool(spectate)},
                       "require_user_verification": False, "max_players": 0,
                       "auto_pause": False, "autosave_interval": 0}, fh)
        if not os.path.exists(self.pw_file):
            with open(self.pw_file, "w", encoding="utf-8") as fh:
                fh.write(os.urandom(12).hex())
        return self._mods()

    def _link_portal_mods(self, mods_dir, portal):
        """4.1.1: ``sim\\portal-mods.txt``'s zips hard-linked into ``mods_dir``. -> their names
        with versions (``robot_attrition 0.7.0``)."""
        src = portal_mods_dir()
        out, missing = [], []
        for n, ver in portal:
            z = portal_zip(n, ver, src)
            if z is None:
                missing.append(f"{n} {ver or ''}".strip())
                continue
            _link_portal(os.path.join(src, z), os.path.join(mods_dir, z))
            out.append(n)
        if missing:
            raise SimError(f"{PORTAL_MODS_FILE}: no {', '.join(missing)} in {src} (download it from "
                           "the mod portal there, e.g. with the game's mod manager; FK_PORTAL_MODS "
                           "names another folder)")
        return out

    def _mods(self):
        """3.0: the run's pack's mods (``fkcore.pack``: FK_PACK or the game folder's ``pack``
        file), as its catalog lists them: the built-in ones it names on and the rest off, and
        each of its own mods linked from the pack's mod folder (env ``FK_SIM_MODS``, else
        ``mods_dir`` in its ``pack.json``). The base game (no pack) keeps this Factorio's own.
        -> notes for the start line."""
        from . import pack as _pack
        name = _pack.name()
        mods_dir = os.path.join(self.write, "mods")
        shutil.rmtree(mods_dir, ignore_errors=True)        # links only: rmtree leaves their mods
        for _try in range(20):                             # exp10: a dying server still holds it
            if not os.path.exists(mods_dir):
                break
            time.sleep(0.5)
            shutil.rmtree(mods_dir, ignore_errors=True)
        portal = portal_mods(self.root)
        if not name:
            # 3.4: a replica runs the shared save's built-in mods (sim\mods.json, written by
            # fk replica from the gateway's hello): a headless server's own default turns every
            # bundled one on, and a save loaded under other mods is migrated to them
            try:
                with open(os.path.join(self.root, "mods.json"), encoding="utf-8") as fh:
                    on = set(json.load(fh)["mods"])
            except (OSError, ValueError, KeyError, TypeError):
                if not portal:
                    return []
                on = set(BUILT_IN + BUNDLED_21)    # the headless default: every bundled mod on
            os.makedirs(mods_dir, exist_ok=True)
            names = self._link_portal_mods(mods_dir, portal)
            with open(os.path.join(mods_dir, "mod-list.json"), "w", encoding="utf-8") as fh:
                json.dump({"mods": [{"name": n, "enabled": n == "base" or n in on}
                                    for n in BUILT_IN + BUNDLED_21]
                           + [{"name": n, "enabled": True} for n in names]}, fh)
            return [f"mods: {', '.join(sorted(on | {'base'}) + names)}"]
        with open(_pack.path("catalog.json"), encoding="utf-8") as fh:
            want = [m.rsplit(" ", 1) for m in json.load(fh).get("mods") or ()]
        src = os.environ.get("FK_SIM_MODS") or _pack.facts().get("mods_dir")
        os.makedirs(mods_dir, exist_ok=True)
        have = sorted(os.listdir(src)) if src and os.path.isdir(src) else []
        # 3.0 (11-02): the live game's own versions (``fk sim fetch`` lists them), else the
        # catalog's, else the newest there
        live = {}
        try:
            with open(os.path.join(self.root, "live-mods.json"), encoding="utf-8") as fh:
                for f in json.load(fh).get("mods") or ():
                    live[f.rsplit("_", 1)[0]] = f
        except (OSError, ValueError):
            pass
        listed, missing, notes = [], [], []
        for n, ver in want:
            listed.append(n)
            if n in BUILT_IN:
                continue
            got = (live.get(n) if live.get(n) in have else None) or \
                next((f for f in have if f in (f"{n}_{ver}", f"{n}_{ver}.zip")), None) or \
                next((f for f in sorted(have, key=_mod_version, reverse=True)
                      if f.startswith(f"{n}_")), None)
            if n in live and got != live[n]:
                notes.append(f"{n}: the live game runs {live[n]}, this machine has {got or 'none'}")
            if got is None:
                missing.append(f"{n} {ver}")
                continue
            if not got.startswith(f"{n}_{ver}") and n not in live:
                notes.append(f"{n} is {got}, the pack's catalog says {ver}")
            _link(os.path.join(src, got), os.path.join(mods_dir, got))
        if missing:
            raise SimError(f"pack {name}: no {', '.join(missing)} in "
                           f"{src or 'its mod folder'} (FK_SIM_MODS, or mods_dir in its pack.json)")
        with open(os.path.join(mods_dir, "mod-list.json"), "w", encoding="utf-8") as fh:
            json.dump({"mods": [{"name": n, "enabled": n in listed} for n in BUILT_IN]
                      + [{"name": n, "enabled": True} for n in listed if n not in BUILT_IN]}, fh)
        settings = os.path.join(self.root, "mod-settings.dat")
        if os.path.exists(settings):
            shutil.copyfile(settings, os.path.join(mods_dir, "mod-settings.dat"))
            notes.append("the live game's mod settings")
        return [f"pack {name}, {len(listed)} mods"] + notes

    def state(self):
        try:
            with open(self.state_file, encoding="utf-8") as fh:
                st = json.load(fh)
        except (OSError, ValueError):
            return None
        return st if _alive(st.get("pid")) else None

    def save_path(self, name):
        return os.path.join(self.saves, f"{name}.zip")

    def names(self):
        if not os.path.isdir(self.saves):
            return []
        return sorted(f[:-4] for f in os.listdir(self.saves) if f.endswith(".zip"))

    def start(self, name="start", spectate=False):
        """The server from save state ``name``, paused. ``spectate``: on ``SPECTATE_PORT`` and
        listed on the LAN, for a client to join and watch (at a speed it can keep up with: a
        client simulates every tick too). -> a report line."""
        st = self.state()
        if st is not None:
            return f"sim: already running from {st['save']} (fk sim stop first, or fk sim load)"
        if not os.path.exists(self.save_path(name)):
            raise SimError(f"no save state {name} in {self.saves}"
                           + (" (fk sim fetch copies the run's start)" if name == "start" else ""))
        if not os.path.exists(self.exe):
            raise SimError(f"no Factorio at {self.exe} (FK_LAPTOP_FACTORIO names another)")
        notes = self._files(spectate)
        port = SPECTATE_PORT if spectate else _free_port(socket.SOCK_DGRAM)
        rcon_port = _free_port()
        with open(self.pw_file, encoding="utf-8") as fh:
            pw = fh.read().strip()
        args = [self.exe, "--config", os.path.join(self.root, "config.ini"), "--port", str(port),
                "--rcon-bind", f"127.0.0.1:{rcon_port}", "--rcon-password", pw,
                "--server-settings", os.path.join(self.root, "server-settings.json"),
                "--start-server", self.save_path(name)]
        log = open(os.path.join(self.root, "server.log"), "w", encoding="utf-8")
        kw = _spawn_kw()
        if os.name == "nt":
            kw["creationflags"] &= ~_NO_WINDOW     # as before: the server's own console flags
        proc = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, **kw)
        log.close()
        st = {"pid": proc.pid, "port": port, "rcon_port": rcon_port, "save": name,
              "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "spectate": bool(spectate)}
        with open(self.state_file, "w", encoding="utf-8") as fh:
            json.dump(st, fh)
        t0 = time.time()
        while time.time() - t0 < BOOT_S:
            if proc.poll() is not None:
                raise SimError(f"the server exited ({proc.returncode}): "
                               f"{os.path.join(self.root, 'server.log')}")
            try:
                # 5.6: a planner runs as fast as the machine allows (a server save keeps no
                # speed, and the game's own default, real time, cost a player a 5-minute play);
                # one being watched starts at real time
                got = self.lua("local was = game.tick_paused game.tick_paused = true "
                               + ("game.speed = 1 " if spectate else f"game.speed = {MAX_SPEED} ")
                               + "rcon.print(game.tick .. ' ' .. tostring(was))").strip().split()
                if got and got[0].isdigit():
                    tick = got[0]
                    line = (f"sim: running from save state {name}, paused at tick {tick}"
                            + self.restore_records(name)
                            + (f" ({'; '.join(notes)})" if notes else "")
                            + (f"; join to watch at {self.address()}" if spectate else ""))
                    if got[1:] == ["false"]:
                        # 2.0.64: a save written by a running server (the fetched start, a
                        # fetch --live, the live game's own) isn't paused, so every boot ran on
                        # until this call paused it, at its saved speed: tens to hundreds of
                        # ticks, a different number each time (the opus player saw it). Saved
                        # again now, paused, it loads at this tick every time
                        self.save(name)
                        line += (f" (it was saved running, so a boot ran on to here; saved again "
                                 f"paused, it loads at tick {tick} from now on)")
                    return line
            except (OSError, link.LinkError):
                pass
            time.sleep(1)
        self.stop()
        raise SimError(f"no RCON answer within {BOOT_S} s: {os.path.join(self.root, 'server.log')}")

    def stop(self):
        st = self.state()
        if st is None:
            return "sim: not running"
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(st["pid"])], capture_output=True,
                           creationflags=_NO_WINDOW)
        else:
            os.kill(int(st["pid"]), 9)
        for _ in range(20):
            if not _alive(st["pid"]):
                break
            time.sleep(0.25)
        return f"sim: stopped (it ran from {st['save']}; unsaved ticks are gone)"

    def address(self):
        """Where a client joins the planner: this machine's LAN address and the server's port."""
        st = self.state()
        if st is None:
            return None
        ip = "127.0.0.1"
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            try:
                s.connect(("192.168.1.1", 9))          # no packet is sent: it picks the route
                ip = s.getsockname()[0]
            except OSError:
                pass
        return f"{ip}:{st['port']}"

    def rcon(self, timeout=30.0):
        st = self.state()
        if st is None:
            raise SimError("the planner is not running (fk sim start)")
        return link.Rcon("127.0.0.1", st["rcon_port"], self.pw_file, timeout=timeout)

    def lua(self, text, timeout=30.0):
        with self.rcon(timeout) as r:
            return r.lua(text)

    def when_state(self, tests):
        """What a playback ``when`` line's tests read in the game now (``link.lua_when``): ->
        {ghosts, stock: {item: n}, tech: {name: bool}}."""
        tests = [x for t in tests for x in (_cond_leaves(t[1]) if t[0] == "cond" else [t])]
        items = sorted({t[1] for t in tests if t[0] == "stock"})
        techs = sorted({t[1] for t in tests if t[0] == "tech"})
        made = sorted({t[1] for t in tests if t[0] == "made"})
        # 4.0.22: totals made, robots, a machine's finished count, a placement's progress
        total = sorted({t[1] for t in tests if t[0] == "total"})
        bots = any(t[0] == "bots" for t in tests)
        machines = sorted({t[1] for t in tests if t[0] == "finished"})
        names = sorted({t[1] for t in tests if t[0] in ("built", "stocked")})
        free = sorted({t[1] for t in tests if t[0] == "free"})       # free stock
        places = {}
        if names:
            from . import own as ownmod
            rec = ownmod.load(self.root, SURFACE) or {}
            for n in names:
                # a paste's rows are keyed `<surface>:paste/<placement>/<row>`
                places[n] = [[r.name, r.x, r.y] for r in rec.values()
                             if str(r.key).split(":", 1)[-1].startswith((f"paste/{n}/", f"{n}/"))]
        got = json.loads(self.lua(link.lua_when(SURFACE, FORCE, items, techs, made, total, bots,
                                                machines, places, free), timeout=60))
        for k in ("stock", "tech", "made", "total", "bots", "finished", "places", "free"):
            if not isinstance(got.get(k), dict):
                got[k] = {}
        return got

    def env(self):
        """The link settings that point any fkcore game command at the planner."""
        st = self.state()
        if st is None:
            raise SimError("the planner is not running (fk sim start)")
        return {"FK_RCON_HOST": "127.0.0.1", "FK_RCON_PORT": str(st["rcon_port"]),
                "FK_RCON_PW_FILE": self.pw_file,
                "FK_SCRIPT_OUTPUT": os.path.join(self.write, "script-output"), "FK_PLANNER": "1",
                "FK_RECORDS": self.root}

    # -- save states ------------------------------------------------------------------------------
    def save(self, name, records=False):
        """Save state ``name``. ``records`` (3.8): the paste engine's own and placements records
        (``sim\\out\\own``, ``sim\\out\\placements``) kept beside it, as ``NAME.records.json``,
        and put back when it loads, so a paste after the load diffs against the records of that
        game, not of whatever ran last."""
        if not name or any(c in name for c in "\\/:*?\"<>| "):
            raise SimError(f"a save state's name is one word, got {name!r}")
        path = self.save_path(name)
        before = os.path.getmtime(path) if os.path.exists(path) else 0
        tick = self.lua(f"game.server_save('{name}') rcon.print(game.tick)").strip()
        for _ in range(60):
            if os.path.exists(path) and os.path.getmtime(path) > before:
                time.sleep(0.5)
                if records:
                    self.keep_records(name)
                return f"sim: saved state {name} at tick {tick}" + self._lineage(name)
            time.sleep(0.5)
        raise SimError(f"the game did not write {path}")

    # -- the paste records beside a save (3.8) ----------------------------------------------------
    RECORDS = ("own", "placements")

    def records_path(self, name):
        return os.path.join(self.saves, f"{name}.records.json")

    def records(self):
        """{"own/nauvis.json": text, "placements/nauvis.json": text}: the paste engine's records
        as they stand, byte for byte."""
        out = {}
        for kind in self.RECORDS:
            d = os.path.join(self.root, "out", kind)
            if not os.path.isdir(d):
                continue
            for f in sorted(os.listdir(d)):
                if f.endswith(".json"):
                    with open(os.path.join(d, f), encoding="utf-8", newline="") as fh:
                        out[f"{kind}/{f}"] = fh.read()
        return out

    def keep_records(self, name):
        os.makedirs(self.saves, exist_ok=True)
        tmp = self.records_path(name) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"save": name, "about": "the paste records of this save state (fkcore.sim)",
                       "records": self.records()}, fh)
        os.replace(tmp, self.records_path(name))

    def restore_records(self, name):
        """The records kept beside save state ``name`` put back (those it has none of removed);
        a save with none beside it leaves the records as they are. -> a note for the line."""
        try:
            with open(self.records_path(name), encoding="utf-8") as fh:
                recs = json.load(fh).get("records") or {}
        except (OSError, ValueError):
            return ""
        for kind in self.RECORDS:
            d = os.path.join(self.root, "out", kind)
            if os.path.isdir(d):
                for f in os.listdir(d):
                    if f.endswith(".json") and f"{kind}/{f}" not in recs:
                        os.remove(os.path.join(d, f))
        for rel, body in recs.items():
            kind, _, f = rel.partition("/")
            if kind not in self.RECORDS or not f or os.path.basename(f) != f:
                continue
            d = os.path.join(self.root, "out", kind)
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, f), "w", encoding="utf-8", newline="") as fh:
                fh.write(body)
        return f", its paste records put back ({len(recs)} file{'s' if len(recs) != 1 else ''})"

    def _lineage(self, name):
        """3.0 (``fkcore.simview``): NAME's parent (the state the running game came from), its
        stats and map into ``sim\\lineage.json``; then NAME is the head the next save comes from."""
        from . import simview
        st = self.state() or {}
        note = simview.record(self, name, st.get("head") or st.get("save"))
        if st:
            st["head"] = name
            with open(self.state_file, "w", encoding="utf-8") as fh:
                json.dump(st, fh)
        return note

    def load(self, name):
        if self.archive().on:
            raise SimError("explore mode picks the state: fk sim explore next for another "
                           "episode, or fk sim explore off")
        if not os.path.exists(self.save_path(name)):
            raise SimError(f"no save state {name} (fk sim saves)")
        st = self.state()
        # 3.0 (11-02, the seablock player: "fk sim load resets speed to 1"): a server save
        # doesn't keep game.speed, so the speed it ran at is set again after the load
        speed = None
        if st is not None and not st.get("spectate"):
            try:
                speed = float(self.lua("rcon.print(game.speed)").strip())
            except (OSError, link.LinkError, ValueError):
                speed = None
        self.stop()
        line = self.start(name, spectate=bool(st and st.get("spectate")))
        if speed and speed != 1:
            self.lua(f"game.speed = {speed} rcon.print('ok')")
            line += f", speed {speed:g} as before"
        return line

    def kickoff(self, name="start"):
        """3.0 (11-02): the run's kickoff setup (``fkcore.kickoff_setup``: landfill, bootstrap,
        robots, kit chests, starter research, the pack's own) on the bare map the planner runs,
        then saved as ``name``. For a run whose fetched start is the map from before its kickoff
        (``kickoff-v1.sh`` copied the start before its second save landed, up to 3.0). The map
        refuses a second setup. -> report lines."""
        from . import kickoff_setup
        from . import pack as _pack
        if self.state() is None:
            raise SimError("the planner is not running (fk sim start)")
        got = kickoff_setup.run(self, pack=_pack.name() or None)
        out = [f"sim: kickoff {k}: {v}" for k, v in got.items()]
        if any("REFUSED" in str(v) for v in got.values()):
            return out + ["sim: this map was set up already; nothing saved"]
        if os.path.exists(self.save_path(name)) and not os.path.exists(self.save_path("bare")):
            shutil.copyfile(self.save_path(name), self.save_path("bare"))
            out.append(f"sim: the map before it kept as save state bare")
        return out + [self.save(name)]

    def add_save(self, src, name):
        """Copy a save file in as save state ``name`` (the run's start, fetched from the host)."""
        os.makedirs(self.saves, exist_ok=True)
        shutil.copyfile(src, self.save_path(name))
        return f"sim: save state {name} from {src}"

    # -- time ---------------------------------------------------------------------------------------
    def tick(self):
        return int(self.lua("rcon.print(game.tick)").strip())

    def hands(self):
        """The force's inserter hand sizes as the game stands: (hand, bulk hand), 1 + its
        ``inserter_stack_size_bonus`` and ``bulk_inserter_capacity_bonus`` (what a build's diff
        reads off the live game, ``togame.save_hands``)."""
        a, b = (int(float(x)) for x in self.lua(
            f"local f = game.forces['{FORCE}'] rcon.print(f.inserter_stack_size_bonus .. ' ' .. "
            "f.bulk_inserter_capacity_bonus)").split())
        return 1 + a, 1 + b

    def speed(self, x):
        x = float(x)
        if not 0.01 <= x <= MAX_SPEED:
            raise SimError(f"speed {x}: from 0.01 to 1000 (1 is real time)")
        return self.lua(f"game.speed = {x} rcon.print('sim: speed ' .. game.speed)").strip()

    def run(self, ticks=None, until=None, wait_s=None):
        """Move the game on ``ticks`` ticks (or to tick ``until``), then stand still again.
        -> (the tick it stands at, a report line). In explore mode it runs in chunks and checks
        the cell after each (``_explore_run``)."""
        now = self.tick()
        n = int(ticks) if ticks is not None else int(until) - now
        if n < 0:
            raise SimError(f"tick {until} is past: the game is at {now}")
        if n == 0:
            return now, f"sim: at tick {now}"
        arch = self.archive()
        if arch.on and arch.episode is not None:
            return self._explore_run(arch, now, n, wait_s)
        return self._run(now, n, wait_s)

    def game_speed(self):
        return float(self.lua("rcon.print(game.speed)").strip())

    def _run(self, now, n, wait_s=None):
        speed = float(self.lua("rcon.print(game.speed)").strip() or 1)
        budget = wait_s if wait_s is not None else max(30.0, n / 60.0 / max(speed, 0.01) * 3 + 30)
        self.lua(f"game.tick_paused = true game.ticks_to_run = {n} rcon.print('ok')")
        t0 = time.time()
        while time.time() - t0 < budget:
            got = self.lua("rcon.print(game.ticks_to_run .. ' ' .. game.tick)").split()
            left = int(got[0]) if got else 0
            if self.beat and len(got) > 1:
                self.beat(int(got[1]))
            if left == 0:
                at = self.tick()
                return at, f"sim: ran {n} ticks to tick {at} in {time.time() - t0:.1f} s"
            if self.halt and self.halt():
                # 4.0.13: fk sim stop: the ticks still to run are dropped, the game stands still
                at = int(self.lua("game.ticks_to_run = 0 rcon.print(game.tick)").strip())
                raise PlayStopped(at)
            # 4.0.13: a poll sized to the ticks left at this speed (it was 1 s for 600 or more,
            # so a game minute at speed 100, 0.6 s of game, took a whole second or more)
            time.sleep(min(1.0, max(0.1, left / (60.0 * max(speed, 0.01)) / 2)))
        raise SimError(f"the game did not run {n} ticks within {budget:.0f} s")

    def run_through(self, n, each=None, wait_s=None):
        """Move the game on ``n`` ticks as ONE run (4.0.20, for a server someone is watching):
        nothing stops it on the way. ``each(tick)`` is called several times a wall second with
        the tick the game is at, while it runs; when it returns true the run is cut short there.
        -> (the tick it stands at, a report line)."""
        now, n = self.tick(), int(n)
        if n <= 0:
            return now, f"sim: at tick {now}"
        speed = float(self.lua("rcon.print(game.speed)").strip() or 1)
        budget = wait_s if wait_s is not None else max(30.0, n / 60.0 / max(speed, 0.01) * 3 + 30)
        self.lua(f"game.tick_paused = true game.ticks_to_run = {n} rcon.print('ok')")
        t0 = time.time()
        while time.time() - t0 < budget:
            got = self.lua("rcon.print(game.ticks_to_run .. ' ' .. game.tick)").split()
            left, at = (int(got[0]), int(got[1])) if len(got) > 1 else (0, now)
            if self.beat:
                self.beat(at)
            if left == 0:
                return at, f"sim: ran {at - now} ticks to tick {at} in {time.time() - t0:.1f} s"
            if self.halt and self.halt():
                at = int(self.lua("game.ticks_to_run = 0 rcon.print(game.tick)").strip())
                raise PlayStopped(at)
            if each and each(at):
                at = int(self.lua("game.ticks_to_run = 0 rcon.print(game.tick)").strip())
                return at, f"sim: ran {at - now} ticks to tick {at} in {time.time() - t0:.1f} s"
            time.sleep(min(0.25, max(0.05, left / (60.0 * max(speed, 0.01)) / 2)))
        raise SimError(f"the game did not run {n} ticks within {budget:.0f} s")

    # -- building -----------------------------------------------------------------------------------
    def _rows(self, path, cat):
        """The file's codec rows, and (5.0.11) a layout's ``w`` records (``[fkp.Wire]``, its own
        keys): a blueprint's and a hand file's wires ride on the rows as ``wire`` attrs."""
        from . import fkp
        if path.endswith(".fkp"):
            lay = fkp.load(path)
            return codec.rows_of(lay), list(lay.wires)
        with open(path, encoding="utf-8") as fh:
            text = fh.read().strip()
        if path.endswith(".json"):
            text = json.loads(text)["bp"]
        else:
            # 4.0.31: a hand entity list (fkcore.hand) is pasted as the blueprint it makes
            from . import hand
            if hand.is_hand(text):
                rows, problems = hand.codec_rows(text, cat)
                if problems:
                    raise SimError(f"{path}: " + "; ".join(problems[:3])
                                   + (f" ... and {len(problems) - 3} more" if len(problems) > 3
                                      else "") + " (fk hand check FILE lists them)")
                return rows, []
        rows, _description = codec.read_blueprint(text)
        return rows, []

    def _built(self, path, at, cat, free, name=None, over=False, surface=None,
               settings_only=False, keep_settings=False):
        """3.7.1: a sim paste runs on the toolkit's paste engine (``apply.paste_at``, as ``fk
        paste`` does): what stands is diffed, identical rows are kept, other tiers upgraded,
        settings written in place, turned things re-laid, and the rows an earlier paste of the
        same placement had that this file drops are ordered out. A placement is named by
        ``name`` (``as NAME`` in a playback line), else by the file's stem, so pasting the next
        stage of one design under one name moves what stands to it. A row with something else on
        its tiles (the kit, another placement) is held, as in the game, and never silently: each
        one is a MISMATCH line under the paste's line (3.9.3). With ``over`` (``paste FILE @X,Y
        [as NAME] over``, 4.0.18) nothing is held: the paste goes over what another placement or
        the kit has on its tiles, as the player's force paste does (a ghost, the old thing ordered
        out), and the line says how many it took. The sim reports what the paste did in the game,
        not checks of the build.

        4.0.26: ``surface`` (``on SURFACE``) is where it goes, nauvis by default; the engine's own
        and placement records are a file a surface as they always were. On a space platform's
        surface the foundation is laid first and a hub row is the platform's own hub
        (:meth:`_platform`).

        5.0.14: ``settings_only`` (``paste FILE @X,Y as NAME settings-only``) writes only the
        settings of the file's rows that stand as the file has them, pasted by placement NAME
        (``apply.settings_at``): no ghost, nothing ordered out, the placement record as it was.

        5.0.16: ``keep_settings`` (``paste FILE @X,Y as NAME keep-settings``) is a paste as any
        other, but the rows of NAME that stand as the file has them keep the settings that stand
        (``apply.keep_standing``): a cumulative stage paste after a settings-only trigger leaves
        the trigger's switch in place."""
        if settings_only and keep_settings:
            raise SimError("keep-settings and settings-only contradict each other: settings-only "
                           "writes only the settings of what stands, keep-settings none there")
        from . import apply as applymod, own as ownmod, placements as placemod
        surface = surface or SURFACE
        got, wires = self._rows(path, cat)
        rows = [dict(r, x=float(r["x"]) + at[0], y=float(r["y"]) + at[1]) for r in got]
        stem = name or re.sub(r"\.(fkp|json|bp|txt)$", "", os.path.basename(path), flags=re.I)
        pid = re.sub(r"[^A-Za-z0-9_.-]+", "-", stem).strip("-") or "paste"
        if settings_only:
            if not rows:
                raise SimError(f"{path}: no entities in it")
            x0, y0, x1, y1 = applymod.scope_area(rows, cat, margin=0)
            area = (x0 - 1, y0 - 1, x1 + 1, y1 + 1)
            for k, row in enumerate(rows):
                row["src"] = f"{pid}/{row.get('src') or row['name'] + str(k)}"
            out_dir, link.OUT_DIR = link.OUT_DIR, os.path.join(self.write, "script-output")
            try:
                with self.rcon() as r:
                    own = ownmod.load(self.root, surface) or {}
                    rep, own = applymod.paste_at(r, surface, pid, rows, cat, area, force=FORCE,
                                                 own=own, tag="sim-settings", wires=wires,
                                                 settings_only=True)
                ownmod.save(self.root, surface, own)
            finally:
                link.OUT_DIR = out_dir
            return "sim: " + rep.line(os.path.basename(path))
        if not rows:
            # exp10 (12-05): toolkit 4.0.22 took a placement up when an empty layout was
            # pasted under its name (v16's *-off.fkp steps); keep that, refuse otherwise
            recs0 = placemod.load(self.root, surface or SURFACE)
            if pid in recs0 and getattr(recs0[pid], "area", None):
                area = tuple(recs0[pid].area)
            else:
                raise SimError(f"{path}: no entities in it")
        else:
            x0, y0, x1, y1 = applymod.scope_area(rows, cat, margin=0)
            area = (x0 - 1, y0 - 1, x1 + 1, y1 + 1)
        # paste_surface keys a row by its src without the first part: keep the whole src (a
        # layout's keys, `lk1/m0`), so rows stay apart and one design's rows keep their keys from
        # one stage's file to the next
        for k, row in enumerate(rows):
            row["src"] = f"{pid}/{row.get('src') or row['name'] + str(k)}"
        recs = placemod.load(self.root, surface)
        others = [rec for k, rec in recs.items() if k != pid]
        # an earlier paste of the same placement spans its own area: the new one covers both, so
        # the rows it drops are inside the scope and are ordered out
        if pid in recs and getattr(recs[pid], "area", None):
            a = recs[pid].area
            area = (min(area[0], a[0]), min(area[1], a[1]), max(area[2], a[2]), max(area[3], a[3]))
        # the engine reads the game's answers from script-output: the planner's own, not the
        # live server's
        out_dir, link.OUT_DIR = link.OUT_DIR, os.path.join(self.write, "script-output")
        try:
            return self._engine(path, at, cat, free, rows, area, stem, pid, recs, others, over,
                                surface, wires, keep_settings)
        finally:
            link.OUT_DIR = out_dir

    def _platform(self, r, surface, rows, cat, area, at, free, pid=""):
        """4.0.26: a paste that has to do with a space platform. A layout with a hub in it goes
        on a platform's surface with its hub on the platform's own (the row is that hub: it is
        not pasted); on a platform's surface the foundation the rows need is laid as tile ghosts
        before the rows go down (set at once on a free build), and every tile the platform will
        not lay is a line: an island, a collector's mouth with foundation in it.
        -> (the rows to paste, lines to say first)."""
        from . import platform as platmod
        hubs = [row for row in rows if row["name"] == platmod.HUB]
        if surface == SURFACE and not hubs:
            return rows, []
        got = platmod.read(r, surface, (area[0] - 8, area[1] - 8, area[2] + 8, area[3] + 8))
        if got is None:
            raise SimError(f"no surface {surface} in the game (a platform's is platform-N: "
                           "`fk sim GAME game lua` reads game.surfaces)")
        if not got.get("platform") or not got.get("hub"):
            if hubs:
                raise SimError(f"this layout has a {platmod.HUB}: it goes on its platform's "
                               f"surface (`on platform-1`), and {surface} is no platform's")
            return rows, []
        gx, gy = got["hub"]
        if hubs:
            hx, hy = float(hubs[0]["x"]), float(hubs[0]["y"])
            if (hx, hy) != (gx, gy):
                raise SimError(f"the layout's hub would land at {hx:g},{hy:g} and the platform's "
                               f"stands at {gx:g},{gy:g}: paste it @{at[0] + gx - hx:g},"
                               f"{at[1] + gy - hy:g}")
        ents = list(rows) if hubs else list(rows) + [{"src": "the hub", "name": platmod.HUB,
                                                      "x": gx, "y": gy}]
        f = platmod.foundation(ents, cat, standing=got["tiles"])
        laid, left = platmod.lay(r, surface, FORCE, f)
        if free and left:
            r.lua(_lua_tiles(area, surface))
        lines = [f"sim: foundation on {surface} ({got['platform']}): {f.summary()}; {laid} new "
                 f"tile ghosts" + (", set at once" if free else f", {left} open on the surface")]
        head = f"{pid}/"
        lines += [f"  !! {code} {where[len(head):] if where.startswith(head) else where}: {msg}"
                  for code, where, msg in f.problems]
        return [row for row in rows if row["name"] != platmod.HUB], lines

    def _engine(self, path, at, cat, free, rows, area, stem, pid, recs, others, over=False,
                surface=SURFACE, wires=(), keep_settings=False):
        from . import apply as applymod, own as ownmod, placements as placemod
        SURFACE = surface                   # the paste's surface, for everything below
        with self.rcon() as r:
            rows, first = self._platform(r, SURFACE, rows, cat, area, at, free, pid)
            r.lua(link.lua_generate_area(SURFACE, FORCE, area))
            r.lua(f"game.forces['{FORCE}'].chart(game.get_surface('{SURFACE}'), "
                  f"{{{{{area[0]}, {area[1]}}}, {{{area[2]}, {area[3]}}}}}) rcon.print('ok')")
            own = ownmod.load(self.root, SURFACE) or {}
            rep, own = applymod.paste_at(r, SURFACE, pid, rows, cat, area, free=free, force=FORCE,
                                         own=own, placements=others, over_foreign=over,
                                         label=f"fk sim {'place' if free else 'paste'} {pid}",
                                         tag="sim-paste", wires=wires,
                                         keep_settings=keep_settings)
            ghosts = None
            if free:
                ghosts = r.lua(f"rcon.print(game.get_surface('{SURFACE}').count_entities_filtered"
                               f"{{area = {{{{{area[0]}, {area[1]}}}, {{{area[2]}, {area[3]}}}}}, "
                               "type = 'entity-ghost'})").strip()
        ownmod.save(self.root, SURFACE, own)
        if rep.stock is not None:
            from . import material
            material.save_stock(self.root, rep.stock, f"fk sim paste {pid}")
        placemod.put_all(self.root, SURFACE, [placemod.Record(
            pid, SURFACE, stem, None, placemod.rows_key(rows, at), [at[0], at[1]], 0, list(area),
            rep.tick, f"fk sim {'place' if free else 'paste'} {path}", "paste", path, len(rows))])
        return "\n".join(first + [self._said(pid, len(rows), rep, free, ghosts)])

    @staticmethod
    def _said(pid, n, rep, free, ghosts):
        """One line: what the paste did in the game."""
        bits = [f"{rep.pasted} new" + (" built" if free else " ghosts")]
        for label, got in (("upgraded", rep.upgraded), ("settings written", rep.written),
                           ("turned", rep.rotated), ("laid fresh", rep.fresh),
                           ("replaced", rep.replaced)):
            if got:
                bits.append(f"{len(got)} {label}")
        if rep.decon:
            # 5.5.3 (exp11): which instances, so a stage pasted after a later one says whose
            # rows it takes up
            names = gone_instances(getattr(rep, "gone_keys", ()))
            bits.append(f"{rep.decon} ordered out"
                        + (f" ({', '.join(names)})" if names else ""))
        if rep.refused:
            bits.append(f"{len(rep.refused)} held by what stands there")
        if getattr(rep, "taken", None):
            bits.append(f"{len(rep.taken)} pasted over what stood there")
        if free and ghosts not in (None, "", "0"):
            bits.append(f"{ghosts} ghosts left")
        line = (f"sim: {'place' if free else 'paste'} {pid}: {n} rows, " + ", ".join(bits)
                + (f" (tick {rep.tick})" if rep.tick is not None else ""))
        # 5.0.16: what a keep-settings paste left as it stands, where the file differs
        kept = rep.keep_line() if getattr(rep, "keep_line", None) else None
        if kept:
            line += f"\n  {kept}"
        # 3.9.3: a held row is never silent: one MISMATCH line each, what stands there and whose
        # 4.0.16: the bill against the stock, and its material: a play log reads as a stock history
        held = list(getattr(rep, "stock_lines", None) or ())
        held += [f"  MISMATCH {m.local()} ({m.name} at {m.x:g},{m.y:g}): {m.old} stands there, "
                 f"{m.owner}; held, not pasted" for m in rep.refused[:12]]
        if len(rep.refused) > 12:
            held.append(f"  ... and {len(rep.refused) - 12} more MISMATCH rows")
        # 5.0.11: the wire pass's line (wires laid on ghosts and standing ends, wires waiting)
        wired = rep.wires.summary() if getattr(rep, "wires", None) is not None else None
        if wired:
            held.append(f"  {wired}")
        return "\n".join([line] + held)

    def place(self, path, at, cat, name=None, over=False, surface=None):
        self._fair("place")
        return self._built(path, at, cat, True, name, over, surface)

    def paste(self, path, at, cat, name=None, over=False, surface=None, settings_only=False,
              keep_settings=False):
        got = self._built(path, at, cat, False, name, over, surface, settings_only,
                          keep_settings)
        arch = self.archive()
        if arch.on and arch.episode is not None:
            arch.record(self.tick(), "paste", [arch.keep_file(os.path.abspath(path)), at[0], at[1]])
            arch.write()
        return got

    def remove(self, area):
        self._fair("remove")
        return self.lua(f"""
local s = game.get_surface('{SURFACE}')
local n = 0
for _, e in pairs(s.find_entities_filtered{{area = {{{{{area[0]}, {area[1]}}}, {{{area[2]}, {area[3]}}}}}}}) do
  if e.valid and e.type ~= 'character' and e.type ~= 'resource' then e.destroy() n = n + 1 end
end
rcon.print('sim: removed ' .. n .. ' entities')
""").strip()

    def decon(self, area):
        n = self.lua(link.lua_decon(SURFACE, FORCE, area)).strip()
        arch = self.archive()
        if arch.on and arch.episode is not None:
            arch.record(self.tick(), "decon", list(area))
            arch.write()
        return f"sim: {n} entities ordered out"

    # -- explore (2.0.64, fkcore.explore) -------------------------------------------------------------
    def archive(self):
        from . import explore
        return explore.Archive(self.root)

    def _fair(self, verb):
        """In explore mode a trajectory is what the live game could do: ghosts and robots,
        decon, research and Lua. A free build or a free removal would make its cells worthless."""
        arch = self.archive()
        if arch.on:
            raise SimError(f"{verb} is off in explore mode (a free build makes the cells worthless "
                           "as a speedrun): paste ghosts for the robots, decon for taking up; "
                           "fk sim explore off ends the mode")

    def made(self):
        """{tick, made: {item: produced}, can: [items the force can make]} from the game."""
        from . import explore
        got = json.loads(self.lua(explore.LUA_MADE).strip() or "{}")
        made = got.get("made") or {}
        return {"tick": int(got.get("tick", 0)), "made": made if isinstance(made, dict) else {},
                "can": list(got.get("can") or []),
                "researched": list(got.get("researched") or [])}

    def tech_tree(self, arch):
        """The game's tech tree (``fkcore.techcost``), read once into the archive's folder
        (prototypes don't change while the game runs). -> a techcost.Tree."""
        from . import techcost
        path = os.path.join(arch.root, "techtree.json")
        if os.path.exists(path):
            tree = techcost.Tree.load(path)
            # a 2.0.66 read has no recipe amounts, and worth (2.0.67) needs them; one from before
            # 3.0 has no recipe energy, which worth's power cost needs: read it again
            if any(isinstance(r.get("ina"), dict) and r["ina"] and "energy" in r
                   for r in tree.recipes.values()):
                return tree
            os.remove(path)
        if not os.path.exists(path):
            tag = f"techtree-{os.getpid()}"
            got = self.lua(techcost.LUA_DUMP.replace("{tag}", tag), timeout=60).strip()
            src = os.path.join(self.write, "script-output", "fk5", f"{tag}.json")
            if got != "1" or not os.path.exists(src):
                raise SimError(f"the tech tree read failed: {got[:200]}")
            os.makedirs(arch.root, exist_ok=True)
            shutil.move(src, path)
        return techcost.Tree.load(path)

    def _explore_check(self, arch):
        """The cell now, offered to the archive, and the round's manifest brought up to date.
        Silent: the player sees the manifest, never the cells (2.0.65)."""
        from . import explore
        st = arch.settings
        got = self.made()
        levels = explore.cell(got["made"], float(st["base"]))
        ep = arch.episode
        k = explore.key(levels)
        path = ep.setdefault("path", [ep["go"]])
        if path[-1] != k:
            path.append(k)                  # every cell the round passes, in order (2.0.67)
        verdict = arch.offer(levels, got["tick"], ep["traj"], lambda name: self.save(name),
                             path=path[:-1])
        if verdict:
            (ep["found"] if verdict == "new" else ep["faster"]).append(explore.key(levels))
        if ep.get("reached") is None and explore.reached(levels, ep["goal"]):
            ep["reached"] = got["tick"]
        ep["now"] = levels
        ep["made"] = {i: got["made"].get(i, 0) for i in ep["goal"]}
        arch.write()

    def _explore_run(self, arch, now, n, wait_s):
        """``run`` in a round: chunks, the cell checked after each, and the round ended when its
        manifest is met, its budget of ticks spent or its minutes up (2.0.65, Rory: "it shouldn't
        make the agent wait until it gets to the goal cell"). Then, with ``auto``, the next round."""
        from . import explore
        st = arch.settings
        chunk = max(60, int(st["chunk"]))
        done, t0 = 0, time.time()
        why = explore.round_end(arch.episode, st, now, time.time())
        while why is None and done < n:
            left = explore.ticks_left(arch.episode, st, self.tick())
            step = min(chunk, n - done, left if left is not None else chunk)
            if step <= 0:
                break
            self._run(self.tick(), step, wait_s)
            done += step
            self._explore_check(arch)
            arch = self.archive()
            why = explore.round_end(arch.episode, st, self.tick(), time.time())
        at = self.tick()
        line = f"sim: ran {done} ticks to tick {at} in {time.time() - t0:.1f} s" + (
            f" (of the {n} asked)" if done < n else "")
        if why is None:
            return at, f"{line}; manifest: {arch.goal_text()}"
        ep = arch.episode
        ep["ended"] = why
        arch.write()
        out = [line, f"ROUND {ep['n']} OVER: {why}. Manifest: {arch.goal_text()}"]
        if int(st.get("auto", 1)):
            out += self.explore_next()
            at = self.tick()
        else:
            out.append("fk sim explore next starts the next round")
        return at, "\n".join(out)

    def explore_on(self, base=None, dist=None, budget=None, chunk=None, prior=None, seed=None,
                   minutes=None, auto=None, pick=None, rise=None, steps=None):
        """Explore mode on (settings given are kept), the archive started from save state
        ``start`` when it is empty, and an episode begun. -> report lines."""
        from . import explore
        arch = self.archive()
        st = dict(arch.data.get("settings") or {})
        for k, v in (("base", base), ("dist", dist), ("budget", budget), ("chunk", chunk),
                     ("prior", prior), ("minutes", minutes), ("auto", auto), ("pick", pick),
                     ("rise", rise), ("steps", steps)):
            if v is not None:
                st[k] = v
        if float(st.get("base", 2)) <= 1:
            raise SimError("--base is the log's base, above 1 (2 by default; smaller is finer)")
        if arch.cells and st.get("base") is not None and \
                float(st["base"]) != float(arch.settings["base"]):
            raise SimError(f"the archive's cells are at base {arch.settings['base']}: "
                           "fk sim explore reset starts another")
        if st.get("pick", "grid") not in ("grid", "uniform", "track"):
            raise SimError("--pick grid (the map's V x H bins alike, the default), uniform (every "
                           "cell alike) or track (V bands, near the best path)")
        if float(st.get("rise", 0.1)) <= 0:
            raise SimError("--rise is how far up V a goal is, above 0 (0.1 is about 7% more worth)")
        arch.data["settings"] = st
        arch.data["on"] = True
        out = []
        if not arch.cells:
            if not os.path.exists(self.save_path("start")):
                raise SimError("no save state start (fk sim fetch)")
            # the start as saved, never a game that has run on from it since. A save made by a
            # running server isn't paused, so each boot runs a few ticks before RCON pauses it;
            # the root is saved again here, paused, and loads at the same tick every time
            self.stop()
            self.start("start")
            self.save("x0")
            arch.data["root"] = "x0"
            got = self.made()
            levels = explore.cell(got["made"], float(arch.settings["base"]))
            arch.cells[explore.key(levels)] = {"levels": levels, "tick": got["tick"],
                                               "save": "x0", "traj": [], "visits": 0,
                                               "path": [explore.key(levels)],
                                               "found": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                               "episode": 0, "parent": None, "beaten": 0}
            out.append(f"explore: archive started from save state start, kept paused as x0 "
                       f"(tick {got['tick']}, {len(levels)} items made)")
        arch.write()
        return out + self.explore_next(seed)

    def explore_next(self, seed=None):
        """A new episode: a go cell loaded, a goal given. -> report lines."""
        from . import explore
        arch = self.archive()
        if not arch.on:
            raise SimError("explore mode is off (fk sim explore on)")
        rng = random.Random(seed)
        go = arch.pick_go(rng)
        row = arch.cells[go]
        self.stop()
        self.start(row["save"])
        self.lua("game.speed = 100 rcon.print('ok')")
        got = self.made()
        # 2.0.66: what each item costs in science from here, so a step far up the tech tree costs
        # the science levels the goal lacks for it
        tree = self.tech_tree(arch)
        costs = tree.costs(got["researched"])
        needs = {item: tree.packs(techs) for item, techs in costs.items()}
        # 2.0.68: the goal picked in coordinates (V risen by --rise, an H band); the 2.0.66 walk
        # when no walk rises at all
        goal = arch.pick_goal_vh(row["levels"], needs, got["made"], rng) or \
            arch.pick_goal(row["levels"], got["can"], arch.settings["dist"], rng,
                           needs=needs, made=got["made"])
        ep = arch.start_episode(go, goal, got["tick"])
        ep["now"] = row["levels"]
        ep["made"] = {i: got["made"].get(i, 0) for i in goal}
        arch.write()
        st = arch.settings
        ends = [f"its budget of {int(st['budget']):,} ticks"] if int(st["budget"] or 0) else []
        if float(st.get("minutes") or 0):
            ends.append(f"{float(st['minutes']):g} minutes of yours")
        return [f"ROUND {ep['n']}: a game loaded at tick {got['tick']:,}, paused, speed 100. Make "
                "as fast as you can, in all (counting what was made before):",
                f"  manifest: {arch.goal_text()}",
                "  the round ends when it's met" + (f", or after {' or '.join(ends)}"
                                                     if ends else "")
                + ", and the next one loads by itself. Paste, decon, fk sim game research / lua, "
                "and run",
                "  an item far off or out of reach for now: think of the way that gets to it in the "
                "end, and take the first step on it (the research it needs, the factory before it)"]

    def explore_off(self):
        arch = self.archive()
        arch.data["on"] = False
        arch.data["episode"] = None
        arch.write()
        return f"explore: off ({len(arch.cells)} cells kept in the archive; the game as it stands)"

    def explore_game(self, args):
        """Record a game command (``fk sim game research ...``) in the episode's trajectory."""
        arch = self.archive()
        if arch.on and arch.episode is not None:
            args = list(args)
            if args[:1] == ["lua"] and "--file" in args:
                i = args.index("--file")
                with open(args[i + 1], encoding="utf-8") as fh:
                    args = ["lua", fh.read()]
            arch.record(self.tick(), "game", args)
            arch.write()
            return True
        return False


def _mod_version(f):
    """``name_1.2.3[.zip]`` -> (1, 2, 3), for the newest of a mod's versions."""
    v = f[:-4] if f.endswith(".zip") else f
    try:
        return tuple(int(p) for p in v.rsplit("_", 1)[1].split("."))
    except (IndexError, ValueError):
        return ()


#: 5.0.16: the flags that may end a place or paste line, in any order
_PASTE_FLAGS = {"over": "over", "settings-only": "only", "--settings-only": "only",
                "keep-settings": "keep", "--keep-settings": "keep"}


def _paste_words(words, keep=False):
    """The words after ``FILE @X,Y`` of a place or paste line: ``[as NAME] [on SURFACE] [over]
    [settings-only | keep-settings]`` -> (NAME or None, over, SURFACE or None, settings-only),
    with ``keep`` (5.0.16) (..., keep-settings) too, or None when they are something else (5.0.14:
    settings-only with over is something else). keep-settings with settings-only is refused: one
    writes only the settings of what stands, the other none there."""
    words = list(words)
    if not words:
        return None
    flags = []
    while words and words[-1] in _PASTE_FLAGS:
        flags.append(_PASTE_FLAGS[words.pop()])
    if len(set(flags)) != len(flags):
        return None
    over, only, kept = "over" in flags, "only" in flags, "keep" in flags
    if only and kept:
        raise SimError("keep-settings and settings-only contradict each other: settings-only "
                       "writes only the settings of what stands, keep-settings none there")
    if only and over:
        return None
    name = surface = None
    if len(words) >= 2 and words[0] in ("as", "--as"):
        name, words = words[1], words[2:]
    if len(words) >= 2 and words[0] in ("on", "--on"):
        surface, words = words[1], words[2:]
    if words:
        return None
    return (name, over, surface, only, kept) if keep else (name, over, surface, only)


def _line_words(words, i):
    """:func:`_paste_words` with keep-settings, for play line ``i``: a refusal names the line."""
    try:
        return _paste_words(words, keep=True)
    except SimError as exc:
        raise SimError(f"line {i}: {exc}") from None


def _lua_tiles(area, surface=SURFACE):
    """Lay the tile ghosts a paste left (the landfill the game puts under a blueprint on water;
    4.0.26: a platform's foundation on a free build)."""
    x0, y0, x1, y1 = area
    return f"""
local s = game.get_surface('{surface}')
local tiles = {{}}
for _, g in pairs(s.find_entities_filtered{{area = {{{{{x0}, {y0}}}, {{{x1}, {y1}}}}}, type = 'tile-ghost'}}) do
  tiles[#tiles + 1] = {{name = g.ghost_name, position = g.position}}
  g.destroy()
end
if #tiles > 0 then s.set_tiles(tiles) end
rcon.print(#tiles)
"""


# -- playback -----------------------------------------------------------------------------------------
def _xy(word):
    if not word.startswith("@"):
        raise SimError(f"a position is @X,Y, got {word!r}")
    x, y = word[1:].split(",")
    return float(x), float(y)


def _area(word):
    from . import cells
    try:
        return tuple(float(v) for v in cells.half_open(cells.area(word)))
    except ValueError as exc:
        raise SimError(str(exc)) from None


#: 12-12: the verbs that act on the game now, in a plan statement or a trigger's ``do``
ACT_VERBS = {"place": 2, "paste": 2, "remove": 1, "decon": 1, "save": 1, "speed": 1,
             "game": None}
#: what a plan's line may start with
PLAN_VERBS = ("from", "end", "on", "when", "at") + tuple(ACT_VERBS) + ("stop", "warn")
PLAN_FORM = ("a plan is `from SAVE`, `end TIME`, then statements that all start when the play "
             "does: actions (paste, place, remove, decon, game, save, speed, stop, warn), "
             "triggers (on NAME when COND do ACTION), waits (when COND, at TIME, at +TIME) and "
             "blocks: [ a b c ] runs each after the one before it is done, ( a b c ) together")


def _act_words(words, i):
    """``VERB ARGS...`` of an action -> (verb, args), args as the play takes them: a place or
    paste ``[FILE, (x, y), NAME, over, SURFACE, settings-only, keep-settings]`` (shortened where
    the rest are unset), an area ``[(x0, y0, x1, y1)]``, ``game``'s words, ``save``'s name,
    ``speed``'s value."""
    verb, args = words[0], list(words[1:])
    if verb in ON_SAYS:
        verb, args = _say_words(" ".join(words))
        if verb == "warn" and not args[0]:
            raise SimError(f'line {i}: warn takes its text: warn "TEXT"')
        return verb, args
    if verb not in ACT_VERBS:
        raise SimError(f"line {i}: {verb}: an action is one of {', '.join(ACT_VERBS)}, stop, warn")
    if ACT_VERBS[verb] is None:
        if not args:
            raise SimError(f"line {i}: game COMMAND ARGS ... (research NAME, lua --file F)")
        return verb, args
    if verb in ("place", "paste") and len(args) >= 2 and _line_words(args[2:], i):
        # [FILE, @X,Y, NAME], then over where it is said, then the surface where one is, then
        # settings-only, then keep-settings (5.0.16)
        name, over, surface, only, kept = _line_words(args[2:], i)
        if only and verb == "place":
            raise SimError(f"line {i}: settings-only goes on a paste (a place builds)")
        if kept and verb == "place":
            raise SimError(f"line {i}: keep-settings goes on a paste (a place builds)")
        args = args[:2] + ([name, over, surface, False, True] if kept else
                           [name, over, surface, True] if only else
                           [name, over, surface] if surface else [name, True] if over
                           else [name])
    elif len(args) != ACT_VERBS[verb]:
        n = ACT_VERBS[verb]
        raise SimError(f"line {i}: {verb} takes {n} argument{'s' if n > 1 else ''}"
                       + (" (FILE @X,Y [as NAME] [on SURFACE] [over] "
                          "[settings-only | keep-settings])" if verb in ("place", "paste") else "")
                       + f", got {len(args)}")
    if verb in ("place", "paste"):
        args = [args[0], _xy(args[1])] + args[2:]
    elif verb in ("remove", "decon"):
        args = [_area(args[0])]
    return verb, args


def _time_word(w, i):
    """``12000`` / ``3m20s`` / ``+3m`` -> ("=" or "+", ticks)."""
    return ("+", _ticks(w[1:], i, "+")) if w.startswith("+") else ("=", _ticks(w, i))


def _plan_tokens(text):
    """A plan's text -> tokens: ("open", "[" or "(", line), ("close", "]" or ")", line) and
    ("stmt", line, [words]). A statement is one line, or part of one up to a separating comma
    (a comma that ends a word: ``@0,0`` and areas keep theirs) or a block's bracket. A ``(`` or
    ``[`` that starts a statement opens a block; a ``)`` closes the condition's own ``(`` where
    one is open, else the block; text in double quotes is never split."""
    toks = []
    for i, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0]
        cur, depth, inq = [], 0, False

        def end():
            nonlocal cur, depth
            if cur:
                toks.append(("stmt", i, cur))
            cur, depth = [], 0
        for w in line.split():
            if inq:
                if w.count('"') % 2 == 0:
                    cur.append(w)
                    continue
                inq = False
                k = w.rindex('"') + 1
                body, rest = w, ""
                while len(body) > k and body[-1] in ")],":
                    rest, body = body[-1] + rest, body[:-1]
            else:
                while not cur and w[:1] in ("[", "("):
                    toks.append(("open", w[0], i))
                    w = w[1:]
                if not w:
                    continue
                if w.count('"') % 2 == 1:
                    inq = True
                    cur.append(w)
                    continue
                body, rest = w, ""
                while body and body[-1] in ")],":
                    rest, body = body[-1] + rest, body[:-1]
                depth += body.count("(") - body.count(")")
            if body:
                cur.append(body)
            for c in rest:
                if c == ")" and depth > 0:
                    depth -= 1
                    if cur:
                        cur[-1] += ")"
                    continue
                end()
                if c != ",":
                    toks.append(("close", c, i))
        end()
    return toks


def plan_parse(text):
    """A plan's text -> {"from": SAVE or None, "end": ("=" or "+", ticks) or None, "root": the top
    block, "stmts": [statement ...] in the file's order}. 12-12 (Rory: "the only staged execution
    is what is explicitly written"): every statement starts when the play does, as a trigger; a
    ``[ ... ]`` block opens each item once the item before it is done, a ``( ... )`` block opens
    its items together and is done once all are; the file is one ``( )`` block.

        from start                  the save state it plays from (first, once)
        end 8h   end +2h            where the play ends: a game time, or that long after it
                                    starts; with no end line, once every statement is done
        paste mine.fkp @0,0 as mine   an action: acts at the play's first look
        on t1 [repeat 5m] when COND do ACTION [; ACTION]   a trigger: acts the first time COND
                                    holds (again every 5m after, with repeat)
        when COND                   a wait: done once COND holds
        at 10m   at +3m             a wait: done at that game time, or 3m after it opens
        [ when ghosts<=0, paste b.fkp @0,0 as b ]   b waits for the ghosts
        [ (paste a.fkp @0,0 as a, paste c.fkp @9,0 as c), when built:a>=100%, paste d.fkp @0,0 ]

    A statement is a dict: "kind" (act, on, when, at), "line", "text" (its words), "path" (its
    place in the blocks, ``2.1``), "acts", "cond", "leaves", "repeat", "name", "at", "parent"; a
    block: "kind" ("[" or "("), "line", "items", "path", "parent". A wait that nothing waits on
    (one not followed in a ``[ ]`` block, itself or a block it is in) is refused: every
    statement starts at once, so it would hold nothing."""
    root = {"type": "block", "kind": "(", "line": 0, "items": [], "path": "", "parent": None}
    stack, stmts, names = [root], [], set()
    head = {"from": None, "end": None}
    for tok in _plan_tokens(text):
        if tok[0] == "open":
            b = {"type": "block", "kind": tok[1], "line": tok[2], "items": [], "parent": stack[-1]}
            stack[-1]["items"].append(b)
            stack.append(b)
            continue
        if tok[0] == "close":
            want = "[" if tok[1] == "]" else "("
            if len(stack) == 1:
                raise SimError(f"line {tok[2]}: `{tok[1]}` closes no block")
            if stack[-1]["kind"] != want:
                raise SimError(f"line {tok[2]}: `{tok[1]}` closes the `{stack[-1]['kind']}` of "
                               f"line {stack[-1]['line']}")
            stack.pop()
            continue
        _k, i, words = tok
        verb, args = words[0], words[1:]
        if verb in ("from", "end"):
            if len(stack) > 1:
                raise SimError(f"line {i}: {verb} goes at the top of the plan, not in a block")
            if len(args) != 1:
                raise SimError(f"line {i}: {verb} takes 1 argument, got {len(args)}")
            if head[verb] is not None:
                raise SimError(f"line {i}: a plan has one {verb} line")
            if verb == "from":
                if stmts or head["end"]:
                    raise SimError(f"line {i}: from goes first")
                head["from"] = args[0]
            else:
                head["end"] = _time_word(args[0], i)
            continue
        if verb == "run":
            raise SimError(f"line {i}: run is not a plan line: a wait is `at +{' '.join(args)}` "
                           "in a [ ] block, before what it holds")
        s = {"type": "stmt", "line": i, "text": " ".join(words), "parent": stack[-1],
             "acts": [], "cond": None, "repeat": None, "name": None, "at": None}
        if verb == "on":
            s["name"], s["repeat"], s["cond"], s["acts"] = _on_words(args, i)
            s["kind"] = "on"
            if s["name"] in names:
                raise SimError(f"line {i}: a trigger named {s['name']} is already on an earlier "
                               "line")
            names.add(s["name"])
        elif verb == "when":
            if "by" in args:
                raise SimError(f"line {i}: a when waits until its condition holds, with no `by`: "
                               "a deadline goes in the condition (when ghosts<=30 or time>=46m)")
            if not args:
                raise SimError(f"line {i}: when takes a condition: {WHEN_FORMS}")
            s["kind"], s["cond"] = "when", _cond(args, i)
        elif verb == "at":
            if len(args) != 1:
                raise SimError(f"line {i}: at takes 1 argument, got {len(args)}")
            s["kind"], s["at"] = "at", _time_word(args[0], i)
        elif verb in ACT_VERBS or verb in ON_SAYS:
            s["kind"], s["acts"] = "act", [_act_words(words, i)]
        else:
            raise SimError(f"line {i}: {verb}: {PLAN_FORM}")
        s["leaves"] = _cond_leaves(s["cond"]) if s["cond"] else []
        stack[-1]["items"].append(s)
        stmts.append(s)
    if len(stack) > 1:
        raise SimError(f"line {stack[-1]['line']}: the `{stack[-1]['kind']}` here is never closed")

    def number(b):
        for k, x in enumerate(b["items"], 1):
            x["path"], x["index"] = (f"{b['path']}.{k}" if b["path"] else f"{k}"), k - 1
            if x["type"] == "block":
                number(x)
    number(root)
    for s in stmts:
        if s["kind"] in ("when", "at") and not _held_by(s):
            raise SimError(
                f"line {s['line']}: `{s['text']}` is a wait, and nothing waits on it: every "
                "statement of a plan starts when the play does, and a wait holds only what comes "
                "after it in a [ ] block. Put what it holds after it in one: "
                f"[ {s['text']}, paste ... ]; where the play ends is an `end TIME` line")
    return {"from": head["from"], "end": head["end"], "root": root, "stmts": stmts}


def _held_by(node):
    """Whether something waits for ``node`` to be done: a later item of a ``[ ]`` block it is in,
    directly or through the blocks between."""
    p = node["parent"]
    while p is not None:
        if p["kind"] == "[" and node["index"] < len(p["items"]) - 1:
            return True
        node, p = p, p["parent"]
    return False


def _complete(node, done):
    """A statement is done when ``done(statement)``; a ``[ ]`` block when its last item is, a
    ``( )`` block when all its items are (an empty block at once)."""
    if node["type"] == "stmt":
        return done(node)
    items = node["items"]
    if node["kind"] == "[":
        return not items or _complete(items[-1], done)
    return all(_complete(x, done) for x in items)


def _opened(node, done):
    """Whether ``node`` has started: every item of a ``( )`` block starts with it, an item of a
    ``[ ]`` block once the item before it is done."""
    p = node["parent"]
    if p is None:
        return True
    if not _opened(p, done):
        return False
    return p["kind"] == "(" or node["index"] == 0 or _complete(p["items"][node["index"] - 1], done)


def _waits_on(node, done):
    """The first statement a node that has not started waits for: the line to name."""
    p = node["parent"]
    while p is not None:
        if p["kind"] == "[" and node["index"] > 0:
            prev = p["items"][node["index"] - 1]
            if not _complete(prev, done):
                return _first_undone(prev, done)
        node, p = p, p["parent"]
    return None


def _first_undone(node, done):
    if node["type"] == "stmt":
        return node
    for x in node["items"]:
        if not _complete(x, done):
            return _first_undone(x, done)
    return None


#: 5.6: the planner's speed when it starts (``game.speed``'s top): as fast as the machine allows
MAX_SPEED = 1000
#: 4.0.19: how often a play looks at the game while a statement waits on a condition (ticks)
WHEN_STEP = 600
_WHEN_TEST = re.compile(r"([a-z0-9][a-z0-9-]*)(<=|>=)(\d+)")
WHEN_FORMS = ("ghosts<=N, ITEM>=N, ITEM<=N, free:ITEM>=N, made:ITEM>=N, researched:TECH, "
              "total:ITEM>=N, cbots_active<=N (cbots, cbots_idle, lbots, lbots_active, "
              "lbots_idle), "
              "finished@X,Y>=N, time>=2h, built:NAME>=90%, stocked:NAME>=100%, fired:NAME or "
              "fired:NAME+10s "
              "(<, > too)")
#: 4.0.22: robot counts a test may read, over the force's logistic networks on the surface
BOTS = ("cbots", "cbots_active", "cbots_idle", "lbots", "lbots_active", "lbots_idle")
_ITEM = re.compile(r"[a-z0-9][a-z0-9-]*")
_NAME = re.compile(r"[A-Za-z0-9_.-]+")


def _num(word, where, pct=False):
    w = word[:-1] if pct and word.endswith("%") else word
    try:
        v = float(w)
    except ValueError:
        raise SimError(f"{where}{word}: a number" + (" (a percent may end in %)" if pct else ""))
    return int(v) if v == int(v) else v


def _test_word(w, i=None):
    """One test of a ``when`` or ``on`` line -> a tuple. 4.0.19's: ("ghosts", op, n), ("stock",
    item, op, n), ("made", item, op, n), ("tech", name). 4.0.22: ("total", item, op, n), ("bots",
    which, op, n), ("finished", (x, y), op, n), ("time", op, ticks), ("built", name, op, pct),
    ("stocked", name, op, pct), ("fired", name). Free stock: ("free", item, op, n). 5.0.21:
    ("fired", name, ticks), ``fired:NAME+10s``."""
    where = f"line {i}: " if i is not None else ""
    bad = SimError(f"{where}when {w}: a test is {WHEN_FORMS}")
    if w.startswith("researched:"):
        if len(w) == 11:
            raise bad
        return ("tech", w[11:])
    if w.startswith("fired:"):
        name, plus, dur = w[6:].partition("+")
        if not _NAME.fullmatch(name) or (plus and not dur):
            raise bad
        if not plus:
            return ("fired", name)
        # 5.0.21 (exp10): ``fired:X+10s``, X fired at least that much game time ago
        return ("fired", name, _ticks(dur, i, "+"))
    k = min([p for p in (w.find("<"), w.find(">")) if p > 0] or [-1])
    if k < 0:
        raise bad
    op = w[k:k + 2] if w[k + 1:k + 2] == "=" else w[k]
    left, right = w[:k], w[k + len(op):]
    if not right:
        raise bad
    if left == "ghosts":
        return ("ghosts", op, _num(right, where))
    if left == "time":
        return ("time", op, _ticks(right, i))
    if left in BOTS:
        return ("bots", left, op, _num(right, where))
    if left.startswith("finished@"):
        try:
            x, y = _xy(left[8:])
        except (SimError, ValueError):
            raise bad
        return ("finished", (x, y), op, _num(right, where))
    for kind in ("made", "total", "free", "built", "stocked"):
        if left.startswith(kind + ":"):
            name = left[len(kind) + 1:]
            if not (_ITEM if kind in ("made", "total", "free") else _NAME).fullmatch(name or "-"):
                raise bad
            return (kind, name, op, _num(right, where, kind in ("built", "stocked")))
    if _ITEM.fullmatch(left):
        return ("stock", left, op, _num(right, where))
    raise bad


def _cmp(n, op, v):
    return n <= v if op == "<=" else n >= v if op == ">=" else n < v if op == "<" else n > v


def _dict(state, key):
    got = state.get(key)
    return got if isinstance(got, dict) else {}


def _leaf(t, state, ctx=None):
    """One test against what the game read (``Sim.when_state``) -> (holds, in words). ``ctx``:
    {"tick": the game's tick, "fired": {trigger: times fired}}."""
    if t[0] == "cond":
        ok, said = _cond_eval(t[1], state, ctx or {})
        return ok, ", ".join(said)
    return _leaf_read(t, state, ctx)[:2]


def _leaf_read(t, state, ctx=None):
    """One test (not a ``cond``) -> (holds, in words, its value in short): the value is what a
    trigger that never fired reports for its last look (``2``, ``1: stock 5, owed 4``, ``true``).
    """
    ctx = ctx or {}
    kind = t[0]
    if kind == "ghosts":
        n = int(state.get("ghosts", 0))
        return _cmp(n, t[1], t[2]), f"ghosts {n}", f"{n}"
    if kind in ("stock", "made", "total"):
        n = _dict(state, kind).get(t[1], False)
        if n is False or n is None:                # 4.0.21: no such item (a count is never below 0)
            raise SimError(f"when {'' if kind == 'stock' else kind + ':'}{t[1]}{t[2]}{t[3]}: the "
                           f"game has no item {t[1]}")
        n = max(0, int(n))
        return _cmp(n, t[2], t[3]), f"{t[1]} {n}" + (" made a minute" if kind == "made" else
                                                      " made in all" if kind == "total" else ""), \
            f"{n}"
    if kind == "free":
        # free stock: the stock less what the surface's ghosts and item-request proxies still owe
        got = _dict(state, "free").get(t[1], False)
        if not isinstance(got, dict):
            raise SimError(f"when free:{t[1]}{t[2]}{t[3]}: the game has no item {t[1]}")
        stock, owed = max(0, int(got.get("stock", 0))), max(0, int(got.get("owed", 0)))
        n = stock if ctx.get("free_as_stock") else stock - owed   # as the plain test reads it
        return _cmp(n, t[2], t[3]), f"free:{t[1]} {n} (stock {stock}, owed {owed})", \
            f"{n}: stock {stock}, owed {owed}"
    if kind == "tech":
        got = _dict(state, "tech").get(t[1])
        if got is None:
            raise SimError(f"when researched:{t[1]}: the game has no technology {t[1]}")
        return bool(got), f"{t[1]} {'researched' if got else 'not researched'}", \
            "true" if got else "false"
    if kind == "bots":
        n = int(_dict(state, "bots").get(t[1], 0))
        return _cmp(n, t[2], t[3]), f"{t[1]} {n}", f"{n}"
    if kind == "finished":
        n = int(_dict(state, "finished").get(_xykey(t[1]), 0))
        return _cmp(n, t[2], t[3]), f"{_xykey(t[1])} finished {n}", f"{n}"
    if kind == "time":
        n = int(ctx.get("tick") if ctx.get("tick") is not None else state.get("tick", 0))
        return _cmp(n, t[1], t[2]), f"time {hm(n)}", hm(n)
    if kind in ("built", "stocked"):
        p = _dict(state, "places").get(t[1])
        if not p or not p.get("rows"):
            return False, f"{t[1]} not pasted", "not pasted"
        if kind == "built":
            pct = 100.0 * p.get("built", 0) / p["rows"]
            return _cmp(pct, t[2], t[3]), \
                f"{t[1]} {pct:.0f}% built ({p.get('built', 0)} of {p['rows']})", f"{pct:.0f}%"
        need = p.get("need", 0)
        pct = 100.0 if not need else 100.0 * p.get("have", 0) / need
        return _cmp(pct, t[2], t[3]), (f"{t[1]} {pct:.0f}% in stock ({p.get('have', 0)} of {need} "
                                       "items its ghosts need)"), f"{pct:.0f}%"
    if kind == "fired":
        n = int((ctx.get("fired") or {}).get(t[1], 0))
        if len(t) < 3:
            return n > 0, f"{t[1]} {'fired' if n else 'not fired'}", "true" if n else "false"
        # 5.0.21: ``fired:X+D`` holds once D of game time has passed since X first fired
        at = (ctx.get("first") or {}).get(t[1])
        if not n or at is None:
            return False, f"{t[1]} not fired", "not fired"
        now = int(ctx.get("tick") if ctx.get("tick") is not None else state.get("tick", 0))
        ago = max(0, now - int(at))
        return ago >= t[2], f"{t[1]} fired {_dur(ago)} ago", f"{_dur(ago)} ago"
    raise SimError(f"a test {t!r}")


def _dur(ticks):
    """A span of game time, short: ``10s``, ``1m``, ``1h5m30s``; ticks left over are named
    (``45t``), ``0s`` for none."""
    t = int(ticks)
    s, left = divmod(t, 60)
    got = "".join(f"{v}{u}" for v, u in ((s // 3600, "h"), (s // 60 % 60, "m"), (s % 60, "s"))
                  if v)
    return (got + (f"{left}t" if left else "")) or "0s"


def _when_reads(tests, state, ctx=None):
    """-> (every test holds, what the game reads for each of them, in words)."""
    ok, said = True, []
    for t in tests:
        got, words = _leaf(t, state, ctx)
        ok = ok and got
        said.append(words)
    return ok, ", ".join(said)


def _xykey(xy):
    return f"{xy[0]:g},{xy[1]:g}"


def _leaf_text(t):
    kind = t[0]
    if kind == "cond":
        return _cond_text(t[1])
    if kind == "ghosts":
        return f"ghosts{t[1]}{t[2]}"
    if kind == "stock":
        return f"{t[1]}{t[2]}{t[3]}"
    if kind in ("made", "total", "free"):
        return f"{kind}:{t[1]}{t[2]}{t[3]}"
    if kind in ("built", "stocked"):
        return f"{kind}:{t[1]}{t[2]}{t[3]}%"
    if kind == "bots":
        return f"{t[1]}{t[2]}{t[3]}"
    if kind == "finished":
        return f"finished@{_xykey(t[1])}{t[2]}{t[3]}"
    if kind == "time":
        return f"time{t[1]}{hm(t[2])}"
    if kind == "fired":
        return f"fired:{t[1]}" + (f"+{_dur(t[2])}" if len(t) > 2 else "")
    return f"researched:{t[1]}"


def _when_text(tests):
    return " ".join(_leaf_text(t) for t in tests)


# -- 4.0.22: `on NAME [repeat TIME] when COND do ACTION [; ACTION]`, a trigger -------------------------
#: what a trigger may do: anything that acts on the game now, nothing that moves time; 5.0.21:
#: ``stop "REASON"`` ends the play there, ``warn "TEXT"`` prints a marked line and plays on
ON_ACTS = ("place", "paste", "remove", "decon", "game", "save", "speed", "stop", "warn")
#: 5.0.21: the trigger actions that only a trigger has (no playback line of their own)
ON_SAYS = ("stop", "warn")


def _say_words(part):
    """``stop "boot not built"`` / ``warn TEXT`` -> (verb, [the text, its quotes taken off])."""
    verb, _sp, text = part.partition(" ")
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        text = text[1:-1].strip()
    return verb, [text]


def _cond(words, i=None):
    """``a and (b or not c)`` (``&``, ``|``, ``!`` too) -> an expression: ("leaf", test),
    ("not", e), ("and", [e ...]) or ("or", [e ...]); a line of tests with no word between them
    reads as ``and``."""
    where = f"line {i}: " if i is not None else ""
    toks = []
    for w in words:
        while w.startswith("(") or w.startswith("!"):
            toks.append("(" if w[0] == "(" else "not")
            w = w[1:]
        tail = []
        while w.endswith(")"):
            tail.append(")")
            w = w[:-1]
        if w:
            toks.append({"&": "and", "|": "or", "!": "not"}.get(w, w))
        toks += tail
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def take():
        pos[0] += 1
        return toks[pos[0] - 1]

    def expr():
        parts = [term()]
        while peek() == "or":
            take()
            parts.append(term())
        return parts[0] if len(parts) == 1 else ("or", parts)

    def term():
        parts = [factor()]
        while peek() not in (None, "or", ")"):
            if peek() == "and":
                take()
            parts.append(factor())
        return parts[0] if len(parts) == 1 else ("and", parts)

    def factor():
        w = peek()
        if w is None:
            raise SimError(f"{where}a condition ends too soon: {' '.join(words)}")
        take()
        if w == "not":
            return ("not", factor())
        if w == "(":
            e = expr()
            if peek() != ")":
                raise SimError(f"{where}a `(` with no `)`: {' '.join(words)}")
            take()
            return e
        if w in ("and", "or", ")"):
            raise SimError(f"{where}`{w}` where a test goes: {' '.join(words)}")
        return ("leaf", _test_word(w, i))
    e = expr()
    if peek() is not None:
        raise SimError(f"{where}`{peek()}` after the condition's end: {' '.join(words)}")
    return e


def _cond_leaves(e):
    if e[0] == "leaf":
        return [e[1]]
    if e[0] == "not":
        return _cond_leaves(e[1])
    return [t for p in e[1] for t in _cond_leaves(p)]


def _cond_eval(e, state, ctx=None):
    """-> (holds, [each test's read in words]); every test is read, for the line."""
    ok, said, _node = _cond_trace(e, state, ctx)
    return ok, said


def _cond_trace(e, state, ctx=None):
    """``_cond_eval`` that also keeps the look: -> (holds, [words], node), a node being
    ("leaf", holds, test, value), ("not", holds, node) or ("and" | "or", holds, [node ...]).
    The node is what a trigger keeps of its last look (``_cond_why``): no more is read."""
    if e[0] == "leaf":
        if e[1][0] == "cond":
            return _cond_trace(e[1][1], state, ctx)
        ok, said, val = _leaf_read(e[1], state, ctx)
        return ok, [said], ("leaf", ok, e[1], val)
    if e[0] == "not":
        ok, said, node = _cond_trace(e[1], state, ctx)
        return not ok, said, ("not", not ok, node)
    got = [_cond_trace(p, state, ctx) for p in e[1]]
    oks = [g[0] for g in got]
    ok = all(oks) if e[0] == "and" else any(oks)
    return ok, [s for g in got for s in g[1]], (e[0], ok, [g[2] for g in got])


def _node_text(node, top=False):
    """A node of a look in words, each test with its value: ``assembling-machine-1>=3 (2)``.
    A false ``and`` or ``or`` shows the parts that made it false, a true one the parts that made
    it true; ``not X`` shows X as it read."""
    kind, ok = node[0], node[1]
    if kind == "leaf":
        return f"{_leaf_text(node[2])} ({node[3]})"
    if kind == "not":
        return "not " + _node_text(node[2])
    parts = [p for p in node[2] if p[1] == ok] or node[2]
    s = f" {kind} ".join(_node_text(p) for p in parts)
    return s if top or len(parts) == 1 else f"({s})"


def _cond_why(node):
    """A look that read false -> ([the parts that made it false], [the parts that held]): for
    an ``and`` at the top, its false parts and its true ones; else the whole as one part."""
    if node[0] == "and":
        return ([_node_text(p) for p in node[2] if not p[1]],
                [_node_text(p) for p in node[2] if p[1]])
    return [_node_text(node, top=True)], []


def _cond_text(e, top=True):
    if e[0] == "leaf":
        return _leaf_text(e[1])
    if e[0] == "not":
        return "not " + _cond_text(e[1], False)
    s = f" {e[0]} ".join(_cond_text(p, False) for p in e[1])
    return s if top else f"({s})"


def _on_words(words, i):
    """The words of an ``on`` line -> [name, repeat ticks or None, condition, [(verb, args)]]."""
    where = f"line {i}: "
    form = "on NAME [repeat TIME] when CONDITION do ACTION [; ACTION]"
    if len(words) < 4 or not _NAME.fullmatch(words[0]):
        raise SimError(f"{where}{form}")
    name, rest, rep = words[0], words[1:], None
    if rest[0] == "repeat":
        if len(rest) < 2:
            raise SimError(f"{where}{form}")
        rep = _ticks(rest[1][1:] if rest[1].startswith("+") else rest[1], i)
        if rep <= 0:
            raise SimError(f"{where}repeat takes a time above 0")
        rest = rest[2:]
    if not rest or rest[0] != "when" or "do" not in rest:
        raise SimError(f"{where}{form}")
    k = rest.index("do")
    cond = _cond(rest[1:k], i)
    acts = []
    for part in " ".join(rest[k + 1:]).split(";"):
        part = part.strip()
        if not part:
            continue
        if part.split()[0] in ON_SAYS:
            verb, args = _say_words(part)
            if verb == "warn" and not args[0]:
                raise SimError(f'{where}on {name}: warn takes its text: warn "TEXT"')
            acts.append((verb, args))
            continue
        verb = part.split()[0]
        if verb not in ON_ACTS:
            raise SimError(f"{where}on {name}: a trigger's action is one of {', '.join(ON_ACTS)}, "
                           f"not {verb} (a wait is a statement of its own, in a [ ] block)")
        try:
            acts.append(_act_words(part.split(), i))
        except SimError as exc:
            raise SimError(f"{where}on {name}: {str(exc).replace(f'line {i}: ', '')}") from None
    if not acts:
        raise SimError(f"{where}on {name}: do takes an action")
    return [name, rep, cond, acts]


#: 4.0.13: a time with its units, ``1h5m``, ``3m20s``, ``90s``, ``1.5m`` (60 ticks a second)
_UNITS = re.compile(r"(?:(\d+(?:\.\d+)?)h)?(?:(\d+(?:\.\d+)?)m)?(?:(\d+(?:\.\d+)?)s)?")
TIME_FORMS = "ticks (12000, +600) or a time with units (3m20s, +3m, 1h5m, 90s)"


def _ticks(word, i=None, sign=""):
    """A time in a playback line, or given to ``run`` / ``until`` -> ticks. 4.0.13: ``12000`` is
    ticks, and a time carries its units: ``3m20s``, ``1h5m``, ``90s``, ``1.5m`` (game time, 60
    ticks a second). A colon time (``3:20``) has two readings, 3 h 20 min and 3 min 20 s, so it is
    refused with both of them in ticks; up to 4.0.12 it read as H:MM. ``sign`` is the ``+`` the
    word had, for the message."""
    where = f"line {i}: " if i is not None else ""
    w = word.strip().lower()
    if ":" in w:
        parts = w.split(":")
        if len(parts) == 2 and all(p.isdigit() for p in parts):
            a, b = int(parts[0]), int(parts[1])
            hm_t, ms_t = (a * 60 + b) * 3600, (a * 60 + b) * 60
            raise SimError(
                f"{where}{sign}{word} has two readings: {a} h {b} min of game time (tick "
                f"{hm_t}, write {sign}{a}h{b}m) or {a} min {b} s (tick {ms_t}, write "
                f"{sign}{a}m{b}s); a colon time is not read, write {TIME_FORMS}")
        raise SimError(f"{where}{sign}{word}: a colon time is not read; write {TIME_FORMS}")
    if w.isdigit():
        return int(w)
    m = _UNITS.fullmatch(w)
    if w and m and any(m.groups()):
        h, mi, s = (float(g) if g else 0.0 for g in m.groups())
        return int(round((h * 3600 + mi * 60 + s) * 60))
    raise SimError(f"{where}a time is {TIME_FORMS}, got {sign}{word!r}")


def ticks_of(word):
    """``run`` / ``until`` / a script's ``at`` word -> ("+" or "=", ticks)."""
    if word.startswith("+"):
        return "+", _ticks(word[1:], sign="+")
    return "=", _ticks(word)


#: game commands that only read the game (or, for a measure, read it twice): `fk sim GAME game
#: CMD` runs these while a play is running too; `lua` as well, with a line saying so
GAME_READS = ("tech", "recipes", "stock", "stats", "look", "robots", "chart", "capital",
              "material", "alerts", "chat", "poll", "measure", "wait", "sense", "status",
              "placements", "diff", "hand", "walk", "inspect")   # walk, inspect: exp10 (12-06)
#: game commands that take no GAME_DIR
_NO_GAME_DIR = ("say",)


def game_reads(args):
    """Whether game command ``args`` only reads the game: a ``GAME_READS`` command, ``research``
    with no technology named (what can be researched now), and ``lab`` / ``alone`` with
    ``--measure`` or ``--list``."""
    args = list(args)
    if not args:
        return False
    if args[0] in GAME_READS:
        return True
    if args[0] == "research":
        rest = list(args[1:])
        for flag in ("--packs",):                   # exp10: an option's value is no tech
            if flag in rest and rest.index(flag) + 1 < len(rest):
                del rest[rest.index(flag) + 1]
        return not [w for w in rest if not w.startswith("--")]
    if args[0] in ("lab", "alone"):
        return "--measure" in args or "--list" in args
    if args[0] == "spider":                         # 4.0.39: the spider's reads
        return len(args) > 1 and args[1] in ("list", "state", "pods")
    return False


def player_file(path, game, caller=None):
    """The one rule for a player's relative ``--file`` (a play's ``game lua --file``, ``fk sim game
    lua --file``): read from the game folder, else from the folder the player stands in
    (``caller``, else ``FK_CALLER_DIR``, else here). -> an absolute path."""
    if os.path.isabs(path):
        return path
    caller = caller or os.environ.get("FK_CALLER_DIR") or os.getcwd()
    here = os.path.join(game or os.getcwd(), path)
    there = os.path.join(caller, path)
    return os.path.abspath(here if os.path.exists(here) or not os.path.exists(there) else there)


def game_argv(sim, args, cwd=None):
    """(argv after ``python -m fkcore``, the folder it runs in) of game command ``args`` on the
    planner: the game folder put in after the command's name, and a relative ``--file`` read as a
    play script's ``game lua --file`` reads it, from the game folder; one that is not there and is
    in ``cwd`` (where the caller stands) is read from there."""
    args = list(args)
    if not args:
        raise SimError("fk sim GAME game CMD ARGS...: any game command on the planner (lab, "
                       "alone, standin, measure, lua, tech, research, recipes, stock, look, "
                       "request, robots, stats, ...)")
    game = _game_dir(sim)
    if "--file" in args[:-1]:
        k = args.index("--file") + 1
        args[k] = player_file(args[k], game, cwd)
    if args[0] == "hand":
        # fk hand GAME check FILE: the file as the caller names it, from where the caller stands
        for k in range(1, len(args)):
            if args[k - 1] in ("check", "--to", "--bp", "--literal") and not os.path.isabs(args[k]) \
                    and not args[k].startswith("--"):
                args[k] = os.path.abspath(os.path.join(cwd or os.getcwd(), args[k]))
    if args[0] in _NO_GAME_DIR:
        return args, game
    return [args[0], "."] + args[1:], game


def _game_env(sim):
    env = dict(os.environ, FK_LINK="on", **sim.env())
    env["PYTHONPATH"] = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return env


def game_command(sim, args):
    """An fkcore game command (``research NAME``, ``lua --file F``) run on the planner, as
    ``fk sim game`` runs it. -> what it printed, its lines as it wrote them (research's one line a
    tech it refused), the first after ``game CMD:`` and the rest indented under it."""
    import sys
    argv, game = game_argv(sim, args, cwd=_game_dir(sim))
    r = subprocess.run([sys.executable, "-m", "fkcore"] + argv,
                       cwd=game, env=_game_env(sim), capture_output=True, creationflags=_NO_WINDOW,
                       text=True, encoding="utf-8", errors="replace")
    lines = [ln.strip() for ln in (r.stdout + r.stderr).splitlines() if ln.strip()] or [""]
    return f"game {args[0]}: {lines[0]}" + "".join(f"\n  {ln}" for ln in lines[1:])


def stock_for_design(sim):
    """5.0.1 (exp10): what the planner holds, for the builds of its game folder, when the folder
    has no read yet: ``avail --save`` (out/avail.json: what the network can build, which
    ``--hand any`` and ``--pole any`` choose from) and ``material --stock --live``
    (out/stock.json). Without them a sim folder's build chose fast inserters the kit had too few
    of. A read that is there is kept (the player may have taken it later on purpose).
    -> report lines."""
    game = _game_dir(sim)
    if game is None:
        return []
    out = os.path.join(game, "out")
    said = []
    for name, args in (("avail.json", ["avail", "--save"]),
                       ("stock.json", ["material", "--stock", "--live"])):
        if os.path.exists(os.path.join(out, name)):
            said.append(f"sim: out/{name} kept (its read stands; fk sim game game "
                        f"{' '.join(args)} reads it again)")
        else:
            said.append(f"sim: out/{name} read from the planner for the builds here: "
                        + game_command(sim, args))
    return said


def game_run(sim, args, cwd=None):
    """``fk sim GAME game CMD ARGS...``: game command ``args`` on the planner, with the
    planner's link and the folder's game dir; what it prints goes where this process prints.
    -> its exit code. In explore mode a ``research``, ``lua`` or ``decon`` that ran goes into
    the episode's trajectory, as a play script's ``game`` line does."""
    import sys
    argv, game = game_argv(sim, args, cwd=cwd)
    if game is None:
        raise SimError("no game folder for a game command (the one fk sim was given, or game\\ "
                       "beside sim\\)")
    env = _game_env(sim)
    sys.stdout.flush()
    sys.stderr.flush()
    cmd = [sys.executable, "-m", "fkcore"] + argv
    try:
        # the handles named: with no window (Windows) a child is given none it is not handed
        code = subprocess.run(cmd, cwd=game, env=env, creationflags=_NO_WINDOW,
                              stdin=subprocess.DEVNULL, stdout=sys.stdout.fileno(),
                              stderr=sys.stderr.fileno()).returncode
    except (AttributeError, OSError, ValueError):    # a stdout that is no file (a test's buffer)
        r = subprocess.run(cmd, cwd=game, env=env, creationflags=_NO_WINDOW, capture_output=True,
                           stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
        sys.stdout.write(r.stdout)
        sys.stderr.write(r.stderr)
        code = r.returncode
    if code == 0 and args[0] in ("research", "lua", "decon") and not game_reads(args):
        sim.explore_game([argv[0]] + argv[2:])
    return code


# -- the minute line (3.8, from timeline\tools\tl.py) ---------------------------------------------
#: the items a minute line counts, in its order (made that minute, from the force's production
#: statistics); an item the game has no prototype of is left out
WATCH = ["iron-plate", "copper-plate", "copper-cable", "coal", "stone", "stone-furnace", "lab",
         "steel-plate", "stone-brick", "electronic-circuit", "advanced-circuit", "processing-unit",
         "plastic-bar", "sulfur", "battery", "iron-gear-wheel", "engine-unit",
         "electric-engine-unit", "flying-robot-frame", "low-density-structure",
         "automation-science-pack", "logistic-science-pack", "military-science-pack",
         "chemical-science-pack", "production-science-pack", "utility-science-pack",
         "space-science-pack", "transport-belt", "fast-transport-belt", "underground-belt",
         "splitter", "inserter", "fast-inserter", "assembling-machine-2", "assembling-machine-3",
         "electric-furnace", "medium-electric-pole", "big-electric-pole", "roboport",
         "construction-robot", "logistic-robot", "beacon", "speed-module", "productivity-module",
         "electric-mining-drill", "pipe", "rail", "rocket-part"]
#: the entities the probe counts standing (the .jsonl's ``built``)
BUILT = ["assembling-machine-1", "assembling-machine-2", "assembling-machine-3", "lab",
         "electric-mining-drill", "transport-belt", "roboport", "electric-furnace",
         "steel-furnace", "beacon", "oil-refinery", "chemical-plant", "rocket-silo"]
SHORT = {"automation-science-pack": "red", "logistic-science-pack": "green",
         "chemical-science-pack": "blue", "military-science-pack": "mil",
         "production-science-pack": "purple", "utility-science-pack": "yellow",
         "space-science-pack": "space", "electronic-circuit": "circ", "advanced-circuit": "rc",
         "processing-unit": "pu", "iron-plate": "fe", "copper-plate": "cu", "steel-plate": "steel",
         "iron-gear-wheel": "gear", "transport-belt": "belt", "assembling-machine-2": "asm2",
         "assembling-machine-3": "asm3", "electric-mining-drill": "drill",
         "medium-electric-pole": "mpole", "big-electric-pole": "bpole", "copper-cable": "cable",
         "stone-furnace": "sfurn"}


def _lua_list(xs):
    return "{" + ", ".join(f'"{x}"' for x in xs) + "}"


#: the probe: what the game did, read once a game minute
LUA_PROBE = """
local f, s = game.forces['%s'], game.get_surface('%s')
local st = f.get_item_production_statistics(s)
local made = {}
for _, n in pairs(%s) do if prototypes.item[n] then made[n] = st.get_input_count(n) end end
local stock, cb, cbt, lb, lbt = {}, 0, 0, 0, 0
for _, ln in pairs(f.logistic_networks[s.name] or {}) do
  cb = cb + ln.available_construction_robots; cbt = cbt + ln.all_construction_robots
  lb = lb + ln.available_logistic_robots; lbt = lbt + ln.all_logistic_robots
  for _, it in pairs(ln.get_contents()) do stock[it.name] = (stock[it.name] or 0) + it.count end
end
local ghosts = s.count_entities_filtered{type = 'entity-ghost'}
local gh = {}
for _, g in pairs(s.find_entities_filtered{type = 'entity-ghost'}) do gh[g.ghost_name] = (gh[g.ghost_name] or 0) + 1 end
local built = {}
for _, n in pairs(%s) do if prototypes.entity[n] then built[n] = s.count_entities_filtered{name = n} end end
local cur = f.current_research
local done = 0
for _, t in pairs(f.technologies) do if t.researched then done = done + 1 end end
rcon.print(helpers.table_to_json{tick = game.tick, made = made, stock = stock, ghosts = ghosts,
  gh = gh, cbots = {cbt - cb, cbt}, lbots = {lbt - lb, lbt}, built = built, techs = done,
  research = cur and cur.name or '', progress = f.research_progress or 0})
""" % (FORCE, SURFACE, _lua_list(WATCH), _lua_list(BUILT))


def probe(sim):
    """The game as it stands this minute: {tick, made, stock, ghosts, gh, cbots, lbots, built,
    techs, research, progress} (an empty Lua table reads as {})."""
    p = json.loads(sim.lua(LUA_PROBE, timeout=60).strip())
    for k in ("made", "stock", "gh", "built"):
        if not isinstance(p.get(k), dict):
            p[k] = {}
    return p


def hm(tick):
    """Game time of a tick with its units (4.0.13; up to 4.0.12 a bare H:MM): ``8h42m``, and the
    seconds when there are any, ``0h03m20s`` (a part of a second is left to the tick beside it)."""
    s = int(tick) // 60
    return f"{s // 3600}h{s // 60 % 60:02d}m" + (f"{s % 60:02d}s" if s % 60 else "")


def minute_line(p, last):
    """One game minute: ``8h37m tick 1879200 made[fe=452 cu=138] ghosts=1(passive-provider-chest=1)
    cbots=0/50 lbots=0/50 research=low-density-structure 51% techs=51``. ``made`` is what the
    minute made since ``last`` (the probe a minute before)."""
    lm = (last or {}).get("made") or {}
    d = {k: int(p["made"].get(k, 0) - lm.get(k, 0)) for k in WATCH}
    made = " ".join(f"{SHORT.get(k, k)}={v}" for k, v in d.items() if v)
    gh = sorted(p["gh"].items(), key=lambda kv: -kv[1])[:5]
    cb, lb = p.get("cbots") or [0, 0], p.get("lbots") or [0, 0]
    return (f"{hm(p['tick'])} tick {int(p['tick'])} made[{made}] ghosts={p['ghosts']}"
            f"({' '.join(f'{SHORT.get(k, k)}={v}' for k, v in gh)}) "
            f"cbots={cb[0]}/{cb[1]} lbots={lb[0]}/{lb[1]} "
            f"research={p.get('research') or ''} {float(p.get('progress') or 0):.0%} "
            f"techs={p.get('techs', 0)}")


_MINUTE = re.compile(r"^(\d+h\d+m) tick (\d+) made\[([^\]]*)\] ghosts=(\d+)\(([^)]*)\) "
                     r"cbots=(\S+) lbots=(\S+) research=(.*?) ?(\d+%) techs=(\d+)\s*$")


def parse_minute(line):
    """exp10: a ``minute_line`` back into its parts -> {time, tick, made {k: n}, ghosts,
    gh {k: n} (the five most), cbots, lbots, research, progress, techs}, or None."""
    m = _MINUTE.match(line.strip())
    if not m:
        return None

    def kv(text):
        out = {}
        for w in text.split():
            k, _, v = w.partition("=")
            if v.lstrip("-").isdigit():
                out[k] = int(v)
        return out
    return {"time": m.group(1), "tick": int(m.group(2)), "made": kv(m.group(3)),
            "ghosts": int(m.group(4)), "gh": kv(m.group(5)), "cbots": m.group(6),
            "lbots": m.group(7), "research": m.group(8).strip() or "-",
            "progress": m.group(9), "techs": int(m.group(10))}


#: exp10: the fields ``fk sim read --table`` knows beside a made item's short name
TABLE_FIELDS = ("research", "ghosts", "ghosts:KIND", "cbots", "lbots", "techs", "ITEM")


def table_cell(rec, field):
    """One ``--table`` field of a parsed minute: research (name and %), ghosts (all),
    ghosts:KIND (of the five most, else -), cbots, lbots, techs, else what the minute made of
    that item (its short name as the line has it: red, green, circ, fe; 0 when none)."""
    if field == "research":
        return f"{rec['research']} {rec['progress']}"
    if field in ("ghosts", "cbots", "lbots", "techs"):
        return str(rec[field])
    if field.startswith("ghosts:"):
        k = field.split(":", 1)[1]
        k = SHORT.get(k, k)
        return str(rec["gh"][k]) if k in rec["gh"] else "-"
    return str(rec["made"].get(SHORT.get(field, field), 0))


def table_lines(fields, recs):
    """The ``--table`` header and one row a parsed minute, columns as wide as they need."""
    rows = [["time"] + list(fields)] + [[r["time"]] + [table_cell(r, f) for f in fields]
                                         for r in recs]
    w = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
    return ["  ".join(c.ljust(w[i]) for i, c in enumerate(row)).rstrip() for row in rows]


# -- checkpoints (3.8, from timeline\tools\tl.py) ------------------------------------------------
CHECKPOINT = "play-"


def _stmt_reads(s, base_dir, game_dir=None):
    """The files a statement's actions read: a paste's or place's file, a game command's
    --file."""
    return [p for verb, args in s["acts"] for p in _reads(verb, args, base_dir, game_dir)]


def _reads(verb, args, base_dir, game_dir=None):
    if verb in ("place", "paste"):
        p = args[0]
        return [p if os.path.isabs(p) else os.path.join(base_dir, p)]
    if verb == "game" and "--file" in args:
        k = args.index("--file")
        if k + 1 < len(args):
            p = args[k + 1]
            return [p if os.path.isabs(p) else os.path.join(game_dir or base_dir, p)]
    return []


def _file_sha(path):
    try:
        with open(path, "rb") as fh:
            return hashlib.sha1(fh.read()).hexdigest()
    except OSError:
        return "?"


def plan_key(plan, record, base_dir=".", game_dir=None):
    """12-12: a checkpoint's key, from the plan and the statements' state at its tick
    (``record``: {path: {"done", "fired", ...}}): the sha1 of the ``from`` line and of every
    statement that had started by then, its place, its words and, once it has acted, the content
    of the files it read. What had not started (a later stage, its files) and the end line are
    not in it, so a rerun keeps the checkpoints from before an edit there."""
    def done(s):
        return bool((record.get(s["path"]) or {}).get("done"))
    h = hashlib.sha1(f"from {plan['from'] or ''}".encode())
    for s in plan["stmts"]:
        if not _opened(s, done):
            continue
        h.update(f"\n{s['path']} {s['text']}".encode())
        if (record.get(s["path"]) or {}).get("fired"):
            for p in _stmt_reads(s, base_dir, game_dir):
                h.update(b"\0" + _file_sha(p).encode())
    return h.hexdigest()


def _lines_path(sim, name):
    return os.path.join(sim.saves, f"{name}.play.json")


def checkpoint(sim, name):
    """A checkpoint that can be resumed from: its save, its paste records and the lines the play
    printed up to it all there. -> {key, tick, start, state, lines, last, speed} or None."""
    if not (os.path.exists(sim.save_path(name)) and os.path.exists(sim.records_path(name))):
        return None
    try:
        with open(_lines_path(sim, name), encoding="utf-8") as fh:
            got = json.load(fh)
    except (OSError, ValueError):
        return None
    if not isinstance(got.get("lines"), list) or not isinstance(got.get("state"), dict):
        return None
    got["lines"] = [_relabel(ln) for ln in got["lines"]]
    return got


_OLD_MINUTE = re.compile(r"^(\d+):(\d\d) (made\[|probe: )")
_OLD_ACTION = re.compile(r"^\[(\s*\d+)\]\s+\d+:\d\d tick\s+(\d+)  ")


def _relabel(line):
    """A line a checkpoint kept from before 4.0.13 (a bare H:MM) in today's form, from its tick:
    a rerun prints the lines before its checkpoint as they read now."""
    m = _OLD_ACTION.match(line)
    if m:
        tick = int(m.group(2))
        return f"[{m.group(1)}] {hm(tick):>9} tick {tick:>8}  " + line[m.end():]
    m = _OLD_MINUTE.match(line)
    if m:
        tick = (int(m.group(1)) * 60 + int(m.group(2))) * 3600
        return f"{hm(tick)} tick {tick} " + line[m.start(3):]
    return line


def resume_point(sim, plan, base_dir=".", game_dir=None):
    """The newest checkpoint whose key the plan as it stands still gives, at a tick before the
    plan's end. -> (its name, its checkpoint) or None."""
    best = None
    try:
        names = [f[:-len(".play.json")] for f in os.listdir(sim.saves)
                 if f.startswith(CHECKPOINT) and f.endswith(".play.json")]
    except OSError:
        return None
    for name in names:
        cp = checkpoint(sim, name)
        if cp is None or cp.get("key") != plan_key(plan, cp["state"], base_dir, game_dir):
            continue
        end = plan_end_tick(plan, int(cp.get("start", 0)))
        if end is not None and int(cp.get("tick", 0)) > end:
            continue
        if best is None or int(cp["tick"]) > int(best[1]["tick"]):
            best = (name, cp)
    return best


FORCE_FILE = "force.json"


def _hands_to(sim, path, tick):
    """4.0.8 (Rory 11-14: "lets get hand size into this inserter thruput review"): a paste or a
    place of a build's layout (``<game>\\NAME.fkp`` with the build's ``out\\`` beside it) writes the
    force's hand sizes as the plan stands at that tick into ``<game>\\out\\force.json``, the file a
    build reads them from when it has no game link (``script.Build.force_now``). So the stage's next
    build counts its inserters at the stage's research, not at 1. -> a note for the play line
    ("" when the file is no build's layout, the read fails, or the sizes are as written)."""
    if not path.lower().endswith(".fkp"):
        return ""
    out = os.path.join(os.path.dirname(os.path.abspath(path)), "out")
    if not os.path.isdir(out):
        return ""
    try:
        hand, bulk = sim.hands()
    except (OSError, ValueError, TypeError, link.LinkError, SimError):
        return ""
    target = os.path.join(out, FORCE_FILE)
    try:
        with open(target, encoding="utf-8") as fh:
            was = json.load(fh)
    except (OSError, ValueError):
        was = {}
    if (was.get("hand"), was.get("bulk_hand")) == (hand, bulk):
        return ""
    tmp = target + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"force": FORCE, "hand": hand, "bulk_hand": bulk, "tick": tick,
                   "from": "fk sim play"}, fh)
        fh.write("\n")
    os.replace(tmp, target)
    return (f"; hands {hand}, bulk {bulk} at {hm(tick)} written to its build's out\\{FORCE_FILE} "
            "(its next build counts inserters at them)")


def _game_dir(sim):
    """The game folder a game command runs in and a play's `--file` reads from: the one the
    command was given (4.0.9: the timeline drives its sim as `fk sim design play`, and with no
    game\\ beside sim\\ `game research` ran nowhere and said `no .surface file in .`), else the
    sibling game\\; None when neither is a folder."""
    for g in (getattr(sim, "game", None), os.path.join(os.path.dirname(sim.root), "game")):
        if g and os.path.isdir(g):
            return g
    return None


class PlayStopped(SimError):
    """``fk sim stop`` asked a running play to end (``Sim.halt``); ``tick`` is where it stands."""

    def __init__(self, tick):
        super().__init__(f"stopped at tick {tick} ({hm(tick)})")
        self.tick = tick


class TriggerStop(PlayStopped):
    """5.0.21: a trigger's ``stop "REASON"`` ended the play: the game stands as ``fk sim stop``
    leaves it (paused at ``tick``, the planner up)."""

    def __init__(self, tick, name, reason, line=None):
        SimError.__init__(self, f"stopped by {name}" + (f": {reason}" if reason else "")
                          + f" at tick {tick} ({hm(tick)})")
        self.tick, self.name, self.reason, self.line = tick, name, reason, line


def _halt(sim):
    if getattr(sim, "halt", None) and sim.halt():
        raise PlayStopped(sim.tick())


# -- measured ticks per second (4.0.13), for a play's wall-time estimate ----------------------------
def _rates_path(sim):
    return os.path.join(sim.root, "rates.json")


def rates(sim):
    """{speed as text: {"tps": ticks a wall second, "ticks", "secs", "when"}}: the last stretch
    of at least a game minute each ``game.speed`` ran in a play, minute lines and probes
    included."""
    try:
        with open(_rates_path(sim), encoding="utf-8") as fh:
            got = json.load(fh)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def _speed_key(speed):
    return f"{float(speed):g}"


def record_rate(sim, speed, ticks, secs):
    if speed is None or ticks < 3600 or secs <= 0:
        return
    got = rates(sim)
    got[_speed_key(speed)] = {"tps": round(ticks / secs, 1), "ticks": int(ticks),
                              "secs": round(secs, 1), "when": time.strftime("%Y-%m-%dT%H:%M:%S")}
    try:
        _write_json(_rates_path(sim), got)
    except OSError:
        pass


def _write_json(path, data):
    """Write a small JSON file whole (a reader in another process sees the old one or the new
    one, never half)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    for k in range(20):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:               # Windows: a reader has it open this instant
            if k == 19:
                raise
            time.sleep(0.05)


def _read_json(path):
    for k in range(5):
        try:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
        except FileNotFoundError:
            return None
        except (PermissionError, ValueError):
            time.sleep(0.05)
        except OSError:
            return None
    return None


def gone_instances(keys, most=8):
    """The instances the own-record keys of rows a paste ordered out belong to, with counts, most
    first: ``coal1 40, fe1 36`` (a net's own carriers under the net's name). A key no paste wrote
    counts under itself."""
    import collections
    from . import placements as placemod
    got = collections.Counter()
    for k in keys:
        split = placemod.paste_key(k)
        row = split[2] if split else str(k)
        got[row.split("/")[0].lstrip("~") or row] += 1
    out = [f"{n} {c}" for n, c in got.most_common(most)]
    if len(got) > most:
        out.append(f"+{len(got) - most} more")
    return out


def plan_end_tick(plan, start):
    """The tick a plan's end line names, for a play that starts at ``start``; None with none."""
    if plan["end"] is None:
        return None
    kind, t = plan["end"]
    return start + t if kind == "+" else t


def end_line(sim, now, end, speed):
    """The line a play prints before it acts: where the plan ends, and the wall time its ticks
    take at the ticks per second measured at its speed (``rates``), or that none is measured
    yet."""
    if end is None:
        return ("play: no end line: the play ends once every statement is done (or on a stop), "
                f"from tick {now}")
    head = (f"play: the plan ends at tick {end} ({hm(end)}), {end - now} ticks "
            f"({hm(end - now)} of game time) from tick {now}")
    if end <= now:
        return head + "; no time to run"
    r = rates(sim).get(_speed_key(speed)) if speed is not None else None
    if not r or not r.get("tps"):
        return head + (f"; no wall-time estimate: no ticks per second measured yet at speed "
                       f"{'?' if speed is None else _speed_key(speed)} (a play measures one as "
                       "it runs)")
    return head + (f"; its ticks take about {_wall((end - now) / float(r['tps']))} of wall time "
                   "at the ticks per second measured before (loads and pastes besides)")


def _wall(secs):
    secs = int(round(secs))
    if secs < 120:
        return f"{secs} s"
    return f"{secs // 60} min {secs % 60:02d} s" if secs < 3600 else \
        f"{secs // 3600} h {secs // 60 % 60:02d} min"


def _keep_research(sim, say):
    """4.0.39: the research keeper at a play's game minute (``fkcore.research_keep``; off unless
    ``sim\\research-keep.json`` names technologies). A failed call is a line, never a stop."""
    from . import research_keep
    try:
        research_keep.each_minute(sim, say)
    except (OSError, ValueError, link.LinkError, SimError) as exc:
        say(f"research keeper: {exc}")


def _time(sim, now, target, last, say, probes, through=None):
    """Run the game from ``now`` to ``target`` a game minute at a time, a minute line at each
    minute's end. -> (the report, the tick it stands at, the last probe).

    4.0.20, ``through`` (a callable, for a server someone is watching): one run to ``target``
    that nothing stops on the way. The minute lines are read while it runs (a line's tick is the
    tick of its read, a few past the minute), and ``through(tick)`` is asked as it goes: true
    ends the run there (a statement would act)."""
    t0, extra, start = time.time(), [], now
    try:
        speed = sim.game_speed()
    except (OSError, ValueError, TypeError, link.LinkError, SimError):
        speed = None
    if through is not None and now < target:
        _halt(sim)
        box = {"last": last, "next": now - now % 3600 + 3600}

        def minute(at):
            if at < box["next"]:
                return
            while at >= box["next"]:
                box["next"] += 3600
            _keep_research(sim, say)
            try:
                p = probe(sim)
            except (OSError, ValueError, link.LinkError, SimError) as exc:
                say(f"{hm(at)} tick {at} probe: {exc}")
                return
            say(minute_line(p, box["last"]))
            if probes:
                probes(p)
            box["last"] = p

        def each(at):
            minute(at)
            return bool(through(at))
        now, _rep = sim.run_through(target - now, each)
        minute(now)                                # a run that ends on the minute
        record_rate(sim, speed, now - start, time.time() - t0)
        return (f"sim: ran {now - start} ticks to tick {now} in {time.time() - t0:.1f} s"
                if now != start else f"sim: at tick {now}"), now, box["last"]
    while now < target:
        _halt(sim)
        n = min(3600 - now % 3600, target - now)
        at, rep = sim.run(ticks=n)
        if not rep.startswith("sim: ran"):
            extra.append(rep)                      # explore mode's round lines
        if at != now + n:                          # explore mode ended the round or moved on
            now = at
            break
        now = at
        if now % 3600 == 0:
            _keep_research(sim, say)
            try:
                p = probe(sim)
            except (OSError, ValueError, link.LinkError, SimError) as exc:
                say(f"{hm(now)} tick {now} probe: {exc}")
                continue
            say(minute_line(p, last))
            if probes:
                probes(p)
            last = p
    record_rate(sim, speed, now - start, time.time() - t0)
    rep = (f"sim: ran {now - start} ticks to tick {now} in {time.time() - t0:.1f} s"
           if now != start else f"sim: at tick {now}")
    return "\n".join([rep] + extra), now, last


def unfired_record(a):
    """A statement that was never done -> {"name", "line", "tick", "failed", "held", "text"}:
    for one with a condition, its last look, the tests that made it false first, each with what
    the game read; ``text`` is the line the play ends with: ``sim: on head never fired; at
    1h00m it waited on: assembling-machine-1>=3 (2), free:fast-inserter>=4 (1: stock 5, owed 4);
    held: fired:burners (true)``, ``sim: line 4 never done: when ghosts<=0; at 1h00m it waited
    on: ghosts<=0 (7)``, ``sim: line 6 never done: paste b.fkp @0,0; it never started: it waits
    on line 5``. ``a``: "name" (None but for a trigger), "line", "text", "cond", "last" and
    "why" (said in place of a look)."""
    rec = {"name": a.get("name"), "line": a["line"], "tick": None, "failed": [], "held": []}
    head = (f"sim: on {a['name']} never fired; " if a.get("name") else
            f"sim: line {a['line']} never done: {a['text']}; ")
    last = a.get("last")
    if a.get("why"):
        rec["text"] = head + a["why"]
        return rec
    if not last:
        rec["text"] = head + (f"its condition was never read: {_cond_text(a['cond'])}"
                              if a.get("cond") else "it never acted")
        return rec
    tick, node = last
    failed, held = _cond_why(node)
    rec.update(tick=tick, failed=failed, held=held)
    rec["text"] = (head + f"at {hm(tick)} it waited on: {', '.join(failed)}"
                   + (f"; held: {', '.join(held)}" if held else ""))
    return rec


#: 12-12: a play saves a checkpoint after a look in which a statement was done or acted, at most
#: one this many ticks, and one at its end
CHECKPOINT_EVERY = 3600


def play(sim, text, cat, base_dir=".", fresh=False, say=None, probes=None, note_no_from=True,
         planned=None, smooth=None, unfired=None):
    """Play a plan on the planner (``plan_parse``). -> the lines it printed: one per action and
    per wait done, each with the game time (with its units) and the tick it acted on, and one per
    game minute while time runs (``minute_line``). ``say(line)`` gets each line as it comes,
    ``probes(dict)`` each minute's probe. Before the first look (after the ``from`` load or the
    resume) a line says where the plan ends (``end_line``). ``sim.halt`` (a callable), when set,
    is asked between actions and while time runs; true ends the play with ``PlayStopped``.

    12-12: one time driver. Every statement starts at the first look; the game is looked at
    every 10 game seconds (``WHEN_STEP``) while a started statement waits on a condition, and at
    each ``at`` time, and time runs straight on when nothing waits. At each look the statements
    that have started are read in the file's order until none more is done: what one look does
    (a trigger fired, a ``[ ]`` block's item done) opens and acts in that look. The play ends at
    its end line's time (with none, at the first look that finds every statement done), on a
    ``stop`` or on ``fk sim stop``.

    A plan that starts ``from SAVE`` saves a checkpoint (``play-<12 hex of plan_key>``) after a
    look in which something was done, at most one a game minute, and one at its end; a rerun
    loads the newest whose key still matches (``resume_point``), prints the lines that run
    printed up to it, and plays on from there. ``fresh``: from the top all the same.

    ``smooth`` (by default: a ``fresh`` play on a server started ``--spectate``): for a person
    watching, time runs on through the looks (read while it runs; the game stands at the tick a
    look found something to do, so a statement may act a few ticks later than on the planner),
    and no checkpoint is saved.

    However the play ends (its end, ``fk sim stop``, a ``stop``, an error), each statement that
    was never done gets a line (``unfired_record``); ``unfired(list)`` gets them as records (the
    runner keeps them in play.json). A ``stop "REASON"`` ends the play with ``TriggerStop`` in
    the look it acted in."""
    plan = plan_parse(text)
    stmts = plan["stmts"]
    lines, history = [], []
    if smooth is None:
        try:
            got_state = sim.state()
        except (OSError, ValueError):
            got_state = None
        smooth = bool(fresh and got_state and got_state.get("spectate"))

    def out(line, keep=True):
        lines.append(line)
        if keep:
            history.append(line)
        if say:
            say(line)
    game_dir = _game_dir(sim)
    cps = bool(plan["from"]) and not smooth
    if smooth:
        out("play: someone is watching (a spectate server, --fresh): time runs through the minutes "
            "and the looks, and no checkpoints are saved", False)
    elif not plan["from"] and note_no_from:
        out("play: no `from` line, so no checkpoints (it plays on the game as it stands)", False)
    st = {s["path"]: {"fired": 0, "done": False, "next": 0, "first_at": None, "opened_at": None,
                      "fired_at": None} for s in stmts}
    last, speed, start_tick, last_cp = None, None, None, None
    got = resume_point(sim, plan, base_dir, game_dir) if cps and not fresh else None
    if got:
        name, cp = got
        loaded = sim.load(name) if sim.state() else sim.start(name)
        out(f"play: resumed from the checkpoint {name} at tick {cp.get('tick')} "
            f"({hm(int(cp.get('tick') or 0))}): {loaded}", False)
        out("play: the lines up to it as they played before:", False)
        for line in cp["lines"]:
            out(line)
        last, start_tick, last_cp = cp.get("last"), int(cp.get("start", 0)), int(cp["tick"])
        for path, rec in cp["state"].items():
            if path in st and isinstance(rec, dict):
                st[path].update({k: rec[k] for k in st[path] if k in rec})
        if cp.get("speed") is not None:
            out(f"play: {sim.speed(cp['speed'])}, as it stood at the checkpoint", False)
            speed = cp["speed"]
    elif plan["from"]:
        _halt(sim)
        out(sim.load(plan["from"]) if sim.state() else sim.start(plan["from"]))
    now = sim.tick()
    if start_tick is None:
        start_tick = now
    end = plan_end_tick(plan, start_tick)
    if end is not None and end < now:
        raise SimError(f"the end line's tick {end} ({hm(end)}) is past: the game is at tick {now} "
                       f"({hm(now)})")
    if speed is None:
        first = [s for s in stmts if s["kind"] == "act" and s["acts"][0][0] == "speed"
                 and s["parent"] is plan["root"]]
        if first and not got:
            speed = first[0]["acts"][0][1][0]
        else:
            try:
                speed = sim.game_speed()
            except (OSError, ValueError, TypeError, link.LinkError, SimError):
                speed = None
    out(end_line(sim, now, end, speed), False)
    if planned:
        planned(now, end)

    def done(s):
        return st[s["path"]]["done"]

    def ctx(at):
        by = {s["name"]: st[s["path"]] for s in stmts if s["name"]}
        return {"tick": at, "fired": {n: v["fired"] for n, v in by.items()},
                "first": {n: v["first_at"] for n, v in by.items()}}

    def live(at, due=True):
        """The statements that have started and still look: not done, or a trigger that
        repeats (due: its next time has come)."""
        got_ = []
        for s in stmts:
            v = st[s["path"]]
            if (v["done"] and not s["repeat"]) or not _opened(s, done):
                continue
            if due and v["next"] > at:
                continue
            got_.append(s)
        return got_

    def read(ss):
        leaves = []
        for s in ss:
            for t in s["leaves"]:
                if t[0] not in ("fired", "time") and t not in leaves:
                    leaves.append(t)
        return (sim.when_state(leaves) if leaves else {}), set(leaves)

    def target_of(s):
        kind, t = s["at"]
        v = st[s["path"]]
        return t if kind == "=" else (v["opened_at"] if v["opened_at"] is not None else now) + t

    def waits(s, at, state, said):
        """Free stock: a trigger that would hold on the plain stock but waits on a ``free:``
        test says so once, with the figures, and which statements acted at this tick (they
        claimed the stock); it says it again only after it stopped waiting on ``free:``."""
        v = st[s["path"]]
        if not any(t[0] == "free" for t in s["leaves"]):
            return
        if not _cond_eval(s["cond"], state, dict(ctx(at), free_as_stock=True))[0]:
            v["free_wait"] = False
            return
        if v.get("free_wait"):
            return
        v["free_wait"] = True
        by = [b["name"] or f"line {b['line']}" for b in stmts
              if b is not s and st[b["path"]]["fired_at"] == at and b["acts"]]
        label = f"on {s['name']}" if s["name"] else f"line {s['line']}"
        out(f"[{s['line']:>3}] {hm(at):>9} tick {at:>8}  sim: {label} waits on free "
            f"stock: {_cond_text(s['cond'])}; {', '.join(said)}"
            + (f"; fired before it at this tick: {', '.join(by)}" if by else ""))

    def act_out(s, at):
        """``s``'s actions, now: each one's line."""
        set_speed = None
        for verb, args in s["acts"]:
            pre = f"[{s['line']:>3}] {hm(at):>9} tick {at:>8}  "
            label = s["name"] or f"line {s['line']}"
            if verb == "warn":
                out(f"{pre}sim: WARNING from {label}: {args[0]} (at {hm(at)})")
                continue
            if verb == "stop":
                out(f"{pre}sim: stopped by {label}" + (f": {args[0]}" if args[0] else "")
                    + f" (at {hm(at)})")
                raise TriggerStop(at, label, args[0], s["line"])
            _halt(sim)
            out(pre + act(verb, args, at))
            if verb == "speed":
                set_speed = args[0]
        return set_speed

    def act(verb, args, tick):
        """An action on the game now: -> what it did, in words."""
        if verb == "speed":
            return sim.speed(args[0])
        if verb in ("place", "paste"):
            path = args[0] if os.path.isabs(args[0]) else os.path.join(base_dir, args[0])
            got_ = (sim.place if verb == "place" else sim.paste)(
                path, args[1], cat, args[2] if len(args) > 2 else None,
                **({"over": True} if len(args) > 3 and args[3] else {}),
                **({"surface": args[4]} if len(args) > 4 and args[4] else {}),
                **({"settings_only": True} if len(args) > 5 and args[5] else {}),
                **({"keep_settings": True} if len(args) > 6 and args[6] else {}))
            return got_ + _hands_to(sim, path, tick)
        if verb == "remove":
            return sim.remove(args[0])
        if verb == "decon":
            return sim.decon(args[0])
        if verb == "game":
            got_ = game_command(sim, args)
            sim.explore_game(args)
            return got_
        return sim.save(args[0], records=True)

    def look(at):
        """One look at tick ``at``: the started statements in the file's order, again until none
        more is done. -> whether any was done or acted."""
        nonlocal speed
        changed_any, state, have, dirty = False, None, set(), False
        changed = True
        while changed:
            changed = False
            for s in live(at):
                v = st[s["path"]]
                if v["opened_at"] is None:
                    v["opened_at"] = at
                pre = f"[{s['line']:>3}] {hm(at):>9} tick {at:>8}  "
                if s["kind"] == "at":
                    target = target_of(s)
                    if at < target:
                        continue
                    v.update(done=True, fired=1, fired_at=at, first_at=at)
                    changed = changed_any = True
                    rel = s["at"][0] == "+"
                    out(pre + f"sim: {s['text']}: " + (
                        f"done, {hm(at - v['opened_at'])} after it started" if rel else
                        "done" if at == target else
                        f"done, the game {hm(at - target)} past it when it started"))
                    continue
                if s["cond"] is not None:
                    need = {t for t in s["leaves"] if t[0] not in ("fired", "time")}
                    # read again for leaves not read yet, and after an action in this look:
                    # what it placed is there for the statements after it (its ghosts, the
                    # stock they owe)
                    if state is None or not need <= have or (dirty and need):
                        state, have = read(live(at))
                        dirty = False
                    ok, said, node = _cond_trace(s["cond"], state, ctx(at))
                    v["last"] = (at, node)
                    if not ok:
                        waits(s, at, state, said)
                        continue
                    v["free_wait"] = False
                v["done"], v["fired_at"] = True, at
                v["fired"] += 1
                if v["first_at"] is None:
                    v["first_at"] = at
                if s["repeat"]:
                    v["next"] = at + s["repeat"]
                changed = changed_any = True
                if s["kind"] == "when":
                    out(pre + f"sim: when {_cond_text(s['cond'])}: holds, "
                        f"{hm(at - v['opened_at'])} after it started; {', '.join(said)}")
                    continue
                if s["kind"] == "on":
                    nth = f" (time {v['fired']})" if s["repeat"] else ""
                    out(pre + f"sim: on {s['name']} fires{nth}: {_cond_text(s['cond'])}; "
                        f"{', '.join(said)}")
                sp = act_out(s, at)
                if sp is not None:
                    speed = sp
                if any(verb not in ON_SAYS for verb, _a in s["acts"]):
                    dirty = True
        return changed_any

    def record():
        return {p: {k: v[k] for k in ("fired", "done", "next", "first_at", "opened_at",
                                      "fired_at")} for p, v in st.items()}

    def keep_cp(at, force=False):
        nonlocal last_cp
        if not cps or at == last_cp or \
                (not force and last_cp is not None and at - last_cp < CHECKPOINT_EVERY):
            return
        rec = record()
        key = plan_key(plan, rec, base_dir, game_dir)
        name = CHECKPOINT + key[:12]
        try:
            sim.save(name, records=True)
        except SimError as exc:
            out(f"play: no checkpoint at tick {at} ({exc})", False)
            return
        last_cp = at
        out(f"play: checkpoint {name} at tick {at} ({hm(at)})")
        _write_json(_lines_path(sim, name),
                    {"key": key, "tick": at, "start": start_tick, "speed": speed,
                     "lines": history, "last": last, "state": rec})

    def would_act(at):
        """For a smooth run: whether a look at ``at`` finds something to do."""
        ss = live(at)
        if not ss:
            return False
        if any(s["cond"] is None and s["kind"] != "at" for s in ss):
            return True
        if any(s["kind"] == "at" and at >= target_of(s) for s in ss):
            return True
        conds = [s for s in ss if s["cond"] is not None]
        state, _have = read(conds)
        return any(_cond_eval(s["cond"], state, ctx(at))[0] for s in conds)

    def the_end():
        never = [s for s in stmts if not st[s["path"]]["fired"]]
        out(f"play: statements at the end: {len(stmts) - len(never)} of {len(stmts)} done"
            + (f"; never done: {', '.join(s['name'] or 'line ' + str(s['line']) for s in never)}"
               if never else ""), False)
        recs = []
        for s in never:
            a = {"name": s["name"], "line": s["line"], "text": s["text"], "cond": s["cond"],
                 "last": st[s["path"]].get("last")}
            if not _opened(s, done):
                w = _waits_on(s, done)
                a["why"] = "it never started" + (f": it waits on line {w['line']}" if w else "")
            elif s["kind"] == "at":
                a["why"] = f"its time {hm(target_of(s))} did not come by the end"
            recs.append(unfired_record(a))
        for r in recs:
            out(r["text"], False)
        if unfired:
            unfired(recs)

    t0 = time.time()
    try:
        if last is None:
            try:
                last = probe(sim)
            except (OSError, ValueError, link.LinkError, SimError):
                last = None
        if not got and look(now):
            keep_cp(now)
        while end is None or now < end:
            _halt(sim)
            if end is None and all(v["done"] for v in st.values()):
                break
            ss = live(now, due=False)
            times = [target_of(s) for s in ss if s["kind"] == "at"]
            times += [st[s["path"]]["next"] for s in ss if st[s["path"]]["next"] > now]
            if any(s["cond"] is not None for s in ss):
                times.append(now + WHEN_STEP)
            times = [t for t in times if t > now]
            if end is None and not times:
                break                                  # nothing left that time can bring
            nxt = min(times + ([end] if end is not None else []))
            if smooth:
                seen = {"next": now + WHEN_STEP}

                def through(at, seen=seen):
                    if at < seen["next"]:
                        return False
                    seen["next"] = at + WHEN_STEP
                    return would_act(at)
                rep, at_, last = _time(sim, now, end if end is not None else
                                       max(nxt, now + 10 * 3600), last, out, probes,
                                       through=through)
            else:
                rep, at_, last = _time(sim, now, nxt, last, out, probes)
            for x in rep.split("\n")[1:]:              # explore mode's round lines
                out(x)
            if at_ <= now:                             # explore mode ended the round
                break
            now = at_
            if look(now):
                keep_cp(now)
        keep_cp(now, force=True)
        out(f"play: at the end, tick {now} ({hm(now)}): {now - start_tick} ticks from the start, "
            f"this play {time.time() - t0:.1f} s", False)
    finally:
        try:
            the_end()
        except Exception:                      # noqa: BLE001: the play's own end goes on
            pass
    return lines


# -- a play that runs on its own (4.0.13) -----------------------------------------------------------
#: how long `fk sim play`, `run`, `until` and `read` hold the caller by default (wall seconds)
WAIT_S = 30.0
#: a play whose tick has not moved for this long is said to be stalled (it is still running)
STALL_S = 60.0
#: a runner that has not written its pid this long after it was spawned never started
SPAWN_S = 30.0
LIVE = ("starting", "playing")


#: exp10: the line a play ends with for each trigger that never fired
_UNFIRED = re.compile(r"^sim: on \S+ never fired; ")


class Playback:
    """4.0.13: a play (``fk sim play``, ``run``, ``until``) runs in a runner process of its own
    beside the planner's server, so the command that starts it returns within ``WAIT_S`` with the
    lines so far. The runner plays the script as ``play`` does (the same lines, checkpoints and
    probes, into ``SCRIPT.log`` and ``SCRIPT.jsonl``) and keeps ``sim\\play.json`` up to date: the
    script, its pid, its tick and heartbeat, the tick the script ends at, and how it ended
    (done, stopped, failed). ``sim\\play.read`` is how far ``read`` has printed the log;
    ``sim\\play.stop`` asks the runner to end; ``sim\\play-runner.log`` is the runner's own
    output (a traceback when it dies). One play runs at a time: another is refused while it does.
    """

    def __init__(self, sim):
        self.sim = sim
        self.path = os.path.join(sim.root, "play.json")
        self.read_path = os.path.join(sim.root, "play.read")
        self.stop_path = os.path.join(sim.root, "play.stop")
        self.runner_log = os.path.join(sim.root, "play-runner.log")

    # -- the state file -------------------------------------------------------------------------
    def info(self):
        got = _read_json(self.path)
        return got if isinstance(got, dict) else None

    def write(self, info):
        _write_json(self.path, info)

    def health(self):
        """-> (word, info): none, starting, playing, done, stopped, failed, or dead (the record
        says it plays and its runner is gone, or it never started)."""
        info = self.info()
        if not info:
            return "none", None
        st = info.get("status")
        if st not in LIVE:
            return st or "failed", info
        pid = info.get("pid")
        if pid is None:
            if time.time() - float(info.get("spawned") or 0) > SPAWN_S:
                return "dead", info
            return "starting", info
        if _alive(pid):
            return st, info
        # 4.0.14: the runner writes its end (done, stopped, failed) and exits, and may do both
        # between the read above and the pid check (tasklist takes a fifth of a second): the
        # record read again says how it ended; only a record that still says it plays is dead
        again = self.info() or info
        if again.get("status") not in LIVE:
            return again.get("status") or "failed", again
        return "dead", again

    def running(self):
        word, info = self.health()
        return info if word in LIVE else None

    def refuse_if_running(self, what):
        info = self.running()
        if info:
            raise SimError(f"{what} waits: a play is running ({self.where(info)}); fk sim read "
                           "follows it, fk sim stop ends it")

    @staticmethod
    def where(info):
        name = os.path.basename(info.get("script") or "?")
        tick, end = info.get("tick"), info.get("end")
        at = f"at tick {tick} ({hm(tick)})" if tick is not None else "starting"
        return f"{name} {at}" + (f" of {end} ({hm(end)})" if end is not None else "")

    # -- the log ----------------------------------------------------------------------------------
    def _cursor(self, info):
        got = _read_json(self.read_path)
        if isinstance(got, dict) and got.get("log") == info.get("log") and \
                got.get("started") == info.get("spawned"):
            return int(got.get("offset") or 0)
        return int(info.get("log_start") or 0)

    def _set_cursor(self, info, offset):
        _write_json(self.read_path, {"log": info.get("log"), "started": info.get("spawned"),
                                     "offset": offset})

    @staticmethod
    def lines_from(log, offset):
        """The whole lines of ``log`` from byte ``offset`` on. -> (lines, the offset after)."""
        try:
            with open(log, "rb") as fh:
                fh.seek(offset)
                data = fh.read()
        except OSError:
            return [], offset
        end = data.rfind(b"\n")
        if end < 0:
            return [], offset
        text = data[:end + 1].decode("utf-8", errors="replace")
        return text.splitlines(), offset + end + 1

    def _runner_tail(self, n=6):
        try:
            with open(self.runner_log, encoding="utf-8", errors="replace") as fh:
                got = [ln.rstrip() for ln in fh.read().splitlines() if ln.strip()]
        except OSError:
            return []
        return got[-n:]

    # -- the status line --------------------------------------------------------------------------
    def status_line(self, word=None, info=None):
        if word is None:
            word, info = self.health()
        if word == "none":
            return "play: none has run in this planner"
        name = os.path.basename(info.get("script") or "?")
        tick = info.get("tick")
        at = f"tick {tick} ({hm(tick)})" if tick is not None else "its start"
        took = None
        if info.get("ended") and info.get("began"):
            took = float(info["ended"]) - float(info["began"])
        if word == "done":
            return f"play: finished {name} at {at}" + (f" in {_wall(took)}" if took else "")
        if word == "stopped":
            by = info.get("stop") if isinstance(info.get("stop"), dict) else {}
            if by.get("by") == "trigger":          # 5.0.21: a trigger's stop "REASON"
                why = (f"by trigger {by.get('trigger')}"
                       + (f" (line {by['line']})" if by.get("line") else "")
                       + (f": {by['reason']}" if by.get("reason") else ""))
            else:
                why = "(fk sim stop)"
            return f"play: stopped {name} at {at} {why}" + (
                "; the planner stays up, paused there (fk sim stop again stops it)"
                if self.sim.state() is not None else "")
        if word == "failed":
            return f"play: {name} FAILED at {at}: {info.get('error') or 'see ' + self.runner_log}"
        if word == "dead":
            beat = info.get("beat")
            ago = f", {time.time() - float(beat):.0f} s ago" if beat else ""
            tail = self._runner_tail()
            return (f"play: NOT RUNNING: the runner of {name} is gone (pid {info.get('pid')}), "
                    f"last at {at}{ago}; the last lines it wrote are in "
                    f"{os.path.basename(info.get('log') or '?')}"
                    + (f"; {self.runner_log} ends: " + " | ".join(tail) if tail else ""))
        end = info.get("end")
        of = f" of {end} ({hm(end)})" if end is not None else ""
        began = info.get("began") or info.get("spawned")
        so_far = f", {_wall(time.time() - float(began))} in" if began else ""
        stall = ""
        beat = info.get("beat")
        if word == "playing" and beat and time.time() - float(beat) > STALL_S:
            stall = f"; no tick has moved for {time.time() - float(beat):.0f} s"
        if self.sim.state() is None:
            stall += "; the planner's server is not running"
        if word == "starting":
            return (f"play: starting {name}{so_far}{stall}; fk sim read prints its lines, fk sim "
                    "stop ends it")
        return (f"play: still playing {name} at {at}{of}{so_far}{stall}; fk sim read prints the "
                "lines since, fk sim stop ends it")

    # -- following it -----------------------------------------------------------------------------
    def follow(self, out, wait=WAIT_S, to_end=False, every=False, proc=None, until=None,
               grep=None, stop=False, table=None, step=None):
        """Print (``out``) the lines of the play since the last read, while it runs, for ``wait``
        wall seconds at most (``to_end``: to its end), then its status line. ``every``: from its
        first line. -> the health word.

        exp10: ``until`` (a tick): hold until the play has reached it (or ended), ``wait`` still
        bounding it; ``grep`` (a compiled pattern): print only the lines it finds (the rest are
        read past all the same); ``stop``: end the play once it has reached ``until``. The
        player waited on a replay with shell loops over ``fk sim status`` (24 in one session).
        ``table`` (fields, ``table_cell``): the minute lines as one table, printed after the
        other lines (those ``grep`` keeps), a row every ``step`` ticks (default every minute);
        the player cut these series out of run.log with grep -oE 32 times."""
        info = self.info()
        if not info:
            out(self.status_line("none", None))
            return "none"
        cursor = int(info.get("log_start") or 0) if every else self._cursor(info)
        deadline = time.time() + max(0.0, float(wait))

        recs = []
        seen = [False]                     # the play's never-fired lines among those printed

        def show(lines):
            for ln in lines:
                if _UNFIRED.match(ln):
                    seen[0] = True
                if table:
                    rec = parse_minute(ln)
                    if rec is not None:
                        if not step or rec["tick"] % step == 0:
                            recs.append(rec)
                        continue
                    if grep is not None and grep.search(ln):
                        out(ln)
                    continue
                if grep is None or grep.search(ln):
                    out(ln)
        reached = False
        while True:
            word, info = self.health()
            if proc is not None and word == "starting" and proc.poll() is not None:
                info = dict(info, status="failed",
                            error=f"the runner exited ({proc.returncode}) before it began")
                self.write(info)
                word = "failed"
            lines, cursor = self.lines_from(info.get("log"), cursor)
            show(lines)
            self._set_cursor(info, cursor)
            if word not in LIVE:
                # exp10: an ended play's never-fired triggers (play.json "unfired"), again when
                # this read printed none of them (an earlier read went past them)
                if not seen[0]:
                    show([r.get("text", "") for r in info.get("unfired") or []
                          if isinstance(r, dict) and r.get("text")])
                break
            if until is not None and info.get("tick") is not None and int(info["tick"]) >= until:
                # the minute line of that tick may follow the heartbeat by a moment
                time.sleep(1.0)
                lines, cursor = self.lines_from(info.get("log"), cursor)
                show(lines)
                self._set_cursor(info, cursor)
                reached = True
                break
            if not to_end and time.time() >= deadline:
                break
            time.sleep(0.5)
        if table:
            for ln in table_lines(table, recs) if recs else ["table: no minute lines read"]:
                out(ln)
        if until is not None and not reached and word in LIVE:
            out(f"play: not yet at tick {until} ({hm(until)}) after {float(wait):.0f} s")
        if stop and reached and word in LIVE:
            self.stop(lambda ln: None)
            word, info = self.health()
        out(self.status_line(word, info))
        return word

    # -- starting and stopping --------------------------------------------------------------------
    def start(self, script, game, fresh=False, kind="play"):
        """Spawn the runner of ``script`` (an absolute path) for ``fk sim GAME``. -> its Popen."""
        import sys
        self.refuse_if_running("a play")
        stem = os.path.splitext(script)[0]
        log = stem + ".log"
        try:
            log_start = os.path.getsize(log)
        except OSError:
            log_start = 0
        try:
            os.remove(self.stop_path)
        except OSError:
            pass
        info = {"status": "starting", "kind": kind, "script": script, "log": log,
                "jsonl": stem + ".jsonl", "log_start": log_start, "fresh": bool(fresh),
                "spawned": time.time(), "pid": None, "tick": None, "end": None}
        self.write(info)
        self._set_cursor(info, log_start)
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        env = dict(os.environ)
        env["PYTHONPATH"] = here + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        args = [sys.executable, "-m", "fkcore", "sim", os.path.abspath(game), "_runner", script,
                kind] + (["--fresh"] if fresh else [])
        # no console window, apart from the caller's console and its Ctrl+C, as the server; on
        # POSIX its own session at the planner's niceness (5.0.11)
        kw = _spawn_kw()
        with open(self.runner_log, "w", encoding="utf-8") as rl:
            return subprocess.Popen(args, stdout=rl, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL, cwd=os.getcwd(), env=env, **kw)

    def stop(self, out, wait=20.0):
        """End the running play: asked first (it ends between two polls of the game, the ticks
        still to run dropped), killed if it has not ended within ``wait`` s. -> False when no play
        was running."""
        info = self.running()
        if not info:
            return False
        with open(self.stop_path, "w", encoding="utf-8") as fh:
            fh.write(time.strftime("%Y-%m-%dT%H:%M:%S"))
        t0 = time.time()
        while self.health()[0] in LIVE and time.time() - t0 < wait:
            time.sleep(0.25)
        if self.health()[0] in LIVE:
            pid = (self.info() or {}).get("pid")
            if pid:
                _kill(pid)
            tick = None
            try:
                tick = int(self.sim.lua("game.ticks_to_run = 0 rcon.print(game.tick)").strip())
            except (OSError, ValueError, link.LinkError, SimError):
                pass
            info = dict(self.info() or {}, status="stopped", ended=time.time(),
                        error=f"killed after {wait:.0f} s", stop={"by": "fk sim stop"})
            if tick is not None:
                info["tick"] = tick
            self.write(info)
        self.follow(out, wait=0)
        return True


def _kill(pid):
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(int(pid))], capture_output=True,
                       creationflags=_NO_WINDOW)
    else:
        try:
            os.kill(int(pid), 9)
        except OSError:
            pass


def run_detached(sim, script, cat, kind="play", fresh=False):
    """The runner's side (``fk sim GAME _runner SCRIPT KIND``, which ``Playback.start`` spawns):
    the script played as ``play`` plays it, its lines into SCRIPT.log, its probes into
    SCRIPT.jsonl, its progress into ``sim\\play.json``. -> the exit code."""
    pb = Playback(sim)
    info = pb.info() or {}
    info.update(pid=os.getpid(), status="playing", began=time.time(), beat=time.time())
    pb.write(info)
    last_write = [0.0]

    def keep(force=False):
        if force or time.time() - last_write[0] > 1.0:
            pb.write(info)
            last_write[0] = time.time()

    def beat(tick):
        info["tick"], info["beat"] = int(tick), time.time()
        keep()

    def planned(start, end):
        info["start_tick"], info["end"], info["tick"] = start, end, start
        keep(True)

    sim.halt = lambda: os.path.exists(pb.stop_path)
    sim.beat = beat
    stem = os.path.splitext(script)[0]
    code = 0
    with open(stem + ".log", "a", encoding="utf-8") as logf, \
            open(stem + ".jsonl", "a", encoding="utf-8") as jf:
        def say(line):
            logf.write(line + "\n")
            logf.flush()
            m = re.match(r"^\[\s*\d+\]\s+\S+ tick\s+(\d+)|^\S+ tick (\d+) ", line)
            if m:                              # never back: an `at` line names its start tick
                info["tick"] = max(int(m.group(1) or m.group(2)), info.get("tick") or 0)
            info["beat"] = time.time()
            keep()

        def probes(p):
            jf.write(json.dumps(p) + "\n")
            jf.flush()
        say(f"== {os.path.basename(script)} {time.strftime('%Y-%m-%d %H:%M')}"
            + (" --fresh" if fresh else ""))
        try:
            with open(script, encoding="utf-8") as fh:
                text = fh.read()
            play(sim, text, cat, os.path.dirname(script), fresh=fresh, say=say, probes=probes,
                 note_no_from=kind == "play", planned=planned,
                 unfired=lambda recs: info.__setitem__("unfired", recs))
            try:
                info["tick"] = sim.tick()
            except (OSError, ValueError, link.LinkError, SimError):
                pass
            info["status"] = "done"
        except TriggerStop as exc:
            # 5.0.21: a trigger's stop: the game stands as fk sim stop leaves it, paused there
            info["status"], info["tick"] = "stopped", exc.tick
            info["stop"] = {"by": "trigger", "trigger": exc.name, "line": exc.line,
                            "reason": exc.reason, "tick": exc.tick}
            say(f"play: stopped at tick {exc.tick} ({hm(exc.tick)}) by trigger {exc.name}"
                + (f": {exc.reason}" if exc.reason else ""))
        except PlayStopped as exc:
            info["status"], info["tick"] = "stopped", exc.tick
            info["stop"] = {"by": "fk sim stop", "tick": exc.tick}
            say(f"play: stopped at tick {exc.tick} ({hm(exc.tick)}) by fk sim stop")
        except (SimError, OSError, ValueError, link.LinkError) as exc:
            info["status"], info["error"] = "failed", str(exc)
            say(f"play: FAILED: {exc}")
            code = 2
        except BaseException as exc:          # noqa: BLE001: the record never says it plays on
            import traceback
            traceback.print_exc()
            info["status"], info["error"] = "failed", f"{type(exc).__name__}: {exc}"
            say(f"play: FAILED: {type(exc).__name__}: {exc}")
            code = 2
        finally:
            info["ended"] = time.time()
            if info.get("status") in LIVE:
                info["status"] = "failed"
            pb.write(info)
            try:
                os.remove(pb.stop_path)
            except OSError:
                pass
    return code
