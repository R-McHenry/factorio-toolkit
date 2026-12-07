# Router 5.0, W15: the words and files that carry the settings

Branch `claude/router50-side-words`, cut from `claude/router50-finish` at `d15d7ba` (W3 in,
nothing of W4 to W14). Built beside W4 to W14; it meets them only at `ladder.Ladder` and
`RouteCtx.ladder_of`. Every figure below that names the suite or the tally is an expectation; what
ran says "ran".

## The surface (Rory has not seen it; the player docs wait for that)

A rung is a setting with a mode, a weight and `accept`. It is written the same way in three
places, the later laid over the earlier rung by rung:

1. **The build script:** `route --ladder "far off, ground weight 2, accept tier, effort 5"`, or
   without quotes `--ladder far=off,ground=*2,tier=accept,effort=5` (`=` and `+` read as a
   space, `*N` as `weight N`).
2. **The `.fk` source:**
   - a body line `ladder: far off, accept tier` sets the module it stands in (the file's own
     body: the whole factory);
   - `ladder fe, mall: width auto` sets the nets and module instances of that body it names
     (a `net each`, a chain, a split net or a bundle: every net of it);
   - on a net's own line: `width auto` and `width off` beside the old `width N`, `lane L|R`,
     and `accept RUNG ...` among `straight` and `hold`
     (`net fe width auto hold accept tier: a -> b`).
3. **The net's design file:** a `# ladder: accept tier` line written by hand. Every write of
   the file keeps it.

The grammar (`fkcore/rungs.py`):

```
settings := setting (',' setting)*
setting  := RUNG part+ | 'accept' RUNG+ | 'effort' N
part     := MODE | 'weight' N | 'accept'
RUNG     := far | count | lanes | branch | ground | width | tier | share | <an inserter's name>
```

Modes: every rung takes `auto` and `off`; `far` also `last`; `count` a whole number; `lanes`
`L` or `R`; `width` a number of lanes as the `width` word counts them (2 is both lanes of one
belt, 4 is two belts); `tier` a belt's name; an inserter `only` (no other type is laid, which is
`handopts`' fixed type).

Choices I made that Rory may want otherwise:

- The statement word is `ladder`, and the settings are the rest of its source line.
- A net file's line is over the net's words in the source (the file is the nearer hand).
- `width N` and `lane L` on a net line are mirrored into the net's ladder (`width` fixed at N,
  `lanes` fixed at L), so `ladder_of(net)` says all of it. A `ladder` line may weigh or accept a
  width the net line fixes; it may not name another (an elaboration error).
- `straight` and `hold` stay pins, not rungs.
- A net whose ladder changes in more than an `accept` is routed again on the next build. A
  change of `effort` alone counts, so `--ladder effort=5` re-lays every kept net once.

## What was built

- **`fkcore/rungs.py` (new).**
  - `parse(text)` -> settings `((rung, mode, weight, accept), ...)`; `text(settings)`;
    `laid(ladder, settings)` (a new `Ladder`); `diff(ladder, base)` (the settings that make it).
  - `routing(ladder)` (the ladder without its accepts) and `accepted(ladder)`.
  - `of_flat(flat)` and `resolve(flat, build, files)` -> `{scope: Ladder}` for
    `RouteCtx.ladders`. A pair `a|b` gets an entry of its own. A net named as a module instance
    keeps the name, and the nets inside that instance get entries so none reads the net's.
  - `own_base`, `used`, `relaid`: the text of a net file's `used` line, and whether a route laid
    under one ladder is laid again under another.
- **`fkcore/lang.py`.** `Net.rungs`, `Module.ladders`, `LadderLine`; `Parser.ladder_line`; the
  net line's `width auto|off` and `accept RUNG ...`. An instance, a net or a module may still be
  named `ladder`, `accept` or `width`.
- **`fkcore/elaborate.py`.** `Flat.ladders` (`""` or an instance path -> settings) and
  `Flat.net_ladders` (net -> settings); `_resolve_ladders` (after `_resolve_bundles`). It
  refuses a name that is neither a net nor an instance of the body, an inserter or belt the
  catalog does not have, and a width or lane other than the net line's own.
- **`fkcore/design.py`.** Three fields of a net file:
  - `ladder`: the designer's line. `write_net(ladder=None)` keeps the one in the file it
    replaces (`ladder_line(path)`); `set_status` and `seed` keep it too.
  - `used`: the ladder the route was laid under, as far as it is not the default with the
    net's own width and lane words.
  - `accepted`: what the router left short on an accepted rung.
  `fk status NET` prints the three.
- **`fkcore/flow.py`.**
  - `route --ladder`; `_ladders(flat, recs, build, factory, lines)` resolves one factory's
    ladders and writes what was read from where into `route.txt`
    (`main: ladder gear: tier accept (its net file)`).
  - `s_route` hands `ladders=` to `route_layout`, takes a pinned net out of `pinned` when
    `rungs.relaid` says so (`stale gear: routed again: its ladder changed (laid under: ...;
    now: ...)`), and writes `used` through `on_net` and `_write_nets`.
  - A net file's ladder line that does not read is said in `route.txt` and left out; the build
    goes on. A `--ladder` that does not read is a `FlowError`.
  - `fk build --fresh` still reads the files' ladder lines (they are settings, not routes).
  - `_route_compile` takes the build's ladder.
- **`fkcore/route.py`** (6 lines in `route_layout`): `ladders=None` now means the ones the
  source writes (`rungs.resolve(flat)`), so a tool or a test that calls `route_layout` alone
  routes under the `.fk` words. A caller that passes `ladders` gets exactly those.
- **`fkcore/ladder.py`** (W3's file; two local changes):
  - `key_part(unit)` names scopes from the unit, as the key names the unit's nets: `"."` is
    the unit's own ladder (named only when not the default), then each scope inside it by its
    relative name. Before, it wrote absolute scope names, so two instances of one module under
    one module ladder keyed apart and stopped being twins, and a net's ladder anywhere changed
    every unit's key through the build scope. At the defaults the part is still `()`.
  - `ladder_of` walks up the net's path in place of scanning every scope (the same answer;
    with a ladder entry per wide net a scan per call was the design's size).
- **`tools/router_tests.py`**: `test_ladder_words` in the module list and the `flow` area;
  `fkcore/rungs.py` maps to `flow`.

## A held ribbon

Nothing had to be built. A `width 4 hold` net through `flow` is held from its first route
(`pin: source`), stands on the next build with nothing searched, and with a belt taken out of
its file it is reported `FAILED` and stays held with the edited carriers.
`tests/test_net_contract.py` `HeldRibbonTest` holds that (ran).

## Done-when, item by item

- **A test per source that the ladder a net is routed with is the one written (build < module
  < net):** ran, green. Each test reads the `RouteCtx` the router ran with (`route.route_ctx`
  wrapped). Build script, module line and net line: `tests/test_ladder_words.py`
  `RoutedLadderTest`. Net file: `tests/test_net_contract.py` `LadderFileTest`.
- **A hand-edited net file with `accept tier` reads accepted on the next build once W13 is
  in:** the half that is mine ran green: the line is read whatever the file times say,
  `ladder_of("gear").tier.accept` is True for that net only, every route stands, the file keeps
  the line and records `used: tier accept`. The half that waits on W13: nothing reads
  `Choice.accept` yet, so no shortfall reads "accepted". See "Left undone".
- **A changed ladder changes the unit's store key and an unchanged one does not:** ran, green
  (`StoreKeyTest`, on `Routed.compiled[unit]["key"]`): five different ladders give five keys,
  the same one twice gives one key, a setting written at its default gives the bare key, twins
  under one module ladder stay twins, a ladder outside the unit leaves its key, and one
  instance's own ladder moves its key and not its twin's.

## Left undone, and why

- **`accepted` waits on W13.** `flow._write_nets` reads `getattr(r, "accepted", None)`:
  `{net: text}` on the `Routed` result. No such field exists; I did not add one to `Routed`
  (route.py is the spine's). W13 can set it from its `Short` rows of reason `accepted`, or
  rename the hook. The test holds the hook with a result made in the test, and says so.
- **Only the hands' settings act today.** `far`, `count` and an inserter's mode and weight are
  read by the search (step 2.3). `lanes`, `branch`, `ground`, `width`, `tier`, `share` and
  `effort` are carried, keyed and recorded, and read by nothing until W13 and W14.
- **`route --try`** does not take the build's ladder (it routes under the source's words).
- **Player docs** (`agent/docs` TOOLKIT.md, LANGUAGE.md) are not written: they wait for Rory.
  `CORE.md`'s grammar section is not touched either; `lang.py`'s header has the grammar.
- **No `fk` command writes a net file's ladder line.** It is a hand edit, as the item says.
- **`design.set_status` drops a file's `pin` line** (it did before this item); not changed.

## For the merge

- `route.py`: one hunk at the top of `route_layout`'s body, and one docstring line.
- `ladder.py`: `key_part`'s body and the tail of `ladder_of`. W13 adds `climb`, `next_rung`
  and `apply` to this file; they do not meet.
- A wide net (`width N` above 1) or a `lane` net now has a ladder entry, so its unit's key
  gains a `ladders` part. Units with such nets are routed once more after the merge and stored
  under the new key. What is laid does not change.
- `compiled.ROUTER` is unchanged (`5.0-integ`): nothing the router lays changed.
- Kernel untouched (`fkroute` 0.5.5). Python-only moves: none.

## Tests

- **New:** `tests/test_ladder_words.py` (13 tests, 0.5 s, ran green).
- **Added to** `tests/test_net_contract.py`: `LadderFileTest` (3), `HeldRibbonTest` (1). The
  file ran green: 43 tests, 1 expected failure as before, 30 s.
- **Rewritten:** `tests/test_state_leaks.py`
  `test_the_ladder_of_a_net_is_its_own_then_its_modules_then_the_builds`: its three `key_part`
  lines now expect the relative scope names (`[".", "n"]` and `["b", "b/n"]` where they were
  `["a/b", "a/b/n"]` twice). Why: `key_part` changed on purpose, see above. Ran green (11).
- Also ran green, since it reads `ladder_of(...).hands`: `tests/test_hand_options.py` (22, 1
  expected failure as before).

## Bench

`python tools\route_bench.py --short`, ran before and after: 19/19 routed and connected, 14/19
at full rate, root shortfalls 3 design-bound and 1 router-bound (alongside), every job's carrier
count the same (21, 39, 37, 27, 18, 18, 54, 4, 19, 43, 33, 54, 220, 191, 151, 214, 184, 25,
120). 4.9 s before, 3.9 s after (run to run noise).

## What the test stage should show

- The tally and the bench: 0 nets and 0 jobs changed by this item. No source in the tally or
  the bench writes a ladder word, and the mirrored `width` and `lane` choices are read by
  nothing.
- `tests.test_compile_once`: green. Its keys are compared build against build, never against a
  written value; a unit with a wide or lane net keys differently than before this item and the
  same on every build.
- Any test that built a `RouteCtx` by hand and read `key_part` with absolute scope names would
  fail; a grep found only the one in `test_state_leaks`, rewritten.
- A `.fk` file with an instance named `ladder` still parses (`ladder = Kind` is an instance); a
  statement starting `ladder NAME` or `ladder:` is now a ladder line. All 147 `.fk` files in the
  worktree parse as before (ran).
