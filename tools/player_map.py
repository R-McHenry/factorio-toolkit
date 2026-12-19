"""Make the library's player map: ``fk/library/kit/player-map.zip`` (K10).

    python tools/player_map.py [--out FILE] [--factorio EXE] [--work DIR]

A headless game whose force has no player charts nothing, and only a game client that joins
makes a player. This makes the one map a fresh start is made from: ``fk-fresh``'s bare nauvis
(the library's map-gen settings) with one player of force ``player`` on it, offline, a
spectator with no character. A kickoff gives that map any seed (``fk.planner.game.remake``), so
this runs once for a game version, not once for a map.

How: a planner is begun fresh with no player and stopped at ``bare``; a private headless server
loads a copy of ``bare``, paused and at normal speed; a copy of the same game executable, with
``steam_appid.txt`` beside it so that Steam does not start the installed game in its place,
starts hidden, is moved off every screen, and joins once with ``--mp-connect``; the new player
is made a spectator and its character destroyed; the client is stopped and the server saves.
It needs Windows, a desktop, and Steam running and signed in. The player's name is the Steam
account's.

A map loads in the game version that made it and in later ones: run this again only when a
kickoff says the map does not load, or when the ``fk-fresh`` scenario or the library's map-gen
settings change.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from fk.game import link, server as srv        # noqa: E402
from fk.planner import game as pgame           # noqa: E402

NO_WINDOW = 0x08000000
STEAM_APP = "427520"


def park(pid: int) -> bool:
    """Move the game window of process ``pid`` off every screen, behind everything, without
    focus. True once a window was found."""
    import ctypes.wintypes as wt
    u = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def each(h, _):
        p = wt.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(p))
        cls = ctypes.create_unicode_buffer(64)
        u.GetClassNameW(h, cls, 64)
        if p.value == pid and cls.value == "SDL_app":
            found.append(h)
        return True

    u.EnumWindows(each, 0)
    for h in found:
        # bottom of the z-order, at x 20000; not resized, not activated
        u.SetWindowPos(h, 1, 20000, 0, 0, 0, 0x1 | 0x10)
        u.ShowWindow(h, 4)
    return bool(found)


def client_copy(exe: str, work: str) -> str:
    """A copy of the game's executable that Steam leaves alone: the exe, its Steam library and
    a ``steam_appid.txt`` in a folder of their own. -> the copy's path."""
    there = os.path.join(work, "client", "bin", "x64")
    os.makedirs(there, exist_ok=True)
    shutil.copy2(exe, there)
    dll = os.path.join(os.path.dirname(exe), "steam_api64.dll")
    if os.path.exists(dll):
        shutil.copy2(dll, there)
    with open(os.path.join(there, "steam_appid.txt"), "w", encoding="ascii") as f:
        f.write(STEAM_APP)
    return os.path.join(there, os.path.basename(exe))


def config(folder: str, exe: str, extra: str = "") -> tuple:
    """A config and write-data folder for one game process. -> (config path, write dir)."""
    write = os.path.join(folder, "write")
    os.makedirs(os.path.join(write, "saves"), exist_ok=True)
    os.makedirs(os.path.join(write, "mods"), exist_ok=True)
    data = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(exe))), "data")
    path = os.path.join(folder, "config.ini")
    with open(path, "w", encoding="utf-8") as f:
        f.write("[path]\nread-data=" + data.replace("\\", "/") + "\nwrite-data="
                + write.replace("\\", "/") + "\n" + extra)
    with open(os.path.join(write, "mods", "mod-list.json"), "w", encoding="utf-8") as f:
        json.dump({"mods": [{"name": m, "enabled": True} for m in pgame.BUILT_IN]}, f)
    return path, write


def main(argv) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--out", default=pgame.KIT_PLAYER_MAP)
    p.add_argument("--factorio", default=None, help="the game (default: env FK_FACTORIO, else "
                   "the Steam install)")
    p.add_argument("--work", default=None, help="a folder for the work files (default: a new "
                   "temporary one, removed afterwards)")
    o = p.parse_args(argv)
    if os.name != "nt":
        print("player_map: this needs Windows and a desktop (a game client joins once)")
        return 2
    exe = o.factorio or pgame.default_factorio()
    work = o.work or tempfile.mkdtemp(prefix="fk-player-map-")
    server = client = rcon = None
    try:
        # 1. the bare map, with no player yet
        g = pgame.start(os.path.join(work, "bare"), factorio=exe, kickoff=True, player_map=False)
        bare = g.save_path("bare")
        g.stop()
        # 2. a private server on a copy of it, paused
        conf, write = config(os.path.join(work, "server"), exe)
        shutil.copyfile(bare, os.path.join(write, "saves", "in.zip"))
        settings = os.path.join(work, "server", "server-settings.json")
        with open(settings, "w", encoding="utf-8") as f:
            json.dump({"name": "fk player map", "description": "one join",
                       "visibility": {"public": False, "lan": False},
                       "require_user_verification": False, "max_players": 0,
                       "auto_pause": False, "autosave_interval": 0}, f)
        import socket
        port, rport, word = srv.free_port(socket.SOCK_DGRAM), srv.free_port(), "fk-join"
        log = open(os.path.join(work, "server", "server.log"), "w", encoding="utf-8")
        server = subprocess.Popen(
            [exe, "--config", conf, "--port", str(port), "--rcon-bind", f"127.0.0.1:{rport}",
             "--rcon-password", word, "--server-settings", settings, "--start-server",
             os.path.join(write, "saves", "in.zip")],
            stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
            creationflags=NO_WINDOW)
        for _ in range(240):
            if server.poll() is not None:
                print("player_map: the server exited; see", log.name)
                return 1
            try:
                rcon = link.connect("127.0.0.1", rport, word)
                break
            except OSError:
                time.sleep(1)
        if rcon is None:
            print("player_map: the server did not answer")
            return 1
        rcon.lua("rcon.print('x')")
        # paused, and at the game's own speed: a client cannot keep up with a planner's
        rcon.lua("game.tick_paused = true game.speed = 1 rcon.print('ok')")
        # 3. one join by a hidden client
        copy = client_copy(exe, work)
        cconf, _ = config(os.path.join(work, "client-data"), exe,
                          "[graphics]\nfull-screen=false\n")
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0
        client = subprocess.Popen(
            [copy, "--config", cconf, "--mp-connect", f"127.0.0.1:{port}", "--disable-audio",
             "--disable-migration-window", "--window-size", "1280x720"],
            cwd=os.path.dirname(copy), startupinfo=si, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
        joined, parked, t0 = False, False, time.time()
        while time.time() - t0 < 240 and client.poll() is None:
            parked = parked or park(client.pid)
            if rcon.lua("rcon.print(#game.connected_players)").strip() not in ("", "0"):
                joined = True
                break
            time.sleep(1)
        if not joined:
            print("player_map: the client did not join (is Steam running and signed in?)")
            return 1
        # 4. a spectator with no character, offline, saved
        print(rcon.lua(
            "local p = game.connected_players[1] local c = p.character "
            "p.set_controller{type = defines.controllers.spectator} "
            "if c and c.valid then c.destroy() end "
            "rcon.print('player ' .. p.index .. ' on force ' .. p.force.name)").strip())
        client.kill()
        for _ in range(60):
            if rcon.lua("rcon.print(#game.connected_players)").strip() == "0":
                break
            time.sleep(1)
        print(rcon.lua(
            "local n = 0 for _, s in pairs(game.surfaces) do "
            "n = n + s.count_entities_filtered{type = 'character'} end "
            "rcon.print('tick ' .. game.tick .. ': ' .. #game.players .. ' player, ' .. "
            "#game.connected_players .. ' connected, ' .. n .. ' characters')").strip())
        made = os.path.join(write, "saves", "player-map.zip")
        rcon.lua("game.server_save('player-map') rcon.print('saved')")
        for _ in range(60):
            if os.path.exists(made):
                break
            time.sleep(0.5)
        time.sleep(3)
        shutil.copyfile(made, o.out)
        print("wrote", o.out)
        return 0
    finally:
        for proc in (client, server):
            if proc is not None and proc.poll() is None:
                proc.kill()
        if rcon is not None:
            try:
                rcon.close()
            except Exception:               # noqa: BLE001: it is being stopped
                pass
        if not o.work:
            time.sleep(1)
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
