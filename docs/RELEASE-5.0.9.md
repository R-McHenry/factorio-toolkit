# 5.0.9: a recipe swap re-lays its input hands; Literals keep their circuit settings (2026-12-08)

## A recipe swap re-lays every input hand (exp10 finding 15)

5.0.8 read the hands once, after the recipe write. An inserter already swinging toward the old
ingredient finishes its pickup a few ticks later, so that read saw an empty hand. exp10's lab maker
then stood with an iron plate in its hand, and research stayed at 0%.

The change:
- **What is re-laid:** when a paste changes a crafter's recipe, every input inserter that drops into
  that crafter is ordered up and laid fresh, whatever it holds, so timing no longer matters. Robots
  carry any held item; no script moves an item.
- **What is not:** output hands, and a burner's fuel hands.
- **A game fact found doing this:** after a recipe write, an empty hand mid-swing reports no
  `drop_target`. Input hands are found by their drop position too.
- **The old read** is kept only for an upgrade that keeps its recipe.

Checked on a laptop server: on 5.0.8 no hand was re-laid; on 5.0.9 both were, and the maker ran. The
test couldn't make a hand pick the old item late, so exp10's exact stall wasn't reproduced; the
re-lay is what is proven. exp10 now swaps recipes in two steps of its own, so this is a safety net.

## JSON Literals keep control_behavior (exp10 finding 16)

- **Kept:** a listed entity's `"control_behavior"` becomes its `cb` raw settings, and other game
  fields become `bp`. Both reach the `.fkp` and the blueprint. Before, every key but a few was dropped
  without a word.
- **Reported:** keys the build writes itself (`tags`, `wires`, ...) are dropped with a
  `literal-dropped` check line naming the entity.
- **`set LIT.NAME: cb.KEY=VALUE`** sets a Literal's named entity, and a name that matches nothing gets
  a check line.
- **A Literal's own settings are restored from its file each build,** so a changed or removed `set`
  is laid again from the source. Before, the old value stuck.
- **Open:** a whole-instance `set am: cb...` against a field the file already sets differently keeps
  the file's value, with a "set twice" line. Whether the source should win instead is undecided.

## Tests

- **Faster runs:** seven more test modules that paste with no game behind them give up a game read
  at once. 5.0.8's read after the paste waited the 180 s `FILE_WAIT`, and `test_circuits` hung.
- **Passing:** test_stale_hands (10), test_literal_cb (3), test_literal, test_literal_settings,
  test_circuits, test_open_circuits, test_contract, test_apply and test_paste.
- **Router suite:** 861 of 861 on each branch.
