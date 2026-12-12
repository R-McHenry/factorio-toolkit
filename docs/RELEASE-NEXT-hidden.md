# VERSION: what a build reads, said (2026-12-12)

Five places where a build depended on something the player neither wrote nor saw, from the
pass in `assessment-20261212\HIDDEN-FRICTION.md` (outside v5).

**Changed, and what to write**

- **A step refuses an option it does not take** (B16). Every option was taken and most went
  unread: `place --keep pinned` and `run_models --stale` did nothing, and a misspelt `--alow` ran
  as if absent. Now the build stops on the line, naming the options the step takes
  (`fkb.OPTIONS`, `fkb.check_opts`). Write `place` and `run_models` bare; every shipped script,
  example and template is. `cover power` / `cover robots` are not checked yet (their options are
  being rewritten with SPEC part 16).
- **Saved steps survive reading the same game again.** `out\force.json` and `out\avail.json`
  carry the tick they were read at, so every `fk diff` or `fk apply` made every saved step miss and
  the next build ran whole. They are now keyed by what they read, without the tick.
- **A build says which inputs changed**: `saved steps: inputs changed since the last build:
  source (a.fk); hands`. The last build's inputs are in `out\steps\inputs.json`.
- **The learned overlay is keyed where the catalog reads it** (`learned.path`: `FK_LEARNED`, else
  `learned.json` where fkcore runs). The key used to hash `out\learned.json`, which nothing reads,
  so an edited overlay could be missed.
- **The compile store and the route failure memo are keyed by the toolkit's code**
  (`compiled.router_key()`, `route._code_key()`), not only by the hand-raised `ROUTER` /
  `MEMO_VERSION`. After a router change, stored units are laid again once and failed nets are
  searched again, so a warm build lays what a cold one does (U1). The first build after any
  toolkit change routes in full.
- **In a planned run, game commands go through `fk sim game`** (`fk.planner_game`): `fk paste`,
  `fk research NAME`, `fk apply` and the rest wait while a play runs, instead of changing the
  play's game unseen (5.6.1 sent them straight to the planner). `fk lua` goes through with the
  line saying the play's checkpoints do not know what it changes. A chunk passed on stdin reaches
  the planner as a file.

**Tests**

`test_step_options`, `test_step_inputs`, `test_code_keyed_stores`; `test_agent_kit`
PlannedRunTest checks the planner path.
