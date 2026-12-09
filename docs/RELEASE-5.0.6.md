# 5.0.6: stages as a cut, and clearer places and seeds (2026-12-08)

## `stage.cut`: a stage from one routed layout

```
stage.cut(layout, flat, cat, *, without=(), only=(), cells=None) -> Cut
```

A stage is cut from one routed layout, with no route run again. It returns:
- `.layout`: every row at its place under its key, with rows cut away marked `dnp=1`. The apply
  tears those down (5.0.5).
- `.left_out`.
- `.starved`: kept makers whose feed or sink was cut away. They are named, where the net used to
  read connected without saying anything.
- `.trees`: a fluid net kept whole though some of its ends are cut.
- `.bill`, `.counts`, `.marked` and `.ok`.

Rules:
- `cells={stack: K}` keeps a Stack's first K cells.
- A carrier stays while it serves a kept driver and a kept consumer. The walk is shared with the
  route step's own `tag_dnp`, as `route.dnp_carriers`.
- The function is pure: it reads and writes no files, and doesn't change the layout it is given.
- The code is in `fkcore/stagecut.py`. `stage.cut` loads it.

Measured on exp10:
- **Speed:** its 13 stages cut in 0.25-0.48 s, against about 2.5 min fresh and about 50 s
  incremental as stage rebuilds.
- **Agreement:** on the rows both have, the dnp marks match exp10's own stage files.
- **Found:** in b4 and b4b, three of boot2's makers have no feed until b5.

`agent/docs/examples/build-stages.py` routes once, cuts three stages, and lays poles per stage with
`power.poles`. TOOLKIT.md has the section "Stages as a cut".

Also: a paired net's stub is cut when no pair on either net is live. This was the old fault where a
paired net whose drivers were all dnp still built a belt.

## Where a Stack lies (exp10 P5-NOTES 11)

`fk check` and `fk explain` now print each placed Stack's box, origin corner, growth direction and
head cell, from the placed layout. `explain` also prints a table of the box at each rot, and on an
unsealed module it lists its instances and their boxes.

## Seeds (exp10 P5-NOTES 9, 12)

- **A seed that blocks an end's hand tile** says which end, and which piece blocks it. The fallback
  no longer lays a seeded net's belt onto one of the net's own machine tiles.
- **An unquoted net path** in `seed` or `unroute` says it needs quotes, and shows the quoted form.

## Measured

- router_tests: 851 of 851.
- spec_status: 0 red.
- Passing: test_stage_cut, test_stage, test_stage_cover, test_dnp, test_script, test_contract,
  test_examples_docs, test_power_tool, test_stacks, test_lang, test_lane_growth_kinds, test_judge.
- Steps golden: identical.

## Known

A sealed module's frame must start at its (0, 0), while `rot` turns parts about the origin into
negative coordinates. So a module with turned Stacks can't be sealed without shifting every `@` by
hand, and the FRAME error's advice ("grow its size") doesn't help. This is under discussion (exp10's
iron line).
