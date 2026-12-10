# v5: the Factorio toolkit (development)

For sessions that work on the toolkit.

## What is where

- **The spec:** SPEC.md (the contract) and `..\assessment-20261209\ORIGIN-SPEC.md` (cells,
  origins and edges). CORE.md and CORE-V2.md are read only for what SPEC.md carries over by
  reference: the layout format, the invariants, the named-paste rule and the lane physics table.
- **`fkcore/`:** the core.
- **`agent/`:** what players get. `prompts/` holds the briefs (lead, worker, single player) and
  `docs/` the player docs.
- **`kickoff/`:** new runs (new_run.py, kickoff-v1), the player loop (claude_loop.py,
  claude_hook.py) and live upgrades (upgrade_run.py).
- **The rest:** `scenario/fk-play` (the lab), `tools/laptop_server.py` (a test server), and
  `games/` (paper games).

## What players get

- **FAIR-PLAY.md:** the game's rules, the only rules a player is given.
- **STRATEGY.md:** advice with reasons.
- **TOOLKIT.md, LANGUAGE.md and EXAMPLES.md:** how the toolkit works.
- **The briefs** point to these docs and give facts and tips, never rules or blockers.

A change to the game's rules goes in FAIR-PLAY.md and nowhere else.

## Building it

- **Main is where work comes together.** This folder stays checked out on `main`. A branch left
  unmerged drifts: 3.0 sat on its branch for a week and never reached main. Release numbers are
  assigned on main at merge time, and `..\STATE.md` says where main stands. A deploy from a commit
  (with its sha recorded) can be traced; one from a dirty tree can't.
- **Start of a session:** `python tools/branches.py` prints main's version, every branch with
  commits not on main, dirty worktrees, and whether STATE.md is older than the last tag.
- **Core ideas:**
  - a net is a declared object (name, items, drivers -> consumers), and machines join nets;
  - one source owns every tile;
  - the only tool write is a named paste;
  - checks warn, never gate;
  - each tool consumes the previous one's output;
  - power is its own step.
- **Versioning:** releases are the only version numbers. A feature keeps a name until it ships. Each release gets a
  `vX.Y` tag and a `docs/RELEASE-X.Y.md`.

## The game

- **Game calls:** take 5 s at most, and after a cancelled remote call, kill what it started. The
  host's CPU is shared with the server, so heavy compute stays on the laptop, and toolkit tests
  run on a laptop server (`tools/laptop_server.py`).
- **RCON and the console:** never register handlers or commands through them; it once made every
  save unjoinable.
- **DeepSeek:** never read its reasoning (session.jsonl, dsh-home, .ggc-transcripts).

## Working here

Keep the work rolling and report afterwards, with numbers.
