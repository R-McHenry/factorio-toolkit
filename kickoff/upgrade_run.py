"""upgrade_run: move a running V1 run onto a newer toolkit. Files a running session uses don't
change under it otherwise (each run pins its toolkit), so this is the one way in, at a quiet moment.

    python kickoff/upgrade_run.py RUN_DIR --sha SHA [--dry]

Between two of the player's turns, from the commit SHA (git archive, like new_run.py):
- `.toolkit\\fkcore`, `bin\\fk.py`, `bin\\fk.cmd`, `docs\\`, `AGENTS.md` (the brief), `CLAUDE.md`
  for a Claude player, and `launch.json`, replaced; the old ones are kept in
  `.upgrade-<old sha>\\`;
- `run.json`: `toolkit_sha` and `host_toolkit` (`fk-v5-SHA`, deployed first), plus an `upgrades`
  entry {from, to, at};
- `game\\nauvis.build.fkb`, if it still runs `report_bom --stock none` before the diff: that line
  moved after the diff as `report_bom --stock live` (the template's order), the old script kept
  beside it as `nauvis.build.fkb.before-<sha>`. The player's factories and surface are untouched.
- 1.1: a run whose own toolkit copy routed direct insertion with plain inserters (the 0534
  player's patch of route.py) keeps that: its build script's `route` line gets `--hand inserter`.
  The player's other patches (inserter=, item="a,b", a third lab belt) are 1.1 features. A Claude
  player's goal loop and hook (claude_loop.py, claude_hook.py) come into `.toolkit` too.
- 1.2: nothing in the run's game files changes. The record of the toolkit's own entities
  (`game\\out\\own\\<surface>.json`) starts at the next build, from the .fkp files last written.
  The host's toolkit must be 1.2 too: bin\\fk.py sends `fk lua` chunks to `fkcore lua --file -`.
- 1.6: the build script gets the template's `size` line after `elaborate` (the build counts the
  `n=auto` rows); a script without one says so when a factory has such a row.
- 1.7: a build script with `diff` and `apply` lines gets its `write_layout` just before `apply`,
  so the layout is written after the design steps and before the paste (`fk apply` runs the
  script's game lines in its order). A run without `helpers\\` gets the template's (the
  player's reusable features); one that has it keeps its own.
- 2.0 (in progress): a run with workers (run.json `workers`) gets the new worker brief in
  `.claude\\agents\\worker.md` (the old one kept in `.upgrade-<old sha>\\`).
- 2.0.12: a Claude player's `.toolkit` gets the loop's watchdog (watchdog.py), which the loop
  starts. The build script's `stop_on` lines stay as they are, and none is added: the template's
  build stops on `malformed` alone.
- 2.1.0 (run stats): a Claude player's `.toolkit` gets stats_sample.py and the loop that runs it every
  5 game minutes. The run's map keeps the script it was made with, so a map made before the fk-play
  recorder is read over RCON, read-only; its save is not changed and nothing is registered in it.
  A run without the loop (one driven from a conversation) gets its samples from
  `python <run>\\.toolkit\\stats_sample.py <run>` on a schedule (any interval: it keeps only what is
  due), or `fk stats --sample`, which skips the footer.

It prints what the player should be told: which commands are new, which docs to read again.
"""
from __future__ import annotations

import argparse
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
sys.path.insert(0, HERE)

from new_run import CLAUDE, LAUNCH, LEAD_FIRST, LOOP, kernel_for, ship_kernel, write_worker  # noqa: E402

REPLACED = (".toolkit", "bin", "docs", "AGENTS.md", "CLAUDE.md", "launch.json")


def _archive(sha, dest, paths):
    tar = subprocess.run(["git", "-C", ROOT, "archive", "--format=tar", sha] + list(paths),
                         stdout=subprocess.PIPE, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(dest, filter="data")


def _script(text):
    """The build script with report_bom --stock live after the diff (None: nothing to change)."""
    lines = text.splitlines(True)
    bom = [i for i, l in enumerate(lines) if l.startswith("report_bom")]
    diff = [i for i, l in enumerate(lines) if l.startswith("diff ")]
    if not bom or not diff or (bom[0] > diff[0] and "--stock live" in lines[bom[0]]):
        return None
    del lines[bom[0]]
    d = [i for i, l in enumerate(lines) if l.startswith("diff ")][0]
    lines.insert(d + 1, "report_bom      --stock live              # still to build vs the "
                        "network's stock and research (short-stock, needs-research)\n")
    return "".join(lines)


#: the template's size line (1.6): the build counts the n=auto rows
SIZE_LINE = ("size                                      # n=auto rows: the fewest machines for the "
             "targets, asserts and consumers (out/size.txt)\n")


def _size(text):
    """The build script with the size step after elaborate (None: nothing to change)."""
    lines = text.splitlines(True)
    steps = [line.split("#")[0].split()[:1] for line in lines]
    if ["size"] in steps or ["elaborate"] not in steps:
        return None
    i = steps.index(["elaborate"])
    if not lines[i].endswith("\n"):
        lines[i] += "\n"
    lines.insert(i + 1, SIZE_LINE)
    return "".join(lines)


def _write_last(text):
    """The build script with ``write_layout`` just before ``apply`` (1.7): the layout is written
    after every design step, before the paste (None: nothing to change)."""
    lines = text.splitlines(True)
    steps = [line.split("#")[0].split()[:1] for line in lines]
    if ["write_layout"] not in steps or ["apply"] not in steps:
        return None
    w, a = steps.index(["write_layout"]), steps.index(["apply"])
    if w > a or not any(steps[w + 1:a]):
        return None                    # after the paste, or no step between
    line = lines.pop(w)
    if not line.endswith("\n"):
        line += "\n"
    lines.insert(a - 1, line)
    return "".join(lines)


#: the stops an upgrade adds to a build script that lacks them: none. The template's build stops
#: on ``malformed`` alone (SPEC J6); a run's own ``stop_on`` lines stay as they are
STOPS = ()
#: what an older run's script may still say for a stop (2.0.52's rename): read either way, so an
#: upgrade adds only the stops the run really lacks
OLD_STOPS = {"unrouted": "no-route", "no_sink": "no-destination", "no sink": "no-destination",
             "invariant": "malformed"}


def _stops(text):
    """The build script with a ``stop_on`` line for the template's stops it lacks (2.0.12), after
    its last stop_on line or at its end (None: nothing to change)."""
    lines = text.splitlines(True)
    steps = [line.split("#")[0].split() for line in lines]
    have = {OLD_STOPS.get(a.lower(), a.lower())
            for s in steps if s[:1] == ["stop_on"] for a in s[1:]}
    need = [c for c in STOPS if c not in have]
    if not need:
        return None
    at = max([i for i, s in enumerate(steps) if s[:1] == ["stop_on"]] or [len(lines) - 1])
    if lines and not lines[at].endswith("\n"):
        lines[at] += "\n"
    lines.insert(at + 1, f"{'stop_on':<16}{' '.join(need) + ' ':<26}# and no paste with a maker whose "
                         "product reaches no sink, or a machine on a net it takes nothing from\n")
    return "".join(lines)


def _hand(text):
    """The build script with ``--hand any`` on its route line: direct insertion takes the lowest
    hand the network can build now, and the ``hands`` step raises the connectors the flow needs more
    of (2.0.14/2.0.15), instead of the fast inserter a 1.1 toolkit laid whether the network held one
    or not, or the plain one a 1.1 upgrade had to patch in by hand. None: nothing to change."""
    lines = text.splitlines(True)
    for i, l in enumerate(lines):
        if l.startswith("route"):
            body, sep, note = l.partition("#")
            if re.search(r"--hand\s+any\b", body):
                return None
            body = re.sub(r"--hand\s+\S+", "--hand any", body) if "--hand" in body \
                else f"{body.rstrip()} --hand any"
            lines[i] = body.rstrip() + (f"   {sep}{note}" if sep else "\n")
            return "".join(lines)
    return None


def _hands_step(text):
    """The build script with a ``hands minimize`` line right after its route line (2.0.15): every
    short hand is the lowest rung the network can build, raised only where the routed flow needs a
    faster one. None: nothing to change."""
    lines = text.splitlines(True)
    heads = [l.split("#")[0].split()[:1] for l in lines]
    if any(h == ["hands"] for h in heads):
        return None
    for i, head in enumerate(heads):
        if head == ["route"]:
            # the list is the step's own (no default): every kind
            lines.insert(i + 1, "hands           minimize --allow inserter,fast-inserter,"
                                "bulk-inserter   # every short hand: the lowest rung the network "
                                "can build, raised where the flow needs more (out/hands.txt)\n")
            return "".join(lines)
    return None


def _pole(text):
    """The build script's poles as ``any``: ``cover power --pole any`` and ``floorplan
    --bridge-power any`` (2.0.14), so the coverage step takes the pole the network can build, as
    ``--hand any`` does for hands, instead of the medium pole every template used to name. None:
    nothing to change."""
    lines = text.splitlines(True)
    changed = False
    for i, l in enumerate(lines):
        body, sep, note = l.partition("#")
        words = body.split()
        if words[:2] == ["cover", "power"]:
            new = re.sub(r"--pole\s+\S+", "--pole any", body) if "--pole" in body \
                else f"{body.rstrip()} --pole any"
        elif words[:1] == ["floorplan"] and "--bridge-power" in body:
            # 5.5.2: only a floorplan that lays a bridge; one with none keeps none
            new = re.sub(r"--bridge-power(\s+\S+)?", "--bridge-power any", body)
        else:
            continue
        if new.rstrip() != body.rstrip():
            lines[i] = new.rstrip() + (f"   {sep}{note}" if sep else "\n")
            changed = True
    return "".join(lines) if changed else None


def busy(run):
    """5.5.3: the processes running this run's own ``bin\\fk.py`` (a build, a play's driver, a
    sim game command), as (pid, command line). Their toolkit is ``.toolkit``, which an upgrade
    moves away: a build that loads a module after the move gets the new toolkit's. Windows
    only (the runs live on the laptop); elsewhere nothing is found."""
    if os.name != "nt":
        return []
    me = os.path.normcase(os.path.join(os.path.abspath(run), "bin", "fk.py"))
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
          "ForEach-Object { \"$($_.ProcessId)`t$($_.CommandLine)\" }")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True,
                         text=True, creationflags=0x08000000).stdout
    got = []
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
    # 5.5.2: the commit a tag names, not the tag object's own id
    sha = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", f"{sha}^{{commit}}"],
                         stdout=subprocess.PIPE,
                         check=True, text=True).stdout.strip()
    old = cfg.get("toolkit_sha", "unknown")
    plan = [f"run {run}: toolkit {old} -> {sha}"]
    script = os.path.join(run, "game", "nauvis.build.fkb")
    new_script, changes = None, []
    if os.path.exists(script):
        with open(script, encoding="utf-8") as fh:
            text = fh.read()
        new_script = _script(text)
        if new_script:
            changes.append("report_bom --stock live after the diff")
        sized = _size(new_script or text)
        if sized:
            new_script = sized
            changes.append("size after elaborate (the build counts the n=auto rows)")
        last = _write_last(new_script or text)
        if last:
            new_script = last
            changes.append("write_layout just before apply")
        stops = _stops(new_script or text)
        if stops:
            new_script = stops
            changes.append(f"stop_on {' '.join(STOPS)}, the ones it lacked (no paste with a maker "
                           "whose product reaches no sink)")
        hand = _hand(new_script or text)
        if hand:
            new_script = hand
            changes.append("route --hand any (the lowest hand the network can build)")
        step = _hands_step(new_script or text)
        if step:
            new_script = step
            changes.append("hands minimize --allow inserter,fast-inserter,bulk-inserter after "
                           "route (raised only where the flow needs it)")
        pole = _pole(new_script or text)
        if pole:
            new_script = pole
            changes.append("cover power --pole any, --bridge-power any (the pole it can build)")
    plan += [f"  replace {p} (old kept in .upgrade-{old}/)" for p in REPLACED
             if os.path.exists(os.path.join(run, p)) or p in (".toolkit", "bin", "docs")]
    if new_script:
        plan.append("  game/nauvis.build.fkb: " + "; ".join(changes)
                    + f" (old kept as nauvis.build.fkb.before-{sha})")
    helpers = not os.path.exists(os.path.join(run, "helpers"))
    if helpers:
        plan.append("  helpers/: the template's (the run has none)")
    # 2.0.55: the starter cells, only where the run has none (a player's own cells.fk stays)
    cells = not os.path.exists(os.path.join(run, "game", "cells.fk"))
    if cells:
        plan.append("  game/cells.fk: the template's starter cells (the run has none)")
    # 2.1: the prelude (the everyday kinds, Assembler and the rest), only where the run has none
    prelude = not os.path.exists(os.path.join(run, "game", "prelude.fk"))
    if prelude:
        plan.append("  game/prelude.fk: the template's prelude (the run has none)")
    # 3.0: the routing pieces (Waypoint, Merge, Split), only where the run has none
    routing = not os.path.exists(os.path.join(run, "game", "routing.fk"))
    if routing:
        plan.append("  game/routing.fk: the template's routing pieces (the run has none)")
    kernel_path = kernel_for(sha, kernel)   # before anything moves: a stale kernel stops here
    if kernel_path:
        plan.append(f"  .toolkit/{os.path.basename(kernel_path)}: the router kernel this toolkit names")
    plan.append(f"  run.json: toolkit_sha {sha}" + (f", host_toolkit /home/computah/factorio/fk-v5-{sha}"
                                                     if cfg.get("host_toolkit") else ""))
    if dry:
        return plan
    running = [] if force else busy(run)
    if running:
        raise SystemExit("upgrade_run: the run's fk is busy, so its toolkit stays as it is (run it "
                         "again when they end, or --force):\n" + "\n".join(
                             f"  pid {pid}: {cmd[:160]}" for pid, cmd in running))
    src = os.path.join(run, f".kit-{sha}")
    planned = cfg.get("kind") == "plan"       # 5.5.1: a run made by new_plan_run.py
    claude = cfg.get("player") == "claude" and not planned   # the goal loop's files
    # a pack's or an overlay's docs (template-plan: BASE, FACTS, PRACTICES, examples) over the
    # toolkit's, as new_run lays them
    pack = cfg.get("pack") or cfg.get("overlay")
    _archive(sha, src, ("agent", "fkcore")
             + ((f"kickoff/template-{pack}/docs",) if pack else ())
             + (tuple(f"kickoff/{name}" for name in LOOP) if claude else ())
             + (("kickoff/template/helpers",) if helpers else ())
             + (("kickoff/template/game/cells.fk",) if cells else ())
             + (("kickoff/template/game/prelude.fk",) if prelude else ())
             + (("kickoff/template/game/routing.fk",) if routing else ()))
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
        # 3.0: the pack's own guide (SEABLOCK.md) over the toolkit's docs, as new_run lays it
        shutil.copytree(pack_docs, os.path.join(run, "docs"), dirs_exist_ok=True)
    workers = cfg.get("workers")
    if workers and workers.get("backend") == "claude":
        old_worker = os.path.join(run, ".claude", "agents", "worker.md")
        if os.path.exists(old_worker):
            shutil.copy(old_worker, os.path.join(keep, "worker.md"))
        workers["brief_md5"] = write_worker(run, agent, workers.get("model", "inherit"),
                                            workers.get("brief", "worker-v1"))
    if helpers:
        shutil.copytree(os.path.join(src, "kickoff", "template", "helpers"),
                        os.path.join(run, "helpers"),
                        ignore=shutil.ignore_patterns("__pycache__"))
    if cells:
        shutil.copy(os.path.join(src, "kickoff", "template", "game", "cells.fk"),
                    os.path.join(run, "game", "cells.fk"))
    if prelude:
        shutil.copy(os.path.join(src, "kickoff", "template", "game", "prelude.fk"),
                    os.path.join(run, "game", "prelude.fk"))
    if routing:
        shutil.copy(os.path.join(src, "kickoff", "template", "game", "routing.fk"),
                    os.path.join(run, "game", "routing.fk"))
    shutil.copy(os.path.join(agent, "prompts", f"{cfg.get('prompt', 'core-v1')}.md"),
                os.path.join(run, "AGENTS.md"))
    if planned:
        # its own first message and CLAUDE.md (new_plan_run's), not a live run's; its saves and
        # the old toolkit kept out of its git repository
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
    if new_script:
        shutil.copy(script, f"{script}.before-{sha}")
        with open(script, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(new_script)
    cfg["upgrades"] = list(cfg.get("upgrades") or []) + [
        {"from": old, "to": sha, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}]
    cfg["toolkit_sha"] = sha
    if cfg.get("host_toolkit"):
        cfg["host_toolkit"] = f"/home/computah/factorio/fk-v5-{sha}"
    with open(cfg_path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(cfg, fh, indent=1)
    return plan


TELL = """Tell the player (its next message; a Claude player's INBOX.md):
  Toolkit 1.7 is in: a rebuild keeps what stands. The poles and roboports a build laid stay
  where the new design leaves them room, new ones go only where something new needs them, and
  old ones stay up until the new ones stand, so power and robots keep running (`cover power
  --fresh` lays them all anew). `fk diff` compares the written design with the game before
  `fk apply` pastes it. `fk fresh` also takes up a crafter's old product (and its chest's). `Lab`
  beside a multi-item chest takes its packs by one inserter, and a products belt into chests that
  take anything draws no CLOG. `MinerRow<drill=burner-mining-drill>` mines on the coal its belt
  brings. docs\\STRATEGY.md is what worked in earlier runs; helpers\\ is the place for reusable
  features (its README says how).
  It has 1.6: `n=auto` on a row leaves its count to the build (the new `size` step after
  `elaborate` gives it the fewest machines that meet your targets and asserts; out\\size.txt says
  why each count), and `Bus<belts=4, length, item, load=, tap=>` is the 4-belt bus as a template
  (`net iron1: smelt -> bus.load1`, `net fe: bus.tap1 -> gears`); docs\\LANGUAGE.md has both.
  It has 1.5: `fk plan ITEM RATE` (or `fk plan ITEM --machines N`) sizes a factory before
  you write it, every step of the recipe tree down to the drills; the world line says which pack
  the labs wait for; docs\\examples has compact-mall.fk and the 4-belt bus (bus4.json).
  It has 1.4.2: fk syncs by content (a background fk no longer undoes an edit), the world
  line names ghosts no powered roboport reaches (UNREACHED), no-water flags a dry offshore pump,
  a Literal reads a bare entity list, and `trash` on a requester sends back what it no longer
  asks for. It has 1.4.1: The routed rates in out\\report_rates.txt settle now (its first line says
  so), too-thin names only what runs short of a net's item, and `tier` never lowers a belt's tier
  (unless --downgrade) and allows only yellow unless you add --allow.
  It has 1.4: Machines that stand within 3 tiles of each other are now joined by an
  inserter, not a belt, whenever one machine feeds several (or several feed one): place a
  producer next to what takes its output and the router does the rest. docs\\examples\\early-mall.fk
  is an early-tier mall built that way (24 of its 30 nets are single inserters; 83 belts).
  It also has 1.3: The build can now say what your belts and inserters as laid let through: add
  a line `report_rates` after `route` in game\\nauvis.build.fkb, and out\\report_rates.txt gets
  the routed rates; a too-thin line names a belt lane, splitter or inserter that is too thin for
  what your design asks (a yellow lane carries 7.5/s, a fast inserter 2.5/s). To lay red belts
  where yellow is too thin, add `tier minimize --allow yellow,red` after `route` (`--red 20` caps
  how many). A module placed with rot now turns its whole contents. Details in
  docs\\TOOLKIT.md."""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run")
    ap.add_argument("--sha", required=True)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--force", action="store_true",
                    help="upgrade while the run's fk is busy (a build, a play)")
    ap.add_argument("--no-kernel", action="store_true",
                    help="upgrade without the built router kernel (the run's routes then need FK_NATIVE=0)")
    a = ap.parse_args(argv)
    print("\n".join(upgrade(a.run, a.sha, a.dry, kernel=not a.no_kernel, force=a.force)))
    with open(os.path.join(a.run, "run.json"), encoding="utf-8") as fh:
        planned = json.load(fh).get("kind") == "plan"
    if not a.dry and not planned:      # 5.5.1: a planned run's news is its release note
        print(TELL)
    return 0


if __name__ == "__main__":
    sys.exit(main())
