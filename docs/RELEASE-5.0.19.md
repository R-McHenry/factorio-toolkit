# 5.0.19: why a trigger never fired (2026-12-09)

At the end of a play, each trigger that never fired gets one line, in script order. The line names
the tests that held it at its last look, with their values:

```
sim: on head never fired; at 1h00m it waited on: assembling-machine-1>=3 (2), free:fast-inserter>=4 (1: stock 5, owed 4); held: fired:burners (true)
```

- **Failing tests come first.** Passing ones follow after `; held:`, and only when the condition's
  top level is an `and`.
- **Values:** counts; `free:` as `N: stock S, owed O`; `fired:` and `researched:` as true/false;
  `built:` and `stocked:` as `P%`.
- **`or` and `not`:** a false `or` names each part. `not X` shows how X read.
- **Never read:** a trigger whose condition was never read says so.
- **At any end:** a normal end, `--to-end` or until, `fk sim stop`, or an error.
- **Cost:** none. The result comes from the look that already ran, with no extra RCON read.
- **Where it goes:** the play's log, and `sim\play.json` under `"unfired"`. `fk sim read` shows them
  again after the play ends if an earlier read went past them.

Known, unchanged: when two triggers are due at one look, a later trigger's plain-stock and `ghosts`
tests see the state from before an earlier one's paste. Only a `free:` test makes the game be read
again.

Tests: test_sim UnfiredTest (5, including the real runner path to play.json and `fk sim read`).
test_sim_posix, test_settings_only, test_keep_settings, test_examples_docs and test_contract pass.
router_tests: 861 of 861 on the branch.
