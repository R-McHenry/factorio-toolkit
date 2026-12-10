# 5.0.29: the belt tiers are the build's choice (2026-12-09)

Numbering: this branch was cut from 5.0.26 (ac139f2). While it was being written main took 5.0.27
(the ladder script) and 5.0.28 (ports judged at the top belt tier), so this note assumes 5.0.29.
If another release lands first, renumber it at merge time.

Owner's direction: where a choice matters to the game, the agent makes it, and a missing choice is
an error that lists the options, not a silent default.

**Scripts without `allow=` now fail.** The `tier` step had a default allow list of yellow. A
`tier minimize` or `tier maximize` with no list laid yellow belts without saying that anyone chose
yellow. Now the step stops the build:

```
tier minimize: allow= is required: the belt tiers this build may use, from yellow, red, blue, turbo
(e.g. allow="yellow,red" in a build script, --allow yellow,red in a .fkb or fk command; or tier
yellow, which needs none)
```

This holds wherever the step is called:

- **.fkb or `fk` command:** write `tier minimize --allow yellow` (or `--allow yellow,red`, ...)
  instead of `tier minimize`.
- **Build script:** write `b.tier("minimize", allow="yellow")` instead of `b.tier("minimize")`.
- **`steps.tier(...)` from Python:** pass `allow=["yellow"]`.

To keep a build's result exactly as it was, add `--allow yellow` (`allow="yellow"`), the old
default. The tiers come from `fkcore.tiers.TIERS`.

**`tier yellow` needs no list.** The mode names its tier outright: it lays yellow wherever the
tunnel allows, and the list never changed what it did. Asking for a list there would make the
agent repeat a choice it has already written. `tier yellow --allow ...` is still accepted.

**Callers updated** (same builds as before): `games/redgreen/nauvis.build.fkb` (`tier minimize`
-> `tier minimize --allow yellow`), `tools/corpus.py` (a build with no round names the default
build's `minimize, allow yellow`), and `tests/test_steps.py`. `fkcore/default_build.py`, the
kickoff template, the example build scripts and `test_contract`/`test_script` already named
yellow. TOOLKIT, START and BUILDING say the list has no default. CORE-V2's tier section has the
history.

**Test:** `test_flow.FlowTest.test_tier_without_allow_lists_the_tiers` (a `.fkb` with a bare
`tier maximize` stops with the message above).
