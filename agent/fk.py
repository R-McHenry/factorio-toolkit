"""fk: the agent's one command, on the laptop. The game host is an implementation detail.

A run folder holds ``game\\`` (the game codebase the agent edits: ``.fk`` modules, the surface file,
the build script), ``bin\\`` (this file and ``fk.cmd``), ``.toolkit\\`` (the toolkit, pinned for the
run) and ``run.json``, which names the game host, the host's copy of the run and the host's
toolkit (also pinned: files a running session uses never change under it). Each command:

1. runs where it belongs. Design and every pure command run here, where the CPU is (elaborate,
   rates, plan, place, route, cover, floorplan, checks, write_layout). Whatever reads or writes
   the game runs on the host, where RCON is: diff, apply, a live look, a wait, measure, alerts,
   stats, chart, terrain, chat.
2. keeps the two copies of ``game\\`` in step: what changed here is pushed before a host step, and
   what the host wrote is pulled after it. Changed means content (``out\\.synced`` keeps each
   file's hash at the last sync), a pull keeps a file edited here since (the next push sends
   it), and the syncs of two fk commands take turns (1.4.2: a player's background ``fk look``
   loop pulled the host's copy over fresh edits, which the next push then skipped by mtime).
3. ends with the footer, ``fkcore poll``: chat lines that are new since the last command, and the
   game's new alerts and reminders.

``fk build`` is the build here (``fkcore build``): it writes the layout and pastes nothing.
``fk apply`` pastes the written layout on the host: the diff, the live stock, then the paste of
what is stale, held by a hand edit the diff lists (``fkcore apply . --diff-first``; with
``--script`` the script's own diff, live stock and apply lines in its order). ``fk build --stop`` asks the build to
stop. One build at a time in a run (a lead player's workers may build at once, and two builds
would write over each other's design): a second ``fk build`` waits for the first. Stdlib only. ``FK_RUN`` names the run
folder (default: the folder above this file's).

``fk lua`` sends its chunk (the argument, or ``--file F``'s text) over the ssh's stdin, never on
the command line (1.2): Git for Windows' ssh, an MSYS program, gets at most about 8 kB of one
argument, so a 13 kB chunk arrived cut, and its open single quote stopped the host's shell.

``fk stage`` (2.0) is the staged plan, all of it here: its repository is ``<run>\\.stage`` (game\\
is its work tree, so no sync carries it) and its stage folders ``<run>\\stages\\N``.

``fk lab NAME`` (2.0.3) builds a factory on its own slot of the lab surface and ``fk lab NAME
--measure S`` measures it there (``fkcore.lab``), on the host; ``--from DIR`` (a stage folder, a
scratch copy) sends that folder to the host's copy of the run first, beside game\\.

A run whose ``run.json`` says ``"host": "local"`` plays a game on this machine (a laptop test
server, ``tools/laptop_server.py``): nothing is copied, and the game steps run here with the
link settings in ``run.json``'s ``env`` (FK_RCON_PORT, FK_RCON_PW_FILE, FK_SCRIPT_OUTPUT).
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import posixpath
import re
import shlex
import subprocess
import sys
import tarfile
import time

RUN = os.path.abspath(os.environ.get("FK_RUN") or os.path.join(os.path.dirname(__file__), ".."))
GAME = os.path.join(RUN, "game")
STAMP = os.path.join(GAME, "out", ".synced")

#: commands that are pure: they run here, on the run's own toolkit
LOCAL = {"rates", "plan", "check", "explain", "unfold", "dnp", "cut", "render", "layout", "split-to-chest",
         "merge", "insert", "chests-to-net", "net-to-chests"}
#: 3.0: the design database's net files (game/out/design), read and written here, during a
#: build too
DESIGN = {"status", "hold", "unhold", "unroute", "seed"}
#: commands that need the game: they run on the host, with the link on
HOST = {"chat", "say", "poll", "ack", "alerts", "stats", "chart", "stock", "capital",
        "read-terrain", "measure", "adopt", "sense", "research", "tech", "recipes", "lua", "fresh",
        "avail", "decon", "request", "walk", "map", "robots", "standin",
        "paste", "register", "diff", "placements"}
#: host commands whose first word may be the area, as for look: ``fk fresh X0,Y0,X1,Y1``
AREA_FIRST = ("fresh", "measure", "decon", "robots")
#: files only the host writes: pulled, never pushed
HOST_MADE = ("out/.synced", "out/chat-ack.json", "out/alerts.json", "out/inbox.txt",
             "out/capital", "out/stats", "out/stock.json")
#: the build steps that read or write the game
LINK_STEPS = ("diff", "apply")


def _config():
    with open(os.path.join(RUN, "run.json"), encoding="utf-8") as fh:
        cfg = json.load(fh)
    cfg.setdefault("host", "computah-ct")
    return cfg


def _ssh(cfg, command, data=None, capture=False):
    return subprocess.run(["ssh", "-o", "BatchMode=yes", cfg["host"], command], input=data,
                          stdout=subprocess.PIPE if capture else None)


def _host_made(rel):
    return any(rel == h or rel.startswith(h.rstrip("/") + "/") for h in HOST_MADE)


def _sync_file(rel):
    """The sync's own files (the manifest, its lock): never sent, never taken."""
    return rel == "out/.synced" or rel.startswith("out/.synced.")


def _sha(path):
    h = hashlib.sha1()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 16), b""):
            h.update(block)
    return h.hexdigest()


def _synced():
    """{file: sha1} as the last sync left game\\, or None: no sync yet, or an older fk's plain
    stamp (that push goes by mtime once, then by content)."""
    try:
        with open(STAMP, encoding="utf-8") as fh:
            files = json.load(fh)["files"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return files if isinstance(files, dict) else None


def _save_synced(cfg, files):
    os.makedirs(os.path.dirname(STAMP), exist_ok=True)
    tmp = f"{STAMP}.{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"with": f"{cfg['host']}:{cfg['host_game']}", "at": time.ctime(),
                   "files": files}, fh)
    os.replace(tmp, STAMP)


@contextlib.contextmanager
def _turn():
    """One sync at a time in a run: a second fk (a background loop of the player's) waits here,
    so its pull never lands between another command's edit and that edit's push."""
    os.makedirs(os.path.dirname(STAMP), exist_ok=True)
    with open(STAMP + ".lock", "a+b") as fh:
        if os.name == "nt":
            import msvcrt
            while True:
                try:
                    fh.seek(0)
                    msvcrt.locking(fh.fileno(), msvcrt.LK_LOCK, 1)
                    break
                except OSError:                # LK_LOCK gives up after 10 s: wait on
                    pass
            try:
                yield
            finally:
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(fh, fcntl.LOCK_UN)


@contextlib.contextmanager
def _build_lock():
    """One ``fk build`` at a time in a run: a second one waits here, and says so once. The lock
    file is in the run folder, outside game\\, so no sync carries it."""
    with open(os.path.join(RUN, ".fk-build.lock"), "a+b") as fh:
        said = False
        if os.name == "nt":
            import msvcrt
            while True:
                try:
                    fh.seek(0)
                    msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    if not said:
                        print("fk build: another build runs in this run; this one waits for it",
                              flush=True)
                        said = True
                    time.sleep(2)
            try:
                yield
            finally:
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                print("fk build: another build runs in this run; this one waits for it", flush=True)
                fcntl.flock(fh, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(fh, fcntl.LOCK_UN)


def push(cfg):
    """Send the files of game\\ whose content changed here since the last sync (host-made files
    excepted)."""
    if cfg["host"] == "local":
        return 0
    with _turn():
        synced = _synced()
        since = os.path.getmtime(STAMP) if synced is None and os.path.exists(STAMP) else 0
        now, buf, n = {}, io.BytesIO(), 0
        with tarfile.open(fileobj=buf, mode="w") as tar:
            for root, _dirs, files in os.walk(GAME):
                for name in files:
                    full = os.path.join(root, name)
                    rel = os.path.relpath(full, GAME).replace("\\", "/")
                    if _host_made(rel) or _sync_file(rel):
                        continue
                    now[rel] = sha = _sha(full)
                    if (synced.get(rel) != sha if synced is not None
                            else os.path.getmtime(full) > since):
                        tar.add(full, arcname=rel)
                        n += 1
        if n:
            r = _ssh(cfg, f"mkdir -p {shlex.quote(cfg['host_game'])} && "
                          f"tar -xf - -C {shlex.quote(cfg['host_game'])}", data=buf.getvalue())
            if r.returncode:
                sys.exit(f"fk: push to {cfg['host']} failed")
        _save_synced(cfg, {**(synced or {}), **now})
    return n


def _same_stat(full, member):
    """Whether the file here has the size and the mtime (to the second) of the host's ``member``:
    a pull extracts with the host's mtime, so a file neither side touched since matches, and is
    neither hashed nor written again (2.1.28: every pull opened all ~450 files of game\\, ~6 s a
    host command on the 20261030-2352 run)."""
    try:
        st = os.stat(full)
    except OSError:
        return False
    return st.st_size == member.size and int(st.st_mtime) == int(member.mtime)


def pull(cfg, stats=False):
    """Bring what the host wrote in its copy of game\\ back here. A file whose content changed
    here since the last sync keeps the change (the next push sends it). The run's stats
    (out\\stats, 2.1: they grow all run long) come only with ``stats``: a stats command."""
    if cfg["host"] == "local":
        return
    with _turn():
        skip = "" if stats else "--exclude=./out/stats "
        r = _ssh(cfg, f"tar -cf - {skip}-C {shlex.quote(cfg['host_game'])} .", capture=True)
        if r.returncode:
            sys.exit(f"fk: pull from {cfg['host']} failed")
        synced = _synced()
        files, take = dict(synced or {}), []
        with tarfile.open(fileobj=io.BytesIO(r.stdout)) as tar:
            for m in tar.getmembers():
                if not (m.isfile() or m.isdir()) or m.name.startswith("/") \
                        or ".." in m.name.split("/"):
                    continue
                rel = m.name
                while rel.startswith("./"):
                    rel = rel[2:]
                full = os.path.join(GAME, rel)
                if m.isfile() and rel in files and _same_stat(full, m):
                    continue                   # 2.1.28: as the last pull left it (size, mtime)
                if m.isfile() and (_sync_file(rel) or (
                        synced is not None and not _host_made(rel) and os.path.isfile(full)
                        and _sha(full) != synced.get(rel))):
                    continue                   # the sync's own, or edited here since the sync
                take.append((m, rel))
            tar.extractall(GAME, members=[m for m, _rel in take], filter="data")
        for m, rel in take:
            if m.isfile():
                files[rel] = _sha(os.path.join(GAME, rel))
        _save_synced(cfg, files)


def _link_env(cfg):
    """A local run's link settings (``run.json``'s ``env``): FK_LINK=on unless it says otherwise
    (3.4: a run on a shared save says ``gateway``, with FK_GATEWAY and its key file; a key file
    given relative is the run folder's)."""
    env = {"FK_LINK": "on"}
    env.update({k: v for k, v in cfg.get("env", {}).items() if v})
    key = env.get("FK_GATEWAY_KEY_FILE")
    if key and not os.path.isabs(key):
        env["FK_GATEWAY_KEY_FILE"] = os.path.join(RUN, key)
    return env


def local(cfg, args, link=False):
    """``fkcore ARGS`` here, with no game link; ``link``: with the run's gateway settings but
    the link off (fk replica and fk commons talk to the gateway themselves)."""
    env = dict(os.environ, PYTHONPATH=os.path.join(RUN, ".toolkit"), PYTHONDONTWRITEBYTECODE="1")
    if link:
        env.update(_link_env(cfg))
    env.pop("FK_LINK", None)
    return subprocess.run([sys.executable, "-m", "fkcore"] + args, cwd=GAME, env=env).returncode


#: what the design half reads about the game: the host writes it, the laptop only reads it
AVAIL = os.path.join(GAME, "out", "avail.json")


def _avail_first(cfg):
    """One host read of what ``inserter=any`` / ``--hand any`` / ``--pole any`` can build, before a
    design half that has no snapshot yet (the first build of a run): without it the first build
    chooses blind, which is how a run used to paste inserters its network could not build."""
    if cfg["host"] == "local" or os.path.exists(AVAIL):
        return
    remote(cfg, ["avail", ".", "--save"], footer=False)
    pull(cfg)


def remote(cfg, args, footer=True, data=None):
    """``fkcore ARGS`` on the host (``data``: bytes for its stdin)."""
    if cfg["host"] == "local":
        env = dict(os.environ, PYTHONPATH=os.path.join(RUN, ".toolkit"),
                   PYTHONDONTWRITEBYTECODE="1", **_link_env(cfg))
        code = subprocess.run([sys.executable, "-m", "fkcore"] + args, cwd=GAME, env=env,
                              input=data).returncode
        if footer:
            subprocess.run([sys.executable, "-m", "fkcore", "poll", "."], cwd=GAME, env=env)
        return code
    # 3.0 (U6): unbuffered, so a lab or a foreground build says where it is as it goes
    cmd = (f"cd {shlex.quote(cfg['host_game'])} && FK_LINK=on PYTHONUNBUFFERED=1 "
           f"PYTHONPATH={shlex.quote(cfg['host_toolkit'])} python3 -m fkcore "
           + " ".join(shlex.quote(a) for a in args))
    if footer:
        cmd += f"; s=$?; PYTHONPATH={shlex.quote(cfg['host_toolkit'])} FK_LINK=on python3 -m fkcore poll .; exit $s"
    return _ssh(cfg, cmd, data=data).returncode


def _sim_mods(cfg, saves):
    """3.0 (11-02): the planner plays with the live game's own mods. ``fk sim fetch`` copies the
    host's mod list (``sim\\live-mods.json``, which ``fkcore.sim`` links by) and its
    ``mod-settings.dat`` (``sim\\mod-settings.dat``), and any mod version the pack's mod folder
    lacks into it (a fk-early-bots 0.2.1 sim against a 0.4.0 game ran its robots flat)."""
    mods = posixpath.join(posixpath.dirname(saves), "mods")
    got = _ssh(cfg, f"ls {shlex.quote(mods)}", capture=True)
    if got.returncode != 0:
        return [f"sim: no mod folder at {cfg['host']}:{mods}; the planner keeps the pack's mods"]
    names = [n for n in got.stdout.decode().split() if n not in ("mod-list.json", "mod-settings.dat")]
    root = os.path.join(RUN, "sim")
    os.makedirs(root, exist_ok=True)
    with open(os.path.join(root, "live-mods.json"), "w", encoding="utf-8") as fh:
        json.dump({"from": f"{cfg['host']}:{mods}", "mods": names}, fh, indent=1)
    out = [f"sim: {len(names)} mods as the live game has them"]
    st = _ssh(cfg, f"cat {shlex.quote(mods + '/mod-settings.dat')}", capture=True)
    if st.returncode == 0 and st.stdout:
        with open(os.path.join(root, "mod-settings.dat"), "wb") as fh:
            fh.write(st.stdout)
        out.append("sim: the live game's mod settings")
    local = os.environ.get("FK_SIM_MODS")
    if not local:
        try:
            with open(os.path.join(RUN, ".toolkit", "fkcore", "data", "packs", cfg.get("pack") or "",
                                   "pack.json"), encoding="utf-8") as fh:
                local = json.load(fh).get("mods_dir")
        except (OSError, ValueError):
            local = None
    if not local:
        return out
    have = set(os.listdir(local)) if os.path.isdir(local) else set()
    for n in names:
        if n in have:
            continue
        tar = _ssh(cfg, f"tar -cf - -C {shlex.quote(mods)} {shlex.quote(n)}", capture=True)
        if tar.returncode != 0:
            out.append(f"sim: could not copy {n} from {cfg['host']}")
            continue
        os.makedirs(local, exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(tar.stdout)) as tf:
            tf.extractall(local, filter="data")
        out.append(f"sim: {n} copied into {local}")
    return out


def no_game(cfg):
    """5.5.1: a run with no live game (a planned run: ``kind`` plan, or a local run with no link
    settings): its game is the planner, so there is no chat or alert to poll."""
    return cfg.get("kind") == "plan" or (cfg["host"] == "local" and not cfg.get("env"))


def needs_game(cmd, rest):
    """Whether ``fk CMD REST`` reads or changes the live game."""
    if cmd in HOST or cmd in ("lua", "lab", "alone", "apply", "wait"):
        return not ("-h" in rest or "--help" in rest)
    if cmd == "look":
        return "--design" not in rest
    if cmd == "material":
        return "--live" in rest or "--made" in rest
    if cmd == "capture":
        return rest[:1] != ["design"]
    return False


def footer(cfg):
    if no_game(cfg):
        return 0
    return remote(cfg, ["poll", "."], footer=False)


#: the host's saves: the run's start (``v1-RUN-start.zip``, written at its kickoff) is there
HOST_SAVES = "/home/computah/factorio/server/factorio/saves"


def sim(cfg, rest):
    """``fk sim`` (2.0.61): the speedrun planner, a game of the run's own map on this machine
    (``fkcore.sim``). Two verbs are this file's: ``fetch`` copies the run's start from the host (or
    ``fetch --live NAME``: the live game as it stands, saved first), and ``game CMD ...`` runs an
    fkcore game command (stats, look, lua, research...) against the planner instead of the live
    game. Nothing here touches the live game but ``fetch --live``'s save."""
    if not rest or rest[0] in ("-h", "--help"):
        print("fk sim fetch [--live NAME] | start [NAME] | stop | status | kickoff [NAME] | save NAME | load NAME | "
              "saves | speed X | run N|90s | until T|1h5m | place FILE @X,Y | paste FILE @X,Y | "
              "remove X0,Y0,X1,Y1 | decon X0,Y0,X1,Y1 | play SCRIPT [--wait S|--to-end] | read "
              "| game CMD ... | explore on|next|"
              "status|archive|best|off  (docs\\TOOLKIT.md, \"The speedrun planner\")")
        return 0
    if rest[0] == "fetch":
        live = "--live" in rest
        name = rest[rest.index("--live") + 1] if live and rest.index("--live") + 1 < len(rest) \
            else ("live" if live else "start")
        if cfg["host"] == "local":
            print("fk sim fetch: this run's game is on this machine; fk sim add-save FILE NAME",
                  file=sys.stderr)
            return 2
        if live:
            tag = f"fk-sim-{name}"
            r = _ssh(cfg, f"cd {shlex.quote(cfg['host_game'])} && FK_LINK=on PYTHONPATH="
                          f"{shlex.quote(cfg['host_toolkit'])} python3 -m fkcore lua . --file -",
                     data=f"game.server_save('{tag}') rcon.print('saved')".encode())
            if r.returncode != 0:
                return r.returncode
            time.sleep(5)
            path = f"{cfg.get('host_saves') or HOST_SAVES}/{tag}.zip"
        else:
            path = cfg.get("host_start_save") or \
                f"{cfg.get('host_saves') or HOST_SAVES}/v1-{os.path.basename(RUN)}-start.zip"
        got = _ssh(cfg, f"cat {shlex.quote(path)}", capture=True)
        if got.returncode != 0 or not got.stdout:
            print(f"fk sim fetch: no {path} on {cfg['host']}", file=sys.stderr)
            return 2
        dest = os.path.join(RUN, "sim", "write", "saves")
        os.makedirs(dest, exist_ok=True)
        with open(os.path.join(dest, f"{name}.zip"), "wb") as fh:
            fh.write(got.stdout)
        print(f"sim: save state {name} from {cfg['host']}:{path} ({len(got.stdout) // 1024} kB)")
        for line in _sim_mods(cfg, os.path.dirname(path)):
            print(line)
        if not live:
            print("sim: if that start is the map from before the kickoff (fk sim start says tick "
                  "~100, no robots): fk sim start, then fk sim kickoff")
        return 0
    if rest[0] == "game":
        env_json = subprocess.run([sys.executable, "-m", "fkcore", "sim", ".", "env"], cwd=GAME,
                                  capture_output=True, text=True,
                                  env=dict(os.environ, PYTHONPATH=os.path.join(RUN, ".toolkit")))
        if env_json.returncode != 0:
            print(env_json.stderr.strip() or "fk sim game: the planner is not running",
                  file=sys.stderr)
            return 2
        env = dict(os.environ, PYTHONPATH=os.path.join(RUN, ".toolkit"), FK_LINK="on",
                   PYTHONDONTWRITEBYTECODE="1", **json.loads(env_json.stdout))
        args = rest[1:]
        if not args:
            print("fk sim game CMD ...: stats, look, lua, research, ... on the planner",
                  file=sys.stderr)
            return 2
        given = list(args)
        if "--file" in given[:-1]:
            # 5.5.1: a relative file is read from game\ (as a plan's `game lua --file` reads it),
            # else from the folder the player stands in (docs\TOOLKIT.md says so)
            k = given.index("--file") + 1
            if not os.path.isabs(given[k]):
                in_game = os.path.join(GAME, given[k])
                given[k] = os.path.abspath(in_game if os.path.exists(in_game)
                                           or not os.path.exists(given[k]) else given[k])
        if args[0] not in ("say",):
            args = [args[0], "."] + (_area(given[1:]) if args[0] in AREA_FIRST else given[1:])
        code = subprocess.run([sys.executable, "-m", "fkcore"] + args, cwd=GAME,
                              env=env).returncode
        if code == 0 and given[0] in ("research", "lua", "decon"):
            # 2.0.64: in explore mode, what changes the game goes into the episode's trajectory
            subprocess.run([sys.executable, "-m", "fkcore", "sim", ".", "explore-game",
                            json.dumps(args[:1] + args[2:])], cwd=GAME,
                           env=dict(os.environ, PYTHONPATH=os.path.join(RUN, ".toolkit")))
        return code
    return local(cfg, ["sim", "."] + rest)


def _script():
    """The run's build script: ``<surface>.build.fkb`` of the first surface file in game\\ that
    is not ``free`` (3.1; was: in play mode), else the first. 2.0.3: the first alone let a
    ``lab.build.fkb`` copied into game\\ take every ``fk build`` of nauvis (it comes first
    alphabetically). 5.0.1: a ``<surface>.build.py`` beside it is the script instead (a build
    in Python, ``fk script`` writes one from the .fkb)."""
    found = sorted(f for f in os.listdir(GAME) if f.endswith(".build.fkb"))
    py = {f[:-len(".py")] + ".fkb" for f in os.listdir(GAME) if f.endswith(".build.py")}
    found = sorted(set(found) | py)
    if not found:
        sys.exit("fk: no <surface>.build.fkb (or .build.py) in game\\")

    def _which(fkb):
        return fkb[:-len(".fkb")] + ".py" if fkb in py else fkb
    for f in sorted(os.listdir(GAME)):
        if not f.endswith(".surface") or f[:-len(".surface")] + ".build.fkb" not in found:
            continue
        try:
            with open(os.path.join(GAME, f), encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            continue
        free = re.search(r"^\s*free\s*(?:yes|on|true)?\s*(?:#|$)", text, re.M | re.I) \
            or re.search(r"^\s*mode\s+lab\b", text, re.M)
        if not free:
            return _which(f[:-len(".surface")] + ".build.fkb")
    return _which(found[0])


def _steps(script):
    """The step names of a ``.fkb`` script, in its order ([] for a Python build)."""
    if script.endswith(".py"):
        return []
    names = []
    with open(os.path.join(GAME, script), encoding="utf-8") as fh:
        for raw in fh:
            line = raw.split("#", 1)[0].split()
            if line:
                names.append(f"cover_{line[1]}" if line[0] == "cover" and len(line) > 1 else line[0])
    return names


def _has_game_lines(script):
    """Whether the script lists game lines (``diff``, ``apply``; a ``.py``'s ``GAME``): ``fk
    apply`` runs those, in the script's order, with its ``stop_on``."""
    if script.endswith(".py"):
        with open(os.path.join(GAME, script), encoding="utf-8") as fh:
            return re.search(r"^GAME\s*=", fh.read(), re.M) is not None
    return any(n in LINK_STEPS for n in _steps(script))


#: what stands in place of the build options the saved steps and ``fk apply`` replaced
GONE = {
    "--from": "fk build runs from the first step whose inputs changed: every step before it is "
              "taken from the saved ones (out\\steps). --from is not an option",
    "--to": "fk build runs the whole script and pastes nothing; --to is not an option",
    "--no-game": "fk build pastes nothing: fk apply pastes the layout it wrote",
    "--confirm": "fk build pastes nothing: fk apply --confirm",
    "--yes": "fk build pastes nothing: fk apply --yes",
}


def build(cfg, args):
    """The build here (``fkcore build``): every step of the script, the ones whose inputs are as
    they were taken from the saved ones. It writes the layout and pastes nothing: ``fk apply``
    pastes it, ``fk diff`` compares it with the game."""
    script = _script()
    for flag in GONE:
        if flag in args:
            sys.exit(f"fk build: {GONE[flag]}")
    extra = []
    for k, a in enumerate(args[:-1]):
        if a in ("--with", "--reroute"):
            extra += [a, args[k + 1]]
    if script.endswith(".py") and extra:
        sys.exit(f"fk build: {script} is a Python build, and it runs whole: --with and --reroute "
                 "are for a .fkb. Change the script (its build(b))")
    _avail_first(cfg)
    fresh = ["--fresh"] if "--fresh" in args else []
    code = local(cfg, ["build", script] + extra + fresh)
    push(cfg)
    if code == 0:
        print("fk build: the layout is written; fk apply pastes it (fk diff: what it would change)")
    return code


def _route_args(rest):
    """``fk route NET[,NET] [--try X,Y X,Y] [--avoid FP] [--within FP] [--OPTION VALUE]`` as a
    build's words: the nets laid again (``--reroute``), and the route step's options for this
    build (``--with 'route ...'``; a footprint is for the nets named)."""
    nets, words, k = [], [], 0
    while k < len(rest):
        a = rest[k]
        if a == "--try" and k + 2 < len(rest) and not rest[k + 2].startswith("--"):
            words.append(f"--try {rest[k + 1]}:{rest[k + 2]}")
            k += 3
        elif a == "--with" and k + 1 < len(rest):
            words.append(rest[k + 1].split(None, 1)[1] if rest[k + 1].startswith("route ")
                         else rest[k + 1])
            k += 2
        elif a.startswith("--") and k + 1 < len(rest) and not rest[k + 1].startswith("--"):
            words.append(f"{a} {rest[k + 1]}")
            k += 2
        elif a.startswith("--"):
            words.append(a)
            k += 1
        else:
            nets += [n for n in a.split(",") if n]
            k += 1
    if nets and any(w.split()[0] in ("--avoid", "--within") for w in words):
        words.append(f"--for {','.join(nets)}")
    out = ["--reroute", ",".join(nets)] if nets else []
    if words:
        out += ["--with", "route " + " ".join(words)]
    return out


def background(argv):
    """3.0 (PLAN-3.0 1b, Rory: "the default mode of the build going in the background"): ``fk
    build`` starts the build on its own and returns at once; its lines go to game/out/build.log,
    and ``fk status`` says where the route step is. ``fk build --wait`` runs it here."""
    log = os.path.join(GAME, "out", "build.log")
    os.makedirs(os.path.dirname(log), exist_ok=True)
    flags = {}
    if os.name == "nt":
        # CREATE_NO_WINDOW, NEW_PROCESS_GROUP: a hidden console of its own, which its ssh and
        # python children share (11-01: DETACHED_PROCESS gave each of them a console window)
        flags["creationflags"] = 0x08000000 | 0x00000200
    else:
        flags["start_new_session"] = True
    with open(log, "a", encoding="utf-8") as fh:          # a build still queued keeps its lines
        fh.write(f"\n== fk build {' '.join(argv)} ({time.strftime('%H:%M:%S')})\n")
        fh.flush()
        p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "build", "--wait"] + argv,
                             stdout=fh, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             cwd=os.getcwd(), env=dict(os.environ, PYTHONUNBUFFERED="1",
                                                       FK_BACKGROUND="1"), **flags)
    print(f"fk build: started in the background (pid {p.pid}). Its lines go to "
          f"{os.path.relpath(log, RUN)}; `fk status` shows the nets as the router lands them; "
          "`fk build --wait` runs a build here instead.")
    return 0


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cfg = _config()
    cmd, rest = argv[0], argv[1:]
    if not os.path.exists(STAMP) and cfg["host"] != "local":
        pull(cfg)                          # first use: start from the host's copy
    if no_game(cfg) and needs_game(cmd, rest):
        # 5.5.1: said plainly, not as a link error naming another machine's rcon.pw
        print(f"fk {cmd}: this run has no live game; its game is the planner: "
              f"fk sim game {cmd} ... (docs\\TOOLKIT.md, \"The speedrun planner\")", file=sys.stderr)
        return 2
    if cmd == "build":
        if "-h" in rest or "--help" in rest:
            # the help, not a build
            print("fk build [--wait] [--stop] [--with 'STEP OPTS'] [--reroute NET[,NET]] "
                  "[--fresh]: the steps of game\\<surface>.build.fkb in order, here; the steps "
                  "whose inputs are as they were are taken from the saved ones. It writes the "
                  "layout and pastes nothing: fk apply pastes it, fk diff compares it with the "
                  "game. Runs in the background (its lines in game\\out\\build.log, fk status "
                  "for progress) unless --wait; --stop asks the running build to stop (it does "
                  "before its next step, or its next net in the route step); --with adds "
                  "options to a step for this build only (--with 'cover robots --fresh'); "
                  "--reroute lays these nets (or every net inside an instance) again; "
                  "--fresh designs from a clean slate (no committed .fkp, last routes or "
                  "compiled modules read: a module's test); "
                  "with game\\<surface>.build.py (fk script writes it) the build is that script's "
                  "build(b) (docs\\TOOLKIT.md, \"The build script\")")
            return 0
        if "--stop" in rest:
            # the build takes it before its next step, or its next net in the route step
            return local(cfg, ["build", _script(), "--stop"])
        if "--wait" not in rest:
            return background(rest)
        rest = [a for a in rest if a != "--wait"]
        with _build_lock():
            code = build(cfg, rest)
        print(f"fk build: done, exit {code}", flush=True)
        if not os.environ.get("FK_BACKGROUND"):
            footer(cfg)                # in the background its log would take the new alerts
        return code
    if cmd == "look":
        if "--design" in rest:
            rest = [a for a in rest if a != "--design"]
            code = local(cfg, ["look", ".", "--source", "design"] + _area(rest))
            footer(cfg)
            return code
        push(cfg)
        code = remote(cfg, ["look", ".", "--source", "world"] + _area(rest))
        pull(cfg)
        return code
    if cmd == "wait":
        if "-h" in rest or "--help" in rest:
            print("fk wait 90s | fk wait built [AREA] [--name ENTITY[,...]] [--max 5m] [--poll "
                  "10s] | fk wait build [--max 5m] (the background build's end) | fk wait 2m -- "
                  "COMMAND (a command, stopped at the cap): "
                  "the one way to wait, from the run's fixed wait budget; it asks first "
                  "(run it again, or add --sure). built: until the area has no ghosts left (or "
                  "the named entity's are gone), or the bound expires; 0 clear, 1 ghosts left, "
                  "2 a link error or no budget left (docs\\TOOLKIT.md, \"The loop\")")
            return 0
        return wait(cfg, rest)
    if cmd == "stage":
        code = local(cfg, ["stage", "."] + rest)
        footer(cfg)
        return code
    if cmd in ("lab", "alone"):
        if cmd == "alone" and ("-h" in rest or "--help" in rest):
            print("fk alone NAME [--surface S] [--from DIR] [--size WxH] [--keep]: NAME built alone "
                  "on a slot of surface S (default lab; game\\S.surface gives its properties); "
                  "fk alone NAME --measure 60; --clear; --list. Power, stock and feeds are stand-ins: "
                  "fk standin NAME supply|feed|ore (docs\\TOOLKIT.md, \"Building on the lab "
                  "surface\")")
            return 0
        if "-h" in rest or "--help" in rest:
            print("fk lab NAME [--from DIR] [--size WxH] [--keep]: NAME (a factory of game\\, or of "
                  "DIR: a stage folder, a scratch copy) built alone on its own slot of the lab "
                  "surface (fk alone NAME --surface lab), then the lab's stand-ins: power, stock, a "
                  "feed at every open port; fk lab NAME --measure 60: what it makes there; fk lab "
                  "NAME --clear; fk lab --list (docs\\TOOLKIT.md, \"Building on the lab surface\")")
            return 0
        if "--from" in rest and cfg["host"] != "local":
            i = rest.index("--from")
            if i + 1 >= len(rest) or not _ship(cfg, rest[i + 1]):
                return 2
        push(cfg)
        code = remote(cfg, [cmd, "."] + rest)
        pull(cfg)
        return code
    if cmd == "sim":
        return sim(cfg, rest)
    if cmd in ("replica", "commons"):
        # 3.4: a shared save. fk replica: a private copy of it here (then fk sim ...); fk commons:
        # its board, claims and journal
        if cfg["host"] != "local" or "FK_GATEWAY" not in cfg.get("env", {}):
            print(f"fk {cmd}: this run is not on a shared save (kickoff/join.py makes one)",
                  file=sys.stderr)
            return 2
        return local(cfg, [cmd, "."] + rest, link=True)
    if cmd == "map" and (not rest or rest[0] in ("-h", "--help")):
        print("fk map save NAME | saves | load NAME | restart | pause | resume: the live map. "
              "load saves the map as it stands first (before-load-STAMP), then restarts the "
              "server on NAME (start: the run's start); restart is load start, set up as the "
              "kickoff set it up; pause stands the whole game still until resume "
              "(docs\\TOOLKIT.md, \"Saving, loading and starting over\")")
        return 0
    if cmd == "capture":
        # 2.0.62: a design's instance is read here; a lab slot or an area, in the game
        if rest and rest[0] == "design":
            code = local(cfg, ["capture", "."] + rest)
            push(cfg)
            return code
        push(cfg)
        code = remote(cfg, ["capture", "."] + rest)
        pull(cfg)
        return code
    if cmd == "fp":
        # PLAN-FOOTPRINT: a footprint from the design and the terrain is drawn here; one with a
        # live atom reads the game, on the host
        if any("live" in a.replace("live-", "") for a in rest if not a.startswith("--")):
            push(cfg)
            code = remote(cfg, ["fp", "."] + rest)
            pull(cfg)
            return code
        code = local(cfg, ["fp", "."] + rest)
        footer(cfg)
        return code
    if cmd in LOCAL:
        code = local(cfg, [cmd] + rest)
        push(cfg)
        footer(cfg)
        return code
    if cmd == "catalog":
        # 3.0: the run's own catalog (game\learned.json): `learn` reads buildings from the game,
        # on the host; `show` and `forget` are reads and edits of the file, here
        if rest[:1] == ["learn"]:
            push(cfg)
            code = remote(cfg, ["catalog", "."] + rest)
            pull(cfg)
            return code
        code = local(cfg, ["catalog", "."] + (rest or ["show"]))
        push(cfg)
        footer(cfg)
        return code
    if cmd == "route":
        # a build that lays these nets again (fk build --reroute NET) or answers how a belt
        # would go (route --try), every other route kept
        with _build_lock():
            code = local(cfg, ["build", _script()] + _route_args(rest))
        push(cfg)
        footer(cfg)
        return code
    if cmd == "compile":
        sys.exit("fk compile is not a command: fk build --with 'route --compile MODULE' routes "
                 "and stores the module's insides")
    if cmd in DESIGN:
        code = local(cfg, [cmd, "."] + rest)
        log = os.path.join(GAME, "out", "build.log")
        if cmd == "status" and os.path.exists(log):
            with open(log, encoding="utf-8", errors="replace") as fh:
                tail = [ln.rstrip() for ln in fh.readlines()[-4:] if ln.strip()]
            print("build.log, last lines:\n" + "\n".join(f"  {ln}" for ln in tail))
        footer(cfg)
        return code
    if cmd == "lua":
        return lua(cfg, rest)
    if cmd == "stats" and not rest:
        # 3.0: plain `fk stats` is the one global feed (research, capital and reinvestment, made
        # and used, power, machines): a sample if one is due, then the history report
        remote(cfg, ["stats", ".", "--sample"], footer=False)
        pull(cfg, stats=True)
        rest = ["--history"]
    if cmd == "stats" and "--sample" in rest:
        # 2.1: the run's stats sample, on the host; no footer, so a sampler that runs on its own
        # never takes the player's new alerts or chat
        code = remote(cfg, ["stats", "."] + rest, footer=False)
        pull(cfg, stats=True)
        return code
    if cmd == "stats" and ("--history" in rest or "--page" in rest) and cfg["host"] != "local":
        # 2.1: pure reads of out/stats, which the host keeps: here, after a pull
        pull(cfg, stats=True)
        code = local(cfg, ["stats", "."] + rest)
        footer(cfg)
        return code
    if cmd == "material":
        # 4.0.16: a layout, a bill or the last stock read in materials, here; --live and --made
        # read the game, on the host
        if "--live" in rest or "--made" in rest:
            push(cfg)
            code = remote(cfg, ["material", "."] + rest)
            pull(cfg)
            return code
        code = local(cfg, ["material", "."] + rest)
        footer(cfg)
        return code
    if cmd == "script":
        # 5.0.1: the run's .fkb written out as game\<surface>.build.py, which fk build then runs
        found = sorted(f for f in os.listdir(GAME) if f.endswith(".build.fkb"))
        fkb = rest[0] if rest and not rest[0].startswith("-") else None
        if fkb is None:
            cur = _script()
            fkb = cur[:-len(".py")] + ".fkb" if cur.endswith(".py") else cur
        if fkb not in found:
            sys.exit(f"fk script: no {fkb} in game\\ ({', '.join(found) or 'none there'})")
        return local(cfg, ["to-python", fkb] + [f for f in rest if f == "--force"])
    if cmd == "apply":
        # the paste, on the host, of the layout the last build wrote: the script's game lines
        # (diff, live stock and apply, with its options and its stop_on) where it lists them,
        # else the diff, the live stock and the paste of what is stale, held by a hand edit
        # (--yes pastes over them). It waits for a running build, so it never pastes a
        # layout half written
        with _build_lock():
            push(cfg)
            script = _script()
            how = ["--script", script] if _has_game_lines(script) else ["--diff-first"]
            code = remote(cfg, ["apply", "."] + how + rest)
            pull(cfg)
        return code
    if cmd in AREA_FIRST:
        rest = _area(rest)
    if cmd in HOST:
        push(cfg)
        code = remote(cfg, [cmd] + ([] if cmd == "say" else ["."]) + rest,
                      footer=cmd not in ("poll", "chat"))
        pull(cfg)
        return code
    print(f"fk: unknown command {cmd!r} (fk --help)", file=sys.stderr)
    return 2


#: run folders ``fk lab --from`` never sends (they are the run's own, or the host's)
_NOT_SENT = ("game", "lab", "bin", ".toolkit", ".loop", ".stage", ".claude", "reports")


def _ship(cfg, rel):
    """``fk lab --from DIR``: DIR (inside the run) to the host's copy of the run, so the lab
    builds what is here. It replaces the host's copy of DIR and nothing else."""
    src = os.path.normpath(os.path.join(RUN, rel))
    parts = os.path.relpath(src, RUN).replace("\\", "/").split("/")
    if os.path.commonpath([src, RUN]) != RUN or parts[0] in (".", "..") + _NOT_SENT \
            or not os.path.isdir(src):
        print(f"fk lab: --from {rel}: a folder of the run with your design in it, such as "
              f"stages\\3 or scratch\\mall (not {parts[0]})", file=sys.stderr)
        return False
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for root, dirs, files in os.walk(src):
            dirs[:] = sorted(d for d in dirs if d not in ("out", ".git"))
            for f in sorted(files):
                full = os.path.join(root, f)
                tar.add(full, arcname=os.path.relpath(full, src).replace("\\", "/"))
    dst = posixpath.join(posixpath.dirname(cfg["host_game"].rstrip("/")), "/".join(parts))
    q = shlex.quote(dst)
    r = _ssh(cfg, f"rm -rf {q} && mkdir -p {q} && tar -xf - -C {q}", data=buf.getvalue())
    if r.returncode:
        print(f"fk lab: sending {rel} to {cfg['host']} failed", file=sys.stderr)
    return r.returncode == 0


def lua(cfg, rest):
    """``fk lua CODE`` or ``fk lua --file F`` (the player's file, anywhere): the chunk goes to the
    host's ``fkcore lua . --file -`` on stdin, so its size and quotes never meet a command line."""
    if "--file" in rest:
        i = rest.index("--file")
        if i + 1 >= len(rest):
            print("fk: lua --file needs a file", file=sys.stderr)
            return 2
        with open(rest[i + 1], encoding="utf-8") as fh:
            code = fh.read()
    else:
        code = " ".join(rest)
    push(cfg)
    # 2.1.28: no pull. A chunk runs in the game and writes nothing in game\ (the footer's chat and
    # alert cursors are the host's; the next command's pull brings them), and the pull was most
    # of a call: the 20261030-2352 player's ~230 lua calls a session took 8-10 s each, ~0.2 s of
    # it in the game
    return remote(cfg, ["lua", ".", "--file", "-"], data=code.encode("utf-8"))


def _area(rest):
    """``fk look X0,Y0,X1,Y1`` or ``--area X0,Y0,X1,Y1`` -> the fkcore arguments."""
    if rest and not rest[0].startswith("--"):
        return ["--area", rest[0]] + rest[1:]
    return rest


#: The run's wait budget (2.0.12, Rory 2026-10-24): `fk wait` is the one way to wait, and a run
#: has this many minutes of it. RUN\wait-budget.json keeps what is spent; a "budget_min" written
#: there wins over this number.
WAIT_BUDGET_MIN = 30
WAIT_FILE = os.path.join(RUN, "wait-budget.json")
#: the same wait asked again within this many seconds is the answer "yes"
ASK_AGAIN_S = 120
_DURATION = re.compile(r"(\d+(?:\.\d+)?)\s*(h|min|m|s)")


def _seconds(text):
    m = _DURATION.fullmatch((text or "").strip())
    if not m:
        return None
    return float(m.group(1)) * {"h": 3600, "min": 60, "m": 60, "s": 1}[m.group(2)]


def _budget(settle=True, clock=time.time):
    """The wait budget: {budget_min, spent_s, ...}. A wait that was cut off (its process killed:
    a tool timeout) counts what it ran, up to what it was for (``settle``; the wait that wrote it
    counts itself)."""
    try:
        with open(WAIT_FILE, encoding="utf-8") as fh:
            b = json.load(fh)
    except (OSError, ValueError):
        b = {}
    b.setdefault("budget_min", WAIT_BUDGET_MIN)
    b.setdefault("spent_s", 0.0)
    cut = b.pop("running", None)
    if settle and isinstance(cut, dict):
        b["spent_s"] += max(0.0, min(clock() - cut.get("since", clock()), cut.get("for", 0.0)))
    return b


def _save_budget(b):
    with open(WAIT_FILE + ".new", "w", encoding="utf-8") as fh:
        json.dump(b, fh, indent=1, sort_keys=True)
    os.replace(WAIT_FILE + ".new", WAIT_FILE)


def _left(b):
    return max(0.0, b["budget_min"] * 60 - b["spent_s"])


def wait(cfg, rest, clock=time.time, sleep=time.sleep):
    """``fk wait 90s`` or ``fk wait built ...`` from the run's wait budget (2.0.12). The first
    time it asks; the same wait again within ASK_AGAIN_S seconds, or ``--sure``, waits. It
    spends the time it waited, and with nothing left it refuses. ``built`` waits on the host at
    most what is left."""
    sure = "--sure" in rest
    rest = [a for a in rest if a != "--sure"]
    plain = len(rest) == 1 and _seconds(rest[0]) is not None
    # 3.0: the other waits a player reaches for, given a budgeted way: a command with a time cap
    # (in place of `timeout 120 ...` or a long foreground run) and the background build's end
    capped = len(rest) >= 3 and _seconds(rest[0]) is not None and rest[1] == "--"
    building = rest[:1] == ["build"]
    if not (plain or capped or building) and rest[:1] != ["built"]:
        print("fk wait 90s, fk wait built [AREA] [--max 5m], fk wait build [--max 5m], or "
              "fk wait 2m -- COMMAND (fk wait --help)", file=sys.stderr)
        return 2
    b = _budget(clock=clock)
    left = _left(b)
    if left <= 0:
        _save_budget(b)
        print(f"fk wait: the run's {b['budget_min']:g} min of wait budget is spent. Look, check "
              "or plan instead.")
        return 2
    asked = " ".join(rest)
    if not sure and not (b.get("asked") == asked
                         and clock() - b.get("asked_at", 0) < ASK_AGAIN_S):
        b["asked"], b["asked_at"] = asked, clock()
        _save_budget(b)
        print(f"Are you sure you want to wait? {left / 60:.0f} min of wait budget left. Run it "
              "again (or add --sure) to wait.")
        return 1
    b.pop("asked", None)
    b.pop("asked_at", None)
    t0 = clock()
    if plain:
        want = min(_seconds(rest[0]), left)
        b["running"] = {"since": t0, "for": want}
        _save_budget(b)
        sleep(want)
        code = 0
    elif capped:
        want = min(_seconds(rest[0]), left)
        b["running"] = {"since": t0, "for": want}
        _save_budget(b)
        try:
            code = subprocess.run(rest[2:], timeout=want, stdin=subprocess.DEVNULL).returncode
        except subprocess.TimeoutExpired:
            print(f"fk wait: {rest[2]} still ran after {want:.0f} s; stopped")
            code = 124
        except OSError as exc:
            print(f"fk wait: {rest[2]}: {exc}")
            code = 127
    elif building:
        args = rest[1:]
        want = left
        if "--max" in args and args.index("--max") + 1 < len(args):
            want = min(_seconds(args[args.index("--max") + 1]) or 300.0, left)
        else:
            want = min(300.0, left)
        b["running"] = {"since": t0, "for": want}
        _save_budget(b)
        code = _wait_build(want, clock, sleep)
    else:
        args = _wait_args(rest)
        if "--max" in args:
            i = args.index("--max")
            want = min(_seconds(args[i + 1]) or 300.0, left) if i + 1 < len(args) else left
            args = args[:i] + args[i + 2:]
        else:
            want = min(300.0, left)
        args += ["--max", f"{int(want)}s"]
        b["running"] = {"since": t0, "for": want}
        _save_budget(b)
        push(cfg)
        code = remote(cfg, ["wait", "."] + args)
        pull(cfg)
    b = _budget(settle=False)
    took = clock() - t0
    b["spent_s"] += took
    _save_budget(b)
    print(f"fk wait: waited {took:.0f} s; {_left(b) / 60:.0f} min of wait budget left")
    return code


def _wait_build(want, clock, sleep, log=None):
    """``fk wait build``: until the newest build in game/out/build.log says ``fk build: done,
    exit N`` (-> N), or ``want`` seconds pass (-> 1); 2 when no build was started."""
    log = log or os.path.join(GAME, "out", "build.log")
    end = clock() + want
    while True:
        try:
            with open(log, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError:
            print("fk wait build: no build.log: no build was started (fk build)")
            return 2
        last = text.rsplit("\n== fk build", 1)[-1]
        m = re.search(r"fk build: done, exit (\d+)", last)
        if m:
            print("fk wait build: " + m.group(0))
            return int(m.group(1))
        if clock() >= end:
            tail = [ln for ln in last.splitlines() if ln.strip()][-1:]
            print(f"fk wait build: still running after {want:.0f} s"
                  + (f"; last line: {tail[0]}" if tail else ""))
            return 1
        sleep(min(2.0, max(0.0, end - clock())))


#: ``fk wait built`` takes the area where look does, after the word ``built``.
_WAIT_AREA = re.compile(r"-?\d+,-?\d+,-?\d+,-?\d+")


def _wait_args(rest):
    """``fk wait built X0,Y0,X1,Y1 ...`` -> ``built --area X0,Y0,X1,Y1 ...`` (fkcore's ``wait``
    has no positional area, so a negative coordinate never reads as an option)."""
    if len(rest) > 1 and rest[0] == "built" and _WAIT_AREA.fullmatch(rest[1]):
        return ["built", "--area", rest[1]] + rest[2:]
    return rest


#: when this run last tried a stats sample (its mtime), and how often it tries (real seconds)
SAMPLED = os.path.join(RUN, ".stats-sampled")    # outside game\, so no sync carries it
SAMPLE_EVERY = 300


def sample_when_due(argv):
    """2.1.4: the run's stats sample after a command, at most every 5 minutes, so a run with no
    loop (one driven from a conversation) keeps its history with no timer. Quiet: its output and
    any failure stay out of the player's command; the host keeps the samples (``fk stats
    --history`` pulls them), and the sample itself keeps only what is due."""
    if not argv or argv[0] in ("-h", "--help", "stats"):
        return
    try:
        if os.path.exists(SAMPLED) and time.time() - os.path.getmtime(SAMPLED) < SAMPLE_EVERY:
            return
        os.makedirs(os.path.dirname(SAMPLED), exist_ok=True)
        with open(SAMPLED, "w", encoding="utf-8") as fh:
            fh.write(f"{time.time():.0f}\n")
        sys.stdout.flush()
        sys.stderr.flush()
        saved = os.dup(1), os.dup(2)
        null = os.open(os.devnull, os.O_WRONLY)
        try:
            os.dup2(null, 1)
            os.dup2(null, 2)
            remote(_config(), ["stats", ".", "--sample"], footer=False)
        finally:
            os.dup2(saved[0], 1)
            os.dup2(saved[1], 2)
            for fd in saved + (null,):
                os.close(fd)
    except Exception:
        pass


if __name__ == "__main__":
    code = main(sys.argv[1:])
    sample_when_due(sys.argv[1:])
    sys.exit(code)
