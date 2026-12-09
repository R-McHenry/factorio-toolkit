# 5.0.21: fired:X+TIME, and stop/warn trigger actions (2026-12-09)

These come from exp10's asks on 5.0.20.

**Same-look `fired:` is not new.** Since 4.0.22, the triggers due at one look have been tried in
script order. A trigger later in the script sees X as fired in X's own look. 5.0.18 added only the
`free:` re-read. Plain `fired:X` is unchanged, and TOOLKIT.md now says how ordering works.

**`fired:NAME+TIME`** (e.g. `fired:sw_req+10s`, `+1m`, `+600`) holds once at least TIME of game time
has passed since NAME first fired. Looks are 10 s apart, so `+10s` fires at the next look. The time
survives a resume from a checkpoint.

**`stop "REASON"`** is a trigger action that ends the play in that look. It prints `sim: stopped by
NAME: REASON (at 0h10m)`, and the game stays paused with the planner up, exactly as `fk sim stop`
leaves it.
- **Later actions:** none run, neither the trigger's own later actions nor later triggers at that
  look.
- **play.json:** `status` is `stopped`, the same as a user stop. A new `stop` field says `by`
  (`trigger` or `fk sim stop`), with the trigger, line, reason and tick.
- **`fk sim read`:** it ends with the reason.
- **Also unchanged:** the never-fired report still prints, and the runner exits 0.

**`warn "TEXT"`** prints `sim: WARNING from NAME: TEXT (at ...)`, and the play goes on. With `repeat`,
it warns each time it fires.

The text of `stop` and `warn` runs to the next `;` and can't contain `#`.

**Tests.** test_sim PlayAssertTest (6). test_sim_posix, test_settings_only, test_keep_settings,
test_examples_docs and test_contract pass. router_tests: 861 of 861 on the branch.
