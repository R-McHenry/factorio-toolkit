# 5.5.1: a planned run's own wrapper and upgrade (2026-12-12)

Three faults in a planned run (`kickoff\new_plan_run.py`), seen in the kickoff's rehearsal.

- **`fk sim game lua --file F`** reads a relative `F` from `game\`, else from the folder you
  stand in, as `agent\docs\TOOLKIT.md` says. The run wrapper read it from the folder you stand
  in, so `q.lua` in `game\` ended in a traceback from the run folder.
- **No "no game link" lines in a planned run.** A run with no live game (`run.json` `kind`
  plan, or a local run with no link settings) polls no chat or alerts after a command, so the
  line `poll: skipped, no game link (... rcon.pw)` is gone. A command that needs the live
  game (`stock`, `lua`, `look`, `lab`, `apply`, `wait`, `material --live`, ...) stops with
  `fk CMD: this run has no live game; its game is the planner: fk sim game CMD ...`.
- **`kickoff\upgrade_run.py` on a planned run** keeps it a planned run: the overlay's docs
  (`BASE.md`, `FACTS.md`, `PRACTICES.md`, `examples\`) over the toolkit's, the plan's own
  `CLAUDE.md` and first message, no goal loop files, and `.upgrade-*/` in its `.gitignore`.
  Before this it laid a live run's `CLAUDE.md` and `launch.json` and dropped the plan's docs.

Tests: `test_agent_kit` (`PlannedRunTest`), `test_plan_kickoff`
(`test_an_upgrade_keeps_a_plan_run_a_plan_run`).
