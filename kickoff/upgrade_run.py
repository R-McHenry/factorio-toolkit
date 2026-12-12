"""upgrade_run: move a run folder onto a newer toolkit. Each run pins its toolkit, so files a
running session uses never change under it; this is the one way in, at a quiet moment.

    python kickoff/upgrade_run.py RUN_DIR --sha SHA [--dry] [--force]

From the commit SHA (git archive, like new_run.py), and nothing else:
- `.toolkit\\fkcore` (and the router kernel the toolkit names), `bin\\fk.py`, `bin\\fk.cmd`,
  `docs\\`, `AGENTS.md` (the brief), `CLAUDE.md` for a Claude player, and `launch.json` are
  replaced; the old ones are kept in `.upgrade-<old sha>\\`. A planned run (`kind` plan) keeps
  its overlay's docs, its own `CLAUDE.md` and first message, and gets no goal loop.
- `run.json`: `toolkit_sha` (the commit a tag names), plus an `upgrades` entry {from, to, at}.

The run's own files (`game\\`, its designs, build scripts and plan) are never edited: a toolkit
change that a design or script no longer suits breaks its build, and the build says what to write
(the release note says so too). It refuses while the run's `fk` is busy (a process running its
`bin\\fk.py`) or a play runs in its planner, unless `--force`.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from new_run import CLAUDE, LAUNCH, LEAD_FIRST, LOOP, kernel_for, ship_kernel, write_worker  # noqa: E402

REPLACED = (".toolkit", "bin", "docs", "AGENTS.md", "CLAUDE.md", "launch.json")
#: a play's runner record (``fkcore.sim``'s play.json) says one of these while it plays
LIVE_PLAY = ("starting", "playing")


def _archive(sha, dest, paths):
    tar = subprocess.run(["git", "-C", ROOT, "archive", "--format=tar", sha] + list(paths),
                         stdout=subprocess.PIPE, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(dest, filter="data")


def _alive(pid):
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, int(pid))         # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259              # STILL_ACTIVE
    try:
        os.kill(int(pid), 0)
        return True
    except OSError:
        return False


def busy(run):
    """What of the run uses its ``.toolkit`` now, as (pid, what): the processes running its own
    ``bin\\fk.py`` (a build, a sim game command) and a play its planner runs (``sim\\play.json``).
    An upgrade moves ``.toolkit`` away, and a process that loads a module after the move gets the
    new toolkit's. The processes are found on Windows only (the runs live on the laptop)."""
    got = []
    try:
        with open(os.path.join(run, "sim", "play.json"), encoding="utf-8") as fh:
            play = json.load(fh)
    except (OSError, ValueError):
        play = None
    if isinstance(play, dict) and play.get("status") in LIVE_PLAY and play.get("pid") \
            and _alive(play["pid"]):
        got.append((int(play["pid"]), f"a play of {play.get('script')}"))
    if os.name != "nt":
        return got
    me = os.path.normcase(os.path.join(os.path.abspath(run), "bin", "fk.py"))
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
          "ForEach-Object { \"$($_.ProcessId)`t$($_.CommandLine)\" }")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True,
                         text=True, creationflags=0x08000000).stdout
    for line in out.splitlines():
        pid, _tab, cmd = line.partition("\t")
        if me in os.path.normcase(cmd).replace("/", "\\") and pid.strip().isdigit() \
                and int(pid) != os.getpid():
            got.append((int(pid), cmd.strip()))
    return got


def upgrade(run, sha, dry=False, kernel=True, force=False):
    cfg_path = os.path.join(run, "run.json")
    with open(cfg_path, encoding="utf-8") as fh:
        cfg = json.load(fh)
    sha = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", f"{sha}^{{commit}}"],
                         stdout=subprocess.PIPE, check=True, text=True).stdout.strip()
    old = cfg.get("toolkit_sha", "unknown")
    plan = [f"run {run}: toolkit {old} -> {sha}"]
    plan += [f"  replace {p} (old kept in .upgrade-{old}/)" for p in REPLACED
             if os.path.exists(os.path.join(run, p)) or p in (".toolkit", "bin", "docs")]
    kernel_path = kernel_for(sha, kernel)   # before anything moves: a stale kernel stops here
    if kernel_path:
        plan.append(f"  .toolkit/{os.path.basename(kernel_path)}: the router kernel this toolkit names")
    plan.append(f"  run.json: toolkit_sha {sha}" + (f", host_toolkit /home/computah/factorio/fk-v5-{sha}"
                                                     if cfg.get("host_toolkit") else ""))
    plan.append("  game/ and the run's own files: as they are")
    if dry:
        return plan
    running = [] if force else busy(run)
    if running:
        raise SystemExit("upgrade_run: the run is busy, so its toolkit stays as it is (run it "
                         "again when they end, or --force):\n" + "\n".join(
                             f"  pid {pid}: {what[:160]}" for pid, what in running))
    src = os.path.join(run, f".kit-{sha}")
    planned = cfg.get("kind") == "plan"
    claude = cfg.get("player") == "claude" and not planned   # the goal loop's files
    # a pack's or an overlay's docs (template-plan: BASE, FACTS, PRACTICES, examples) over the
    # toolkit's, as new_run lays them
    pack = cfg.get("pack") or cfg.get("overlay")
    _archive(sha, src, ("agent", "fkcore")
             + ((f"kickoff/template-{pack}/docs",) if pack else ())
             + (tuple(f"kickoff/{name}" for name in LOOP) if claude else ()))
    keep = os.path.join(run, f".upgrade-{old}")
    os.makedirs(keep, exist_ok=True)
    for p in REPLACED:
        cur = os.path.join(run, p)
        if os.path.exists(cur):
            shutil.move(cur, os.path.join(keep, p))
    agent = os.path.join(src, "agent")
    os.makedirs(os.path.join(run, ".toolkit"))
    shutil.copytree(os.path.join(src, "fkcore"), os.path.join(run, ".toolkit", "fkcore"))
    ship_kernel(kernel_path, os.path.join(run, ".toolkit"))
    if claude:
        for name in LOOP:
            shutil.copy(os.path.join(src, "kickoff", name), os.path.join(run, ".toolkit", name))
    os.makedirs(os.path.join(run, "bin"))
    shutil.copy(os.path.join(agent, "fk.py"), os.path.join(run, "bin", "fk.py"))
    shutil.copy(os.path.join(agent, "bin", "fk.cmd"), os.path.join(run, "bin", "fk.cmd"))
    shutil.copytree(os.path.join(agent, "docs"), os.path.join(run, "docs"))
    pack_docs = os.path.join(src, "kickoff", f"template-{pack}", "docs") if pack else None
    if pack_docs and os.path.isdir(pack_docs):
        shutil.copytree(pack_docs, os.path.join(run, "docs"), dirs_exist_ok=True)
    workers = cfg.get("workers")
    if workers and workers.get("backend") == "claude":
        old_worker = os.path.join(run, ".claude", "agents", "worker.md")
        if os.path.exists(old_worker):
            shutil.copy(old_worker, os.path.join(keep, "worker.md"))
        workers["brief_md5"] = write_worker(run, agent, workers.get("model", "inherit"),
                                            workers.get("brief", "worker-v1"))
    shutil.copy(os.path.join(agent, "prompts", f"{cfg.get('prompt', 'core-v1')}.md"),
                os.path.join(run, "AGENTS.md"))
    if planned:
        # its own first message and CLAUDE.md (new_plan_run's); the old toolkit kept out of its
        # git repository
        import new_plan_run
        with open(os.path.join(run, "launch.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump({"first": new_plan_run.FIRST}, fh, indent=1)
        with open(os.path.join(run, "CLAUDE.md"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(new_plan_run.CLAUDE)
        ignore = os.path.join(run, ".gitignore")
        have = ""
        if os.path.exists(ignore):
            with open(ignore, encoding="utf-8") as fh:
                have = fh.read()
        if ".upgrade-*/" not in have.split():
            with open(ignore, "a", encoding="utf-8", newline="\n") as fh:
                fh.write(("" if not have or have.endswith("\n") else "\n") + ".upgrade-*/\n")
    else:
        with open(os.path.join(run, "launch.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(dict(LAUNCH, first=LEAD_FIRST) if workers else LAUNCH, fh, indent=1)
        if cfg.get("player") == "claude":
            with open(os.path.join(run, "CLAUDE.md"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(CLAUDE)
    shutil.rmtree(src)
    cfg["upgrades"] = list(cfg.get("upgrades") or []) + [
        {"from": old, "to": sha, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}]
    cfg["toolkit_sha"] = sha
    if cfg.get("host_toolkit"):
        cfg["host_toolkit"] = f"/home/computah/factorio/fk-v5-{sha}"
    with open(cfg_path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(cfg, fh, indent=1)
    return plan


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run")
    ap.add_argument("--sha", required=True)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--force", action="store_true",
                    help="upgrade while the run is busy (a build, a play)")
    ap.add_argument("--no-kernel", action="store_true",
                    help="upgrade without the built router kernel (the run's routes then need FK_NATIVE=0)")
    a = ap.parse_args(argv)
    print("\n".join(upgrade(a.run, a.sha, a.dry, kernel=not a.no_kernel, force=a.force)))
    if not a.dry:
        print("The run's own files are as they were: a design or build script the new toolkit no "
              "longer suits breaks its build, which says what to write (and the release notes).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
