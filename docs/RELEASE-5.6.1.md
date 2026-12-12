# 5.6.1: causes, not messages (2026-12-12)

(The tag `v5.6.0` holds only the removal of `tests\test_exp11_friction.py`: its commit went out
without the rest. This release is the change.)

5.5.1 to 5.5.4 answered a planned run's friction, several of them with a message around the
cause. This release removes the causes.

**Changed, and what to write**

- **The planner starts at full speed** (`game.speed` 1000, as fast as the machine allows). It ran
  at real time until a plan's `speed` line, because a server save keeps no speed. A plan that
  wants real time says `speed 1`. The line 5.5.3 added to a play's first line about speed 1 is
  gone.
- **An upgrade never edits a run's own files.** `kickoff\upgrade_run.py` replaces the toolkit,
  `bin\`, `docs\`, the brief, `CLAUDE.md` and `launch.json`, and records the commit in `run.json`,
  and nothing else: no build script edit, no file added to `game\`. A design or build script the
  new toolkit no longer suits breaks its build, and the build says what to write. It refuses while
  the run's `fk` is busy or a play runs in its planner (`--force` goes ahead).
- **In a planned run every `fk` game command runs on the planner** (`fk stock`, `fk lua`,
  `fk look`, ...), as `fk sim game` does; with the planner down it says `fk sim start`. 5.5.1
  refused them with a line naming `fk sim game`.
- **A build removes the last build's `out\judge.txt` when it starts**, so one that stops before
  its judge leaves no verdict to read. A stopped build's last line is `verdict: none (the build
  stopped: REASON)`; the error goes to stderr once. 5.5.4 appended a line to the old file.

**Fixed**

- One rule for a relative `--file` (`fkcore.sim.player_file`: `game\` first, then the folder the
  player stands in), used by a play's `game lua --file`, `fk sim game lua --file` and `fkcore lua
  --file`. 5.5.1 had copied it into the run wrapper.
- A game command's output in a play's log keeps its lines: research says each tech it did not
  queue on its own line. 5.5.3 had raised the cut on the one flattened line from 200 to 4,000
  characters.
- A paste's ordered-out names come from `placements.paste_key`, `paste_head`'s inverse, not from
  slicing the key text.

Tests: `test_upgrade_run`, `test_agent_kit` (`PlannedRunTest`), `test_build_stopped`,
`test_play_lines`, `test_cut`, `test_inspect_far`. Tests of the retired upgrade edits are gone
(`test_cells`, `test_limits`, `test_size`, `test_upgrade_run`).
