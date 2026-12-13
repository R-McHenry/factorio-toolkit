# v5: the Factorio toolkit (development)

For sessions that work on the toolkit.

## What is where

- **The spec:** the design is `C:\fk\SPEC.md`, in the fk project (SPEC.md here points at it).
  SPEC-5.md is the 5.x prototype's spec, which
  the tests name; PROTOTYPE.md lists what the prototype does not meet.
- **Where it stands:** STATE.md.
- **`fkcore/`:** the core. `tests/` and `tools/` beside it.

## Building it

- **Main is where work comes together.** This folder stays checked out on `main`. A branch left
  unmerged drifts: 3.0 sat on its branch for a week and never reached main. Release numbers are
  assigned on main at merge time, and STATE.md says where main stands. A deploy from a commit
  (with its sha recorded) can be traced; one from a dirty tree can't.
- **Start of a session:** `python tools/branches.py` prints main's version, every branch with
  commits not on main, dirty worktrees, and whether STATE.md is older than the last tag.
- **Core ideas:**
  - a net is a declared object (name, items, drivers -> consumers), and machines join nets;
  - one source owns every cell;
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
