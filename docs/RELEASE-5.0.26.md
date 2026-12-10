# 5.0.26: rate feedback that says what the build carries (2026-12-09)

Players pick their next routing step from judge.txt, route.txt's `short:` lines and
report_rates. An investigation of exp10's last build on 5.0.23 found some of that feedback false.
Each fix below is measured on a copy of exp10 rebuilt with the branch (out/avail.json removed, as
the run had none at its build).

**G1, false `unresolved` on a net of two items.** The judge capped a driver's bar at the net's
demand, the sum over every item, and credited it one item's flow. All 6 of exp10's unresolved nets
were this (sci_r/i, sci_g/i, sci_r2/i, steelsm/eg, steelsm/b, steelsm/s1).
- The ask table keeps each item's sums (`AskNet.items`: {item: (supply, demand)}), and a driver is
  graded against its own item's demand. A consumer's design-bound test reads its own item's supply.
- exp10: `verdict: short (379 nets: 0 not routed, 8 design-bound, 0 limited by setting, 6
  unresolved)` is now `... 8 design-bound, 0 limited by setting, 0 unresolved)`.

**G2, zeros in routed report_rates.** A net ending at a module port read `0.000 0.000`: the row
looked for lane nodes a port doesn't have.
- The row reads the port's edge belt as the judge does (`steps._end_nodes`), or the hand that
  stands at the edge. exp10 fe_c1 `0.000 0.000` is now `0.222 0.222`, fe_o2 `8.750 7.500`.
- A net whose consumers ask nothing in the routed solve (starved upstream, or held by another
  input) shows the ask table's figure, marked `*`, with a legend line: kk `0.333*`, pp `0.167*`.
- `fk rates` reads its table the same way.

**G3, `short:` lines that credit a standing hand 0/s.** The hand options keep only the types no
other beats, so a plain inserter that stood was credited 0/s ("gets 0.00/s of 0.02/s by 1
inserter; 1 fast-inserter would meet it").
- A standing hand counts at its own type's rate (`Tap.own_rates`, `Put.own_rates`), and an end
  whose standing hands of such a type carry its flow is met. A search that lays only option types
  never reads either.
- exp10 (the copy with one of fe_start/coal's 8 plain hands taken out, so the route patches it as
  the run did): 5.0.23 said `short: fe_start/f0/m0 gets 0.00/s of 0.02/s by 1 inserter; 1
  fast-inserter would meet it` for 7 machines; the branch says `patched fe_start/coal: 1 -> 8,
  fe_start/d0.d: ~fe_start/coal/b13 extended, 2 belts, 1 inserter; 2 carriers taken up (no end of
  the net needs them now); 21 of 23 carriers kept`. The laid net is the same entity for entity.

**G6, `--allow` caps judged `unresolved`.** The tier and hands steps record an `--allow` list that
leaves a hand kind or belt tier out (`tier --allow yellow`, `hands --allow inserter`), and the judge reads it as a
setting on a net where a connector of that kind is full: a full lane for the tier list, a full
hand for the hands list. Such a shortfall is `limited by setting`. A stated bound still comes first.
- The tier step's default list is `yellow`, so a default build counts it too: a full yellow lane
  reads `limited by setting` (`tier --allow yellow,red` is what lifts it). The golden examples:
  belt-switch 20 unresolved -> 10 unresolved and 10 limited by setting, red-chain 21 -> 8 and 13,
  beacon-cells 4 -> 2 and 2, furnace_column 4 -> 1 and 3, hourglass and corridor_bound 1 -> 0 and 1.
- G1 moved one net the other way: compact-mall's `products` is design-bound (its chest states
  0.5/s of drills; the net's drivers make 0.25/s of drills, which the two-item sum had hidden).

**G10, `net NAME rate=...:`.** It said `expected ':', got 'rate'`; it now says a net has no rate
of its own and that rate= goes on an end, a port or an assert.

**Not changed, G9.** The hands step's `too-thin` checks are worked after held hands are put back
on their committed kind (hands.py builds them from the final kinds). A held plain hand under its
flow gets one: measured on the test_hands gear codebase without out/avail.json (9 hands held, 6
the flow would have changed, too-thin on both nets).

**Docs.** TOOLKIT.md's judge paragraph says when an `--allow` list is a setting, that a two-item
net grades each item on its own, and that fluid ends are not graded for rate (a joined pipe counts
as the full figure). `fk explain NET` is described as what it prints (items, ends, buffers, the
`limited "..."` reason), not as a judge of the route.

**Tests.** test_judge (a two-item driver; an --allow list counts where its kind binds),
test_ports2 ReportTest, test_lanejob StandingHandTest, test_lang (the rate= message); contract
surface regenerated (`AskNet.items`); tests/golden/steps.json taken again (verdict lines only, the
7 cases above). router_tests --full: 866 of 866. test_flow's
`test_the_default_script_builds_redgreen` fails on main 5.0.23 too (a `research-unknown` check
it does not list), unchanged here.
