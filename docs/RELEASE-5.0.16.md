# 5.0.16: base pastes that keep the settings that stand (2026-12-09)

**The problem.** With 5.0.14's settings-only triggers, a cumulative base chain fought them:
- a stage file carrying the new settings switched a maker before its research;
- one carrying the old settings switched it back after the trigger.

**The words.** `paste FILE @X,Y as NAME keep-settings`, in a play, a trigger, or `fk sim paste`,
with `apply.paste_at(..., keep_settings=True)` underneath.
- **Rows that stand as this placement's own:** same entity, position and facing, built or a ghost.
  Their settings are left as they stand: nothing is written, they are not counted as changes, they
  get no recipe-swap note, and they are left out of the blueprint where the file differs.
- **Everything else is a normal paste:** it places new rows with their file's settings, orders out
  what the file lacks, upgrades, re-lays turned rows, and runs the wire pass and the bill.
- **The report line:** `keep-settings: 2 standing rows' settings left as they stand (boot/m0 recipe
  copper-cable, file has iron-gear-wheel; ...)`.
- **Combinations:** with `settings-only` it is refused. With `over` it is allowed, and only this
  placement's own rows keep their settings.
- **Records:** a kept row keeps the settings signature this placement last wrote, so a later plain
  paste sees a difference and writes it. The signature does not cover the recipe; the live diff
  catches recipe changes.

**So a play is written:** the base chain pastes `keep-settings` to add and remove pieces, and every
switch on a standing maker is a settings-only trigger.

**Live check** (`fk sim` from exp10's start.zip):
- a trigger switched a maker to copper-cable;
- a later `as base keep-settings` stage, whose file still said iron-gear-wheel, added a new maker and
  ordered nothing out;
- the switched maker stayed on copper-cable.

**Also in this release:** the contract surface records 5.0.15's `kept_seeds` argument to
`steps.route`.

**Tests:** test_keep_settings (8), plus test_settings_only, test_sim, test_apply, test_paste,
test_examples_docs and test_contract. router_tests: 861 of 861 on the branch.
