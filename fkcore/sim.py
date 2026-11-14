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
    stop | status
    kickoff [NAME]      the run's kickoff setup on a bare map, saved as NAME (default start)
    save NAME | load NAME | saves
    speed X             ticks run X times as fast (game.speed)
    run N | until T     move the game on N ticks, or to tick T
    place FILE @X,Y     a blueprint (.txt, .json {"bp": ...}) or a laid-out design (.fkp) built at
                        once and free: no robots, no items; the modules it asks for put in
    paste FILE @X,Y     the same as ghosts, for the game's robots to build
    remove X0,Y0,X1,Y1  everything there gone at once (not characters, not resources)
    decon X0,Y0,X1,Y1   everything there ordered out (the robots take it up)
    play SCRIPT [--fresh]
                        a playback: those actions in order, each at its tick (``play_lines``), a
                        line a game minute while time runs, a checkpoint at every at/run line
                        (3.8: a rerun plays on from the newest one that still matches)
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

__all__ = ["SimError", "Sim", "play_lines", "play", "play_keys", "minute_line", "EXE"]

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


def _free_port(kind=socket.SOCK_STREAM):
    with socket.socket(socket.AF_INET, kind) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


#: Windows: the helper commands (tasklist, taskkill, a game command) open no console window. Run
#: from a windowless process (pythonw, a watcher), each one used to flash a window on the screen.
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _alive(pid):
    if not pid:
        return False
    if os.name == "nt":
        out = subprocess.run(["tasklist", "/FI", f"PID eq {int(pid)}", "/NH"],
                             capture_output=True, text=True, creationflags=_NO_WINDOW).stdout
        return str(int(pid)) in out
    try:
        os.kill(int(pid), 0)
        return True
    except OSError:
        return False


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
        if not name:
            # 3.4: a replica runs the shared save's built-in mods (sim\mods.json, written by
            # fk replica from the gateway's hello): a headless server's own default turns every
            # bundled one on, and a save loaded under other mods is migrated to them
            try:
                with open(os.path.join(self.root, "mods.json"), encoding="utf-8") as fh:
                    on = set(json.load(fh)["mods"])
            except (OSError, ValueError, KeyError, TypeError):
                return []
            os.makedirs(mods_dir)
            with open(os.path.join(mods_dir, "mod-list.json"), "w", encoding="utf-8") as fh:
                json.dump({"mods": [{"name": n, "enabled": n == "base" or n in on}
                                    for n in BUILT_IN + BUNDLED_21]}, fh)
            return [f"mods: {', '.join(sorted(on | {'base'}))}"]
        with open(_pack.path("catalog.json"), encoding="utf-8") as fh:
            want = [m.rsplit(" ", 1) for m in json.load(fh).get("mods") or ()]
        src = os.environ.get("FK_SIM_MODS") or _pack.facts().get("mods_dir")
        os.makedirs(mods_dir)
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
        flags = 0
        if os.name == "nt":
            flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        proc = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, creationflags=flags)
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
                # a save keeps its speed; one being watched starts at real time
                got = self.lua("local was = game.tick_paused game.tick_paused = true "
                               + ("game.speed = 1 " if spectate else "")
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

    def env(self):
        """The link settings that point any fkcore game command at the planner."""
        st = self.state()
        if st is None:
            raise SimError("the planner is not running (fk sim start)")
        return {"FK_RCON_HOST": "127.0.0.1", "FK_RCON_PORT": str(st["rcon_port"]),
                "FK_RCON_PW_FILE": self.pw_file,
                "FK_SCRIPT_OUTPUT": os.path.join(self.write, "script-output")}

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
        reads off the live game, ``flow._save_hands``)."""
        a, b = (int(float(x)) for x in self.lua(
            f"local f = game.forces['{FORCE}'] rcon.print(f.inserter_stack_size_bonus .. ' ' .. "
            "f.bulk_inserter_capacity_bonus)").split())
        return 1 + a, 1 + b

    def speed(self, x):
        x = float(x)
        if not 0.01 <= x <= 1000:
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

    def _run(self, now, n, wait_s=None):
        speed = float(self.lua("rcon.print(game.speed)").strip() or 1)
        budget = wait_s if wait_s is not None else max(30.0, n / 60.0 / max(speed, 0.01) * 3 + 30)
        self.lua(f"game.tick_paused = true game.ticks_to_run = {n} rcon.print('ok')")
        t0 = time.time()
        while time.time() - t0 < budget:
            left = int(self.lua("rcon.print(game.ticks_to_run)").strip() or 0)
            if left == 0:
                at = self.tick()
                return at, f"sim: ran {n} ticks to tick {at} in {time.time() - t0:.1f} s"
            time.sleep(0.2 if left < 600 else 1.0)
        raise SimError(f"the game did not run {n} ticks within {budget:.0f} s")

    # -- building -----------------------------------------------------------------------------------
    def _rows(self, path, cat):
        from . import fkp
        if path.endswith(".fkp"):
            return codec.rows_of(fkp.load(path))
        with open(path, encoding="utf-8") as fh:
            text = fh.read().strip()
        if path.endswith(".json"):
            text = json.loads(text)["bp"]
        rows, _wires = codec.read_blueprint(text)
        return rows

    def _built(self, path, at, cat, free, name=None):
        """3.7.1: a sim paste runs on the toolkit's paste engine (``apply.paste_at``, as ``fk
        paste`` does): what stands is diffed, identical rows are kept, other tiers upgraded,
        settings written in place, turned things re-laid, and the rows an earlier paste of the
        same placement had that this file drops are ordered out. A placement is named by
        ``name`` (``as NAME`` in a playback line), else by the file's stem, so pasting the next
        stage of one design under one name moves what stands to it. A row with something else on
        its tiles (the kit, another placement) is held, as in the game, and never silently: each
        one is a MISMATCH line under the paste's line (3.9.3). The sim reports what the paste did
        in the game, not checks of the build."""
        from . import apply as applymod, own as ownmod, placements as placemod
        rows = [dict(r, x=float(r["x"]) + at[0], y=float(r["y"]) + at[1])
                for r in self._rows(path, cat)]
        if not rows:
            raise SimError(f"{path}: no entities in it")
        x0, y0, x1, y1 = applymod.scope_area(rows, cat, margin=0)
        area = (x0 - 1, y0 - 1, x1 + 1, y1 + 1)
        stem = name or re.sub(r"\.(fkp|json|bp|txt)$", "", os.path.basename(path), flags=re.I)
        pid = re.sub(r"[^A-Za-z0-9_.-]+", "-", stem).strip("-") or "paste"
        # paste_surface keys a row by its src without the first part: keep the whole src (a
        # layout's keys, `lk1/m0`), so rows stay apart and one design's rows keep their keys from
        # one stage's file to the next
        for k, row in enumerate(rows):
            row["src"] = f"{pid}/{row.get('src') or row['name'] + str(k)}"
        recs = placemod.load(self.root, SURFACE)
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
            return self._engine(path, at, cat, free, rows, area, stem, pid, recs, others)
        finally:
            link.OUT_DIR = out_dir

    def _engine(self, path, at, cat, free, rows, area, stem, pid, recs, others):
        from . import apply as applymod, own as ownmod, placements as placemod
        with self.rcon() as r:
            r.lua(link.lua_generate_area(SURFACE, FORCE, area))
            r.lua(f"game.forces['{FORCE}'].chart(game.get_surface('{SURFACE}'), "
                  f"{{{{{area[0]}, {area[1]}}}, {{{area[2]}, {area[3]}}}}}) rcon.print('ok')")
            own = ownmod.load(self.root, SURFACE) or {}
            rep, own = applymod.paste_at(r, SURFACE, pid, rows, cat, area, free=free, force=FORCE,
                                         own=own, placements=others,
                                         label=f"fk sim {'place' if free else 'paste'} {pid}",
                                         tag="sim-paste")
            ghosts = None
            if free:
                ghosts = r.lua(f"rcon.print(game.get_surface('{SURFACE}').count_entities_filtered"
                               f"{{area = {{{{{area[0]}, {area[1]}}}, {{{area[2]}, {area[3]}}}}}, "
                               "type = 'entity-ghost'})").strip()
        ownmod.save(self.root, SURFACE, own)
        placemod.put_all(self.root, SURFACE, [placemod.Record(
            pid, SURFACE, stem, None, placemod.rows_key(rows, at), [at[0], at[1]], 0, list(area),
            rep.tick, f"fk sim {'place' if free else 'paste'} {path}", "paste", path, len(rows))])
        return self._said(pid, len(rows), rep, free, ghosts)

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
            bits.append(f"{rep.decon} ordered out")
        if rep.refused:
            bits.append(f"{len(rep.refused)} held by what stands there")
        if free and ghosts not in (None, "", "0"):
            bits.append(f"{ghosts} ghosts left")
        line = (f"sim: {'place' if free else 'paste'} {pid}: {n} rows, " + ", ".join(bits)
                + (f" (tick {rep.tick})" if rep.tick is not None else ""))
        # 3.9.3: a held row is never silent: one MISMATCH line each, what stands there and whose
        held = [f"  MISMATCH {m.local()} ({m.name} at {m.x:g},{m.y:g}): {m.old} stands there, "
                f"{m.owner}; held, not pasted" for m in rep.refused[:12]]
        if len(rep.refused) > 12:
            held.append(f"  ... and {len(rep.refused) - 12} more MISMATCH rows")
        return "\n".join([line] + held)

    def place(self, path, at, cat, name=None):
        self._fair("place")
        return self._built(path, at, cat, True, name)

    def paste(self, path, at, cat, name=None):
        got = self._built(path, at, cat, False, name)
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


def _lua_clear_marked(area):
    """Remove at once what a paste ordered out of its way (a free build has no robots)."""
    x0, y0, x1, y1 = area
    return f"""
local s = game.get_surface('{SURFACE}')
local n = 0
for _, e in pairs(s.find_entities_filtered{{area = {{{{{x0}, {y0}}}, {{{x1}, {y1}}}}}, to_be_deconstructed = true}}) do
  if e.valid and e.type ~= 'character' then e.destroy() n = n + 1 end
end
rcon.print(n)
"""


def _lua_tiles(area):
    """Lay the tile ghosts a paste left (the landfill the game puts under a blueprint on water)."""
    x0, y0, x1, y1 = area
    return f"""
local s = game.get_surface('{SURFACE}')
local tiles = {{}}
for _, g in pairs(s.find_entities_filtered{{area = {{{{{x0}, {y0}}}, {{{x1}, {y1}}}}}, type = 'tile-ghost'}}) do
  tiles[#tiles + 1] = {{name = g.ghost_name, position = g.position}}
  g.destroy()
end
if #tiles > 0 then s.set_tiles(tiles) end
rcon.print(#tiles)
"""


def _lua_fill(area):
    """Put into their slots the items the pasted machines ask for (their modules): a free build."""
    x0, y0, x1, y1 = area
    return f"""
local s = game.get_surface('{SURFACE}')
local n = 0
for _, p in pairs(s.find_entities_filtered{{area = {{{{{x0}, {y0}}}, {{{x1}, {y1}}}}}, name = 'item-request-proxy'}}) do
  local t = p.proxy_target
  if t and t.valid then
    for _, plan in pairs(p.insert_plan or {{}}) do
      for _, at in pairs((plan.items and plan.items.in_inventory) or {{}}) do
        local inv = t.get_inventory(at.inventory)
        local slot = inv and inv[at.stack + 1]
        if slot and slot.set_stack{{name = plan.id.name, count = at.count or 1,
                                   quality = plan.id.quality or 'normal'}} then
          n = n + (at.count or 1)
        end
      end
    end
    p.destroy()
  end
end
rcon.print(n)
"""


# -- playback -----------------------------------------------------------------------------------------
def _xy(word):
    if not word.startswith("@"):
        raise SimError(f"a position is @X,Y, got {word!r}")
    x, y = word[1:].split(",")
    return float(x), float(y)


def _area(word):
    v = [float(p) for p in word.split(",")]
    if len(v) != 4 or v[2] <= v[0] or v[3] <= v[1]:
        raise SimError(f"an area is X0,Y0,X1,Y1, got {word!r}")
    return tuple(v)


def play_lines(text):
    """A playback script -> [(line number, verb, args)]. One action a line, in order; ``#``
    starts a comment:

        from start          the save state it plays from (first, once; else the game as it stands)
        speed 100           ticks 100 times as fast
        at 3600             move on to tick 3600 (``at +600``: 600 ticks on)
        at 8:42   at +3m    3.8: game time H:MM (tick 1879200), or 3 game minutes on
        run 600   run 3m    600 ticks on, or 3 game minutes
        place mine.fkp @0,0   paste mine.fkp @0,0   remove X0,Y0,X1,Y1   decon X0,Y0,X1,Y1
        paste base-s3.fkp @0,0 as base   the paste engine's placement name (3.7.1): the next
                            stage of one design pasted under the same name keeps what stands,
                            upgrades and rewrites in place, and orders out what it drops
        save after-mine     a save state, as the game stands
        game research automation    any fkcore game command, on the planner (2.0.64)
    """
    out = []
    verbs = {"from": 1, "speed": 1, "at": 1, "run": 1, "place": 2, "paste": 2, "remove": 1,
             "decon": 1, "save": 1, "game": None}
    for i, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        words = line.split()                 # a Windows path keeps its backslashes
        verb, args = words[0], words[1:]
        if verb not in verbs:
            raise SimError(f"line {i}: {verb}: a playback line is one of {', '.join(verbs)}")
        if verbs[verb] is None:
            if not args:
                raise SimError(f"line {i}: game COMMAND ARGS ... (research NAME, lua --file F)")
        elif verb in ("place", "paste") and len(args) == 4 and args[2] == "as":
            args = args[:2] + [args[3]]
        elif len(args) != verbs[verb]:
            raise SimError(f"line {i}: {verb} takes {verbs[verb]} argument"
                           f"{'s' if verbs[verb] > 1 else ''}"
                           + (" (FILE @X,Y [as NAME])" if verb in ("place", "paste") else "")
                           + f", got {len(args)}")
        if verb == "from" and out:
            raise SimError(f"line {i}: from goes first")
        if verb in ("place", "paste"):
            args = [args[0], _xy(args[1])] + args[2:]
        elif verb in ("remove", "decon"):
            args = [_area(args[0])]
        elif verb == "at":
            a = args[0]
            args = [("+", _ticks(a[1:], i)) if a.startswith("+") else ("=", _ticks(a, i))]
        elif verb in ("run",):
            args = [_ticks(args[0], i)]
        out.append((i, verb, args))
    return out


def _ticks(word, i=None):
    """3.8: a time in a playback line -> ticks. ``3600`` is ticks, ``8:42`` game time H:MM (a
    tick, for ``at``), ``3m`` or ``1.5m`` game minutes (for ``at +3m`` and ``run 3m``)."""
    where = f"line {i}: " if i is not None else ""
    try:
        if ":" in word:
            h, m = word.split(":")
            if not (h.isdigit() and m.isdigit() and len(m) == 2 and int(m) < 60):
                raise ValueError(word)
            return (int(h) * 60 + int(m)) * 3600
        if word.lower().endswith("m"):
            return int(round(float(word[:-1]) * 3600))
        return int(word)
    except ValueError:
        raise SimError(f"{where}a time is ticks (3600), game time H:MM (8:42) or minutes (3m), "
                       f"got {word!r}") from None


def game_command(sim, args):
    """An fkcore game command (``research NAME``, ``lua --file F``) run on the planner, as
    ``fk sim game`` runs it. -> what it printed, on one line."""
    import sys
    game = _game_dir(sim)
    env = dict(os.environ, FK_LINK="on", **sim.env())
    env["PYTHONPATH"] = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    r = subprocess.run([sys.executable, "-m", "fkcore", args[0], "."] + list(args[1:]),
                       cwd=game, env=env, capture_output=True, creationflags=_NO_WINDOW,
                       text=True, encoding="utf-8", errors="replace")
    out = " ".join((r.stdout + r.stderr).split())
    return f"game {args[0]}: {out[:200]}"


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
    """Game time H:MM of a tick."""
    m = int(tick) // 3600
    return f"{m // 60}:{m % 60:02d}"


def minute_line(p, last):
    """One game minute: ``8:37 made[fe=452 cu=138] ghosts=1(passive-provider-chest=1) cbots=0/50
    lbots=0/50 research=low-density-structure 51% techs=51``. ``made`` is what the minute made
    since ``last`` (the probe a minute before)."""
    lm = (last or {}).get("made") or {}
    d = {k: int(p["made"].get(k, 0) - lm.get(k, 0)) for k in WATCH}
    made = " ".join(f"{SHORT.get(k, k)}={v}" for k, v in d.items() if v)
    gh = sorted(p["gh"].items(), key=lambda kv: -kv[1])[:5]
    cb, lb = p.get("cbots") or [0, 0], p.get("lbots") or [0, 0]
    return (f"{hm(p['tick'])} made[{made}] ghosts={p['ghosts']}"
            f"({' '.join(f'{SHORT.get(k, k)}={v}' for k, v in gh)}) "
            f"cbots={cb[0]}/{cb[1]} lbots={lb[0]}/{lb[1]} "
            f"research={p.get('research') or ''} {float(p.get('progress') or 0):.0%} "
            f"techs={p.get('techs', 0)}")


# -- checkpoints (3.8, from timeline\tools\tl.py) ------------------------------------------------
CHECKPOINT = "play-"


def _norm(raw):
    """A playback line as its key reads it: no comment, one space between words."""
    return " ".join(raw.split("#", 1)[0].split())


def _reads(verb, args, base_dir, game_dir=None):
    """The files a playback line reads: a paste's or place's file, a game command's --file."""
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


def play_keys(text, base_dir=".", game_dir=None):
    """{line number: checkpoint name} for every ``at`` and ``run`` line: ``play-`` and 12 hex of
    the sha1 of the script up to and including that line (comments and spacing aside) and of the
    content of every file a line up to it reads, so an edited line or an edited stage file makes
    the checkpoints from it on stale and keeps those before it."""
    raw = text.splitlines()
    h = hashlib.sha1()
    keys = {}
    for i, verb, args in play_lines(text):
        h.update(_norm(raw[i - 1]).encode())
        for p in _reads(verb, args, base_dir, game_dir):
            h.update(b"\0" + _file_sha(p).encode())
        h.update(b"\n")
        if verb in ("at", "run"):
            keys[i] = CHECKPOINT + h.copy().hexdigest()[:12]
    return keys


def _lines_path(sim, name):
    return os.path.join(sim.saves, f"{name}.play.json")


def checkpoint(sim, name):
    """A checkpoint that can be resumed from: its save, its paste records and the lines the play
    printed up to it all there. -> {line, tick, lines, last} or None."""
    if not (os.path.exists(sim.save_path(name)) and os.path.exists(sim.records_path(name))):
        return None
    try:
        with open(_lines_path(sim, name), encoding="utf-8") as fh:
            got = json.load(fh)
    except (OSError, ValueError):
        return None
    return got if isinstance(got.get("lines"), list) else None


def resume_point(sim, steps, keys):
    """The newest ``at``/``run`` line whose checkpoint still matches. -> (step index, its
    checkpoint name, its checkpoint) or None."""
    for k in range(len(steps) - 1, 0, -1):
        name = keys.get(steps[k][0])
        if name:
            cp = checkpoint(sim, name)
            if cp is not None:
                return k, name, cp
    return None


FORCE_FILE = "force.json"


def _hands_to(sim, path, tick):
    """4.0.8 (Rory 11-14: "lets get hand size into this inserter thruput review"): a paste or a
    place of a build's layout (``<game>\\NAME.fkp`` with the build's ``out\\`` beside it) writes the
    force's hand sizes as the plan stands at that tick into ``<game>\\out\\force.json``, the file a
    build reads them from when it has no game link (``flow._force_hands``). So the stage's next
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


def _time(sim, now, target, last, say, probes):
    """Run the game from ``now`` to ``target`` a game minute at a time, a minute line at each
    minute's end. -> (the report, the tick it stands at, the last probe)."""
    t0, extra, start = time.time(), [], now
    while now < target:
        n = min(3600 - now % 3600, target - now)
        at, rep = sim.run(ticks=n)
        if not rep.startswith("sim: ran"):
            extra.append(rep)                      # explore mode's round lines
        if at != now + n:                          # explore mode ended the round or moved on
            now = at
            break
        now = at
        if now % 3600 == 0:
            try:
                p = probe(sim)
            except (OSError, ValueError, link.LinkError, SimError) as exc:
                say(f"{hm(now)} probe: {exc}")
                continue
            say(minute_line(p, last))
            if probes:
                probes(p)
            last = p
    rep = (f"sim: ran {now - start} ticks to tick {now} in {time.time() - t0:.1f} s"
           if now != start else f"sim: at tick {now}")
    return "\n".join([rep] + extra), now, last


def play(sim, text, cat, base_dir=".", fresh=False, say=None, probes=None):
    """Play a script on the planner (``play_lines``). -> the lines it printed: one per action,
    each with the game time and tick it acted on, and one per game minute while time runs
    (``minute_line``). ``say(line)`` gets each line as it comes, ``probes(dict)`` each minute's
    probe.

    3.8: a script that starts ``from SAVE`` leaves a checkpoint at every ``at`` and ``run`` line
    (``play_keys``: save state ``play-<12 hex>`` with the paste records beside it, and the lines so
    far), and a rerun loads the newest checkpoint whose key still matches, prints the lines that
    run printed up to it, and plays on from there. ``fresh``: from the top all the same. The play
    adds nothing to a file and judges nothing: its lines are what the game did."""
    steps = play_lines(text)
    lines, history = [], []

    def out(line, keep=True):
        lines.append(line)
        if keep:
            history.append(line)
        if say:
            say(line)
    keys = play_keys(text, base_dir, _game_dir(sim)) if steps and steps[0][1] == "from" else {}
    if not keys and any(v in ("at", "run") for _i, v, _a in steps) and \
            not (steps and steps[0][1] == "from"):
        out("play: no `from` line, so no checkpoints (it plays on the game as it stands)", False)
    first, last = 0, None
    got = resume_point(sim, steps, keys) if keys and not fresh else None
    if got:
        k, name, cp = got
        i = steps[k][0]
        loaded = sim.load(name) if sim.state() else sim.start(name)
        out(f"play: resumed from line {i}'s checkpoint {name} (tick {cp.get('tick')}): {loaded}",
            False)
        out(f"play: lines 1-{i} as they played before:", False)
        for line in cp["lines"]:
            out(line)
        last = cp.get("last")
        speeds = [a[0] for _i, v, a in steps[:k + 1] if v == "speed"]
        if speeds:
            out(f"play: {sim.speed(speeds[-1])}, as line "
                f"{[ii for ii, v, _a in steps[:k + 1] if v == 'speed'][-1]} set it", False)
        first = k + 1
    for i, verb, args in steps[first:]:
        if verb == "from":
            out(sim.load(args[0]) if sim.state() else sim.start(args[0]))
            continue
        tick = sim.tick()
        if verb == "speed":
            got = sim.speed(args[0])
        elif verb in ("at", "run"):
            if verb == "at":
                kind, t = args[0]
                target = tick + t if kind == "+" else t
            else:
                target = tick + args[0]
            if target < tick:
                raise SimError(f"line {i}: tick {target} ({hm(target)}) is past: the game is at "
                               f"{tick} ({hm(tick)})")
            if last is None:
                try:
                    last = probe(sim)
                except (OSError, ValueError, link.LinkError, SimError):
                    last = None
            got, now, last = _time(sim, tick, target, last, out, probes)
            if i in keys:
                try:
                    sim.save(keys[i], records=True)
                    got += f"; checkpoint {keys[i]}"
                except SimError as exc:
                    got += f"; no checkpoint ({exc})"
                    keys.pop(i)
        elif verb in ("place", "paste"):
            path = args[0] if os.path.isabs(args[0]) else os.path.join(base_dir, args[0])
            got = (sim.place if verb == "place" else sim.paste)(
                path, args[1], cat, args[2] if len(args) > 2 else None)
            got += _hands_to(sim, path, tick)
        elif verb == "remove":
            got = sim.remove(args[0])
        elif verb == "decon":
            got = sim.decon(args[0])
        elif verb == "game":
            got = game_command(sim, args)
            sim.explore_game(args)
        else:
            got = sim.save(args[0], records=True)
        out(f"[{i:>3}] {hm(tick):>6} tick {tick:>8}  {got}")
        if verb in ("at", "run") and i in keys:
            tmp = _lines_path(sim, keys[i]) + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump({"line": i, "tick": now, "lines": history, "last": last}, fh)
            os.replace(tmp, _lines_path(sim, keys[i]))
    return lines
