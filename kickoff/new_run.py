"""new_run: make a V1 player run folder. This is the kickoff's laptop side, drafted in v5.

    python kickoff/new_run.py RUN_DIR [--prompt core-v1] [--sha HEAD]
        [--host computah-ct --host-root /home/computah/factorio/v1-runs]
        [--local --rcon-port P --pw-file F --script-output D]     (a laptop test server)
        [--player claude --workers claude [--worker-model inherit]]   (a lead and its workers)

RUN_DIR gets:
  AGENTS.md            the brief (agent/prompts/<prompt>.md), GOAL.md, FRICTION.md,
                       REMINDER.md (a line or two every round's message ends with)
  docs/                TOOLKIT.md, LANGUAGE.md, EXAMPLES.md (agent/docs)
  bin/fk.cmd, fk.py    the agent's one command (agent/)
  .toolkit/fkcore/     the toolkit at SHA (git archive): the design steps run on the laptop
  game/                the game codebase (kickoff/template/game): the world design (one plot),
                       the surface, the build script, the base's file with the reactor and the kit
                       in it
  helpers/             the player's reusable features (kickoff/template/helpers, 1.7: Rory,
                       2026-10-21, helpers grow as a library, not a pile of one-off scripts)
  run.json             where the game is: host, host_game, host_toolkit, the toolkit's sha, the
                       brief and its md5, the start time
  launch.json          for C:\\fk-player\\launch.ps1: the preflight command (one that reaches
                       the game) with the text its output must hold, and the first message
  CLAUDE.md            with --player claude: the rules for a Claude Code session playing in this
                       folder (it reads CLAUDE.md, not AGENTS.md; Rory, 2026-10-20: an Opus agent
                       plays directly, no DeepSeek)
  play.cmd             with --player claude: starts the goal loop (.toolkit/claude_loop.py and
                       its hook claude_hook.py, from SHA) for this folder; kickoff-v1.ps1 opens it.
                       The loop starts .toolkit/watchdog.py, which opens it again when the loop
                       dies (2.0.12), and takes the run's stats every 5 game minutes with
                       .toolkit/stats_sample.py into game/out/stats (2.1)
  NOTES.md             with --notes FILE: what the players before wrote down for the next one
                       (kickoff-v1.ps1 passes the newest run's NOTES.md)
  .claude/agents/worker.md
                       with --workers claude (2.0: Rory, 2026-10-21, a lead player plus worker
                       players): Claude Code's project subagent, the worker brief
                       (agent/prompts/worker-v1.md) as its body. The player is the lead (brief
                       agent/prompts/lead-v1.md unless --prompt says otherwise): it hands each
                       design or in-game action to a worker and reads back its short report, so
                       its own conversation stays short. reports/ is where workers put longer
                       findings.

Everything comes from the toolkit at SHA (git archive: the brief, the docs, bin, the template and
fkcore), so a run is what that commit says, whatever the working tree holds. The toolkit is
pinned per run, on both sides, so files a running session uses never change under it. On the
host the run needs the toolkit at SHA in /home/computah/factorio/fk-v5-<sha> (deploy it with
`git archive`) and the game codebase in host_game (kickoff-v1.sh makes it); fk's first command
pulls it. Stdlib only.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def _archive(sha, dest, paths=("fkcore",)):
    tar = subprocess.run(["git", "-C", ROOT, "archive", "--format=tar", sha] + list(paths),
                         stdout=subprocess.PIPE, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        try:
            t.extractall(dest, filter="data")
        except TypeError:      # a Python before 3.11.4 has no filter
            t.extractall(dest)


#: this platform's build of the Rust router kernel, at this tree's root (tools/native_build.py)
KERNEL_FILE = "fkroute.pyd" if os.name == "nt" else "fkroute.so"


def kernel_wanted(sha):
    """The fkroute version the toolkit at SHA's lane search is written for (``KERNEL`` in its
    fkcore/lanesearch.py), or None for a toolkit that names none."""
    got = subprocess.run(["git", "-C", ROOT, "show", f"{sha}:fkcore/lanesearch.py"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                         encoding="utf-8")
    m = re.search(r'^KERNEL = "([^"]+)"', got.stdout, re.M) if got.returncode == 0 else None
    return m.group(1) if m else None


def kernel_version(path):
    """The ``__version__`` of the fkroute built at PATH, read in a child Python that sees only
    PATH's folder (not a stale fkroute pip left in site-packages); None if it does not load."""
    code = ("import sys; sys.path.insert(0, sys.argv[1]); import fkroute; "
            "print(fkroute.__file__); print(fkroute.__version__)")
    got = subprocess.run([sys.executable, "-I", "-c", code, os.path.dirname(os.path.abspath(path))],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    lines = got.stdout.splitlines()
    if got.returncode or len(lines) != 2 or os.path.normcase(os.path.abspath(lines[0])) != \
            os.path.normcase(os.path.abspath(path)):
        return None
    return lines[1]


def kernel_for(sha, kernel=True):
    """The kernel file a run at SHA takes into its .toolkit, checked before anything is written.
    5.0's lane search raises KernelMismatch on any fkroute but the one it names, and a run's
    .toolkit is a git archive with no kernel (it is built, not tracked), so without one here the
    run's first route finds pip's old fkroute and stops. -> the path, or None when SHA names no
    kernel or ``kernel`` is False (the legs then run in Python only with FK_NATIVE=0)."""
    want = kernel_wanted(sha)
    if not want or not kernel:
        return None
    path = os.path.join(ROOT, KERNEL_FILE)
    have = kernel_version(path) if os.path.exists(path) else None
    if have != want:
        raise SystemExit(
            f"kickoff: the toolkit at {sha} routes with fkroute {want}, and {path} is "
            f"{'missing' if not os.path.exists(path) else have or 'not loadable'}. Check out {sha}, "
            f"run 'python tools/native_build.py' and try again (or pass --no-kernel: the run's "
            f"routes then stop on KernelMismatch unless FK_NATIVE=0 runs them in Python)")
    return path


def ship_kernel(path, toolkit):
    """Copy the kernel ``kernel_for`` found into a run's .toolkit, beside fkcore (fk puts
    .toolkit first on PYTHONPATH, ahead of site-packages)."""
    if path:
        shutil.copy(path, os.path.join(toolkit, os.path.basename(path)))


#: what launch.ps1 sends: a preflight that reaches the game (stats: a free read) and the first turn
LAUNCH = {
    "preflight": "fk stats",
    "expect": "stats nauvis",
    "first": ("Play Factorio as your AGENTS.md describes.\n\n"
              "The base works, you can get started.\n\n"
              "You're free to act: no permission needed and no finished plan needed. Get something "
              "small running early (docs\\EXAMPLES.md has a few that build cleanly), then grow it."),
}


#: what a lead player is sent first (2.0): the same start, said to the one who hands out the work
LEAD_FIRST = ("Lead the Factorio run as your AGENTS.md describes.\n\n"
              "The base works, you can get started.\n\n"
              "You're free to act: no permission needed and no finished plan needed. Start a worker "
              "on something small that runs early (docs\\EXAMPLES.md has a few that build cleanly), "
              "then grow it.")

#: the worker (2.0): a Claude Code project subagent. It runs in the lead's permission mode (auto),
#: spawns no workers of its own, and reads no CLAUDE.md: its brief is the file's body
WORKER = """---
name: worker
description: One short, well-scoped task in this Factorio run - build a piece with fk, change something in the game, find something out or measure it. It works in this folder and reports back what it learned (numbers, what worked, what didn't, what it saw). Give it the task, where it happens, what done looks like, and what it needs to know.
model: {model}
disallowedTools: Agent
omitClaudeMd: true
---

"""


def write_worker(run, agent, model="inherit", brief="worker-v1"):
    """``<run>/.claude/agents/worker.md`` from ``agent/prompts/<brief>.md`` under ``agent`` (an
    archive of the toolkit). -> the brief's md5."""
    with open(os.path.join(agent, "prompts", f"{brief}.md"), encoding="utf-8") as fh:
        body = fh.read()
    folder = os.path.join(run, ".claude", "agents")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "worker.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(WORKER.format(model=model) + body)
    return hashlib.md5(body.encode("utf-8")).hexdigest()


#: a Claude Code player's goal loop and what it runs, copied into the run's .toolkit: its hooks,
#: (2.0.12) the watchdog the loop starts, which starts play.cmd again when the loop dies, and
#: (2.1) the stats sampler. The game's side of the run stats needs nothing here: a new map starts
#: from the fk-play scenario (kickoff-v1.sh), whose fk_stats.lua records every 5 game minutes
LOOP = ("claude_loop.py", "claude_hook.py", "wait_hook.py", "watchdog.py", "stats_sample.py")

#: a Claude Code player's goal loop, in its own window
PLAY = """@echo off
title Factorio player (Claude) - {name}
python "{loop}" "{run}"{args}
echo.
echo The player loop has stopped (play.log says why).
pause
"""


#: a Claude Code player's own file: it reads CLAUDE.md in its folder
CLAUDE = """# Your Factorio run

`AGENTS.md` is your brief: read it first, then `NOTES.md` if there is one, then `docs\\FAIR-PLAY.md`
(the rules), `docs\\STRATEGY.md`, `docs\\BUILDING.md` (the base's layout) and `docs\\TOOLKIT.md`.

`fk` is your command: `bin\\fk.cmd <command>` in PowerShell, or `python bin/fk.py <command>` in
Git Bash.
"""


def make(run, prompt="core-v1", sha="HEAD", host="computah-ct",
         host_root="/home/computah/factorio/v1-runs", local=None, player="deepseek", notes=None,
         workers=None, worker_model="inherit", effort="", pack=None, instance="live", kernel=True,
         overlay=None, loop=True):
    """``overlay``: kickoff/template-NAME laid over the template as a pack's is (game/, docs/,
    run/, DROP), for a kind of run that is not a mod pack (``plan``: kickoff/new_plan_run.py).
    ``loop``: with ``player="claude"``, the goal loop's files and play.cmd."""
    if pack and overlay:
        raise SystemExit("new_run: a pack and an overlay are one template-NAME each: give one")
    over_name = pack or overlay
    loop = loop and player == "claude"
    if os.path.exists(run) and os.listdir(run):
        raise SystemExit(f"new_run: {run} exists and is not empty")
    if workers not in (None, "claude"):
        raise SystemExit(f"new_run: --workers {workers}: only claude workers are built (there is no DeepSeek worker)")
    if workers and player != "claude":
        raise SystemExit("new_run: workers are Claude Code subagents: they need --player claude")
    # 5.5.2: the commit a tag names, not the tag object's own id
    sha = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", f"{sha}^{{commit}}"],
                         stdout=subprocess.PIPE,
                         check=True, text=True).stdout.strip()
    kernel_path = kernel_for(sha, kernel)
    src = os.path.join(run, ".kit")
    _archive(sha, src, ("agent", "kickoff/template")
             + ((f"kickoff/template-{over_name}",) if over_name else ())
             + (tuple(f"kickoff/{name}" for name in LOOP) if loop else ()))
    agent = os.path.join(src, "agent")
    brief = os.path.join(agent, "prompts", f"{prompt}.md")
    if not os.path.exists(brief):
        raise SystemExit(f"new_run: no brief agent/prompts/{prompt}.md at {sha}")
    shutil.copy(brief, os.path.join(run, "AGENTS.md"))
    # 3.0: REMINDER.md rides on every round's message (claude_loop); the run's own, to edit
    for name in ("GOAL.md", "FRICTION.md", "REMINDER.md"):
        if os.path.exists(os.path.join(agent, "run", name)):
            shutil.copy(os.path.join(agent, "run", name), os.path.join(run, name))
    over_run = os.path.join(src, "kickoff", f"template-{over_name}", "run") if over_name else None
    if over_run and os.path.isdir(over_run):   # the pack's own GOAL/REMINDER over the toolkit's
        for name in os.listdir(over_run):
            shutil.copy(os.path.join(over_run, name), os.path.join(run, name))
    if notes:
        shutil.copy(notes, os.path.join(run, "NOTES.md"))
    shutil.copytree(os.path.join(agent, "docs"), os.path.join(run, "docs"))
    if over_name and os.path.isdir(os.path.join(src, "kickoff", f"template-{over_name}", "docs")):
        # the pack's own docs (template-PACK/docs: its guide), beside and over the toolkit's
        shutil.copytree(os.path.join(src, "kickoff", f"template-{over_name}", "docs"),
                        os.path.join(run, "docs"), dirs_exist_ok=True)
    os.makedirs(os.path.join(run, "bin"))
    shutil.copy(os.path.join(agent, "fk.py"), os.path.join(run, "bin", "fk.py"))
    shutil.copy(os.path.join(agent, "bin", "fk.cmd"), os.path.join(run, "bin", "fk.cmd"))
    _archive(sha, os.path.join(run, ".toolkit"))
    ship_kernel(kernel_path, os.path.join(run, ".toolkit"))
    shutil.copytree(os.path.join(src, "kickoff", "template", "game"), os.path.join(run, "game"),
                    ignore=shutil.ignore_patterns("out"))
    if over_name:   # the overlay (kickoff/template-NAME): its game files over the template's
        over = os.path.join(src, "kickoff", f"template-{over_name}")
        if os.path.isdir(os.path.join(over, "game")):
            shutil.copytree(os.path.join(over, "game"), os.path.join(run, "game"),
                            dirs_exist_ok=True)
        with open(os.path.join(over, "DROP"), encoding="utf-8") as fh:
            for drop in fh.read().split():
                os.remove(os.path.join(run, "game", drop))
    shutil.copytree(os.path.join(src, "kickoff", "template", "helpers"),
                    os.path.join(run, "helpers"), ignore=shutil.ignore_patterns("__pycache__"))
    if loop:
        loop_py = os.path.join(run, ".toolkit", "claude_loop.py")
        for name in LOOP:
            shutil.copy(os.path.join(src, "kickoff", name), os.path.join(run, ".toolkit", name))
        with open(os.path.join(run, "play.cmd"), "w", encoding="ascii", newline="\r\n") as fh:
            fh.write(PLAY.format(name=os.path.basename(os.path.abspath(run)), loop=os.path.abspath(loop_py),
                                 run=os.path.abspath(run),
                                 args=f" --effort {effort}" if effort else ""))
    worker_md5 = None
    if workers:
        worker_md5 = write_worker(run, agent, worker_model)
        os.makedirs(os.path.join(run, "reports"))
    shutil.rmtree(src)
    with open(os.path.join(run, "launch.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(dict(LAUNCH, first=LEAD_FIRST) if workers else LAUNCH, fh, indent=1)
    if player == "claude":
        with open(os.path.join(run, "CLAUDE.md"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(CLAUDE)
    name = os.path.basename(os.path.abspath(run))
    with open(os.path.join(run, "AGENTS.md"), "rb") as fh:
        md5 = hashlib.md5(fh.read()).hexdigest()
    cfg = {"prompt": prompt, "prompt_md5": md5, "toolkit_sha": sha, "player": player,
           "started": time.strftime("%Y-%m-%dT%H:%M:%S")}
    if pack:
        cfg["pack"] = pack
    if overlay:
        cfg["overlay"] = overlay
    if instance == "sb":   # the Sea Block test server: its saves (fk sim fetch), its own ports
        cfg.update(instance="sb", host_saves="/home/computah/sb/saves")
    if workers:
        cfg["workers"] = {"backend": workers, "model": worker_model, "brief": "worker-v1",
                          "brief_md5": worker_md5}
    if notes:
        cfg["notes_from"] = os.path.abspath(notes)
    if local is not None:      # {}: a game on this machine with no link of its own (a planned run)
        cfg.update(host="local", env=local)
    else:
        cfg.update(host=host, host_game=f"{host_root}/{name}/game",
                   host_toolkit=f"/home/computah/factorio/fk-v5-{sha}")
    with open(os.path.join(run, "run.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(cfg, fh, indent=1)
    return cfg


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run")
    ap.add_argument("--prompt", help="the brief, agent/prompts/NAME.md (default core-v1, or "
                                      "lead-v1 with --workers)")
    ap.add_argument("--sha", default="HEAD")
    ap.add_argument("--host", default="computah-ct")
    ap.add_argument("--host-root", default="/home/computah/factorio/v1-runs")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--player", default="deepseek", choices=("deepseek", "claude"))
    ap.add_argument("--rcon-port")
    ap.add_argument("--pw-file")
    ap.add_argument("--script-output")
    ap.add_argument("--notes", help="a NOTES.md to start the run with (the last player's)")
    ap.add_argument("--workers", choices=("none", "claude"), default="none",
                    help="claude: the player leads, Claude Code subagents work (2.0)")
    ap.add_argument("--worker-model", default="inherit",
                    help="the workers' model: inherit (the lead's), sonnet, opus or a model id")
    ap.add_argument("--effort", default="", help="the Claude player's --effort (low, medium, high, ...)")
    ap.add_argument("--pack", help="a mod pack: kickoff/template-PACK over the template (seablock)")
    ap.add_argument("--no-kernel", action="store_true",
                    help="make the run without the built router kernel (its routes then need FK_NATIVE=0)")
    ap.add_argument("--instance", default="live", choices=("live", "sb"),
                    help="the server: factorio.service (live) or the Sea Block test server (sb)")
    a = ap.parse_args(argv)
    workers = None if a.workers == "none" else a.workers
    prompt = a.prompt or ("lead-v1" if workers else "core-v1")
    local = None
    if a.local:
        local = {"FK_RCON_PORT": a.rcon_port, "FK_RCON_PW_FILE": a.pw_file,
                 "FK_SCRIPT_OUTPUT": a.script_output}
    cfg = make(a.run, prompt, a.sha, a.host, a.host_root, local, a.player, a.notes, workers,
               a.worker_model, a.effort, **({"pack": a.pack} if a.pack else {}),
               **({"instance": a.instance} if a.instance != "live" else {}),
               **({"kernel": False} if a.no_kernel else {}))
    print(json.dumps(cfg, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
