# 3.9.5: inserters sized for their flow, and flagged where they can't be (2026-11-14)

Rory: "many of the core inserter features never landed. Mainly throughput ... Why isnt the router
placing inserters to fullfill the throughput need or flagging insufficient throughput." The study:
`..\assessment-20261114\INSERTERS.md`. A cable assembler fed a green-circuit assembler through one
fast inserter at 9.61/s needed; the build said so in `out\hands.txt` and nowhere else.

- **Every build counts a link's inserters** (`route._tap_counts`, `_link_k`). The count was off
  whenever no stock was read (every lab, paper and timeline build): one hand per link whatever it
  carried. It is now counted in the best rung the catalog has (the fast inserter) when nothing is
  read, in the best buildable rung when the stock was read (as before), and in the pinned hand when
  the design pins one (`route --hand inserter`, which the `hands` step never raises;
  `route_layout(pinned_hand=)`, set from `--hand`). A sink chest with a `rate=` is sized at no more
  than its rate.
- **A mall keeps one hand a link** (`route._mall_makers`): a mall chest (no `rate=`, several
  products stored) takes one hand's worth (`_flow`), and the machines whose products only reach
  mall chests run as fast as it empties, so their links are not sized. Rory's compact mall (one
  inserter on every link between makers) builds as before; a line into a chest of one item is
  sized.
- **The count is in the compile key** (`unit_parts`'s `sizing` part, only for a unit with a link of
  more than one hand, so every other unit keys as before): a sealed unit stored at one hand a link
  is laid again once, and stored at its new count. Routes outside sealed units that a build keeps
  (`--only stale`) keep their count until `--again` or `--fresh`.
- **`hands` flags what it can't fix:** a `too-thin` check per net whose hands carry less than their
  link needs at the rung they end on (the ones it tops out, the pinned ones, and long-handed ones,
  which it judged nowhere before), with the ratio and the way out (a second hand, `hands --allow
  ...,bulk-inserter`, hand-size research). `stop_on too-thin` can now stop a build on it.
- **`hands` judges a link, not a hand** (`hands._shared`): the hands of one net into or out of one
  machine share its flow. The required flows have no capacities, so the first hand along a belt
  took it all and looked short while the second stood idle.
- `hands maximize` reports what the top rung still leaves short (it said nothing).

Measured on the timeline's lay16 layout (the committed one, every link one hand): `hands` now gives
158 `too-thin` checks (0 before) and names 18 long-handed hands that carry less than they need (up
to 3.48/s asked of 1.20); the worst are the grove cells' cable->circuit links at ratio 3.85. A
rebuild asks for 3 fast hands on each of those (4 would carry it; `TAPS_MAX` is 3) and re-lays the
cells whose key changes; how many fit was not measured, and what is left short stays a check.

Tests: `test_hand_sizing` (new: counted with nothing read, a stored unit re-laid, one-hand units
keep their key, the mall, too-thin checks, long-handed), `test_route_taps` (nothing read sizes in
the fast inserter; a pinned hand in itself; the test keeps its stock to itself), `test_circuits`
(a guard's hands named by net), `test_compiled` (the locked-entry test pins its hand), `test_route` (spm10 reads each net's `routed` line: mall_out now also takes a `group` retry, and still connects 20 of 20). Docs:
TOOLKIT.md (hands, too-thin), EXAMPLES.md's summary lines for the examples whose links grew,
`furnace-column` on a 33x41 plot (its box takes 3.24 plates/s: two hands). No ROUTER bump: the
key's new part re-lays only the units it names.

# 3.9.3: the sim holds what it can't paste, and says so (2026-11-14)

Rory, on 3.9.1: "Doing nothing when pasting on top of something already there does qualify as just
plays the build. It is a requirement for sure when pasting that it not silently mismatch. It should
not block either though."

- **`fk sim play` holds a row with something else on its tiles again** (3.9.1's `over_foreign`
  is gone), **and prints one `MISMATCH` line per held row** under the paste's line: the row,
  what stands there, whose it is (`MISMATCH base/m0 (assembling-machine-2 at 2.5,2.5):
  wooden-chest stands there, placement kit; held, not pasted`), up to 12 and a count. The rest of
  the paste goes; nothing blocks.
- **FAIR-PLAY:** removing cliffs by script is not fair play.
- `surface.py` no longer calls the alert reminder's default "open with Rory".
- Checked: `python -m unittest tests.test_sim`.

# 3.9.4: the side-load move is out again (2026-11-14)

Rory: "A move that does sideloading is just a patch fix", and "we need to fix that franken build
and get the router corrected". The lane router of PLAN-4.0 part N (`docs\DESIGN-LANE-ROUTER.md`;
`fkcore\lanesearch.py` and `native\fkroute\src\lane.rs`, merged unwired at `225afb0`) is where a
side-load comes from: a row of the one lane physics table (`lanephys`), not a move written into
the old tree search. 3.9.0 and 3.9.2 added a `side` move to `steiner` and the kernel instead,
which is a second side-load rule beside the table.

- `fkcore\steiner.py`, `native\fkroute\src\grow.rs` and their tests are as they were at 3.8.1
  (`eade87c`), and so are `lab-kxm`, `routing.fk`'s `Merge`, and EXAMPLES, LANGUAGE and STRATEGY.
  Kernel 0.4.3 is 0.4.0's search rebuilt. `tests\test_side_join.py` is gone.
- What still side-loads is what did before 3.9: a new driver patched into a standing route
  (`route._patch_net`, since 2.0).
- Next: `claude/40-lanes2` (held 2026-11-09, WIP `7bf34ae`) wires the lane search into routing.

# 3.9.2: every branch may side-load (2026-11-14)

Rory: "most belts arent carrying 7.5 though so why is that a limitation", and "the system that
I worked hard to build supports this and the reason it didnt land just now is that you
intentionally added blocking code that prevents it". He was right. 3.9.0 let only a machine's or
a drill's branch side-load, and sent every branch from a module port back to a splitter. That
sorted branches by where they came from, not by what they carry.

- **The port limit is gone** (`steiner._step` is the plain A* again, and so is the kernel's
  `step`; kernel 0.4.2). A net that carries more than one lane is already routed a lane at a time
  (`width 2`, route's join routes). So a net that reaches a tree carries at most one lane, and a
  side-load can't overfill it.
- **Merges between ports now side-load:**
  - `test_route`'s two and three smelter rows: `0 merges, 1 splitters`, every pair connected,
    no SPILL;
  - `Merge<a, b>` (`routing.fk`): `b` side-loads onto `a`, and its comment says so.
- `lab-kxm` was regenerated (mix: 6 of 6 pairs connected, no SPILL). The `library-lines` and
  `red-chain` quotes in EXAMPLES moved by 1 and 7 entities.

# 3.9.1: the sim pastes the plan as written; rules out of the comments (2026-11-14)

From a rules scan (`..\assessment-20261114\RULES-SCAN.md`).

- **`fk sim play`'s `paste` and `place` lines take what stands** (`Sim._engine` passes
  `over_foreign=True` to `apply.paste_at`). Before, a pasted row on the kit's tiles, or on another
  placement's, was held and left out, and the only trace was "N held by what stands there". The
  sim plays the build as written and reports what the game did.
- **Comments:** the MISMATCH notes in `apply.py`, `sense.py` and `placements.py` describe what the
  paste does instead of quoting it as a rule; `upgrade_run.py` no longer says it needs anyone's
  approval.
- **Docs:** `examples\belt-switch.fk` and `prompts\lead-v1.md` lose two lines attributed to Rory
  that no message of his backs.
- Checked: `python -m unittest tests.test_sim` (20 tests).

# 3.9.0: side-load joins in the router (2026-11-14)

Rory: "The side load merge especially is not something the player is supposed to have to do at
all. The router should be smart enough to use one when multiple sources go to one sink ... I
really dont want to hack them into the router as special cases if possible. It should be able to
just happen from going from an a->b stage to an a->b, c", and "Both options seem to me like they
should be valid ways to build the staged base (dnp, vs multiple builds that have the previous
overlapping parts pinned)".

## What the router did before

One net grown over three builds: `a -> b`, then `a -> b, c`, then `a, d -> b, c`
(`tests/test_side_join.py`).

- **Grown, build by build:** this already worked. `c` forked off the standing belt with one
  splitter (30 of 31 carriers kept), and `d` side-loaded onto it (36 of 36 kept). The patch
  (`route._patch_net`, `_Patch.in_roots`) has joined a new driver by a side-load since 2.0.
- **Routed once, with the later ends `dnp`:** stages only added (`route.tag_dnp` leaves exactly
  `a -> b` live), but the fresh route merged `a` and `d` in a splitter (`1 merges, 1 splitters`).
  The merging (reversed) tree's only way for a branch to join was a splitter cut into a straight
  belt.

## What changed

- **A new start in the tree search, `side`** (`steiner._side_starts`, and `side_starts` in the
  kernel's `grow.rs`). In a tree laid reversed (several drivers merging toward one end), a branch
  may also leave a straight belt from either side. Laid reversed, its last belt points into that
  belt's side and side-loads onto it, with no splitter. It is never offered onto a curve (a
  second input would straighten it), an underground piece, or a sink's belt, and never in a
  forward tree (a belt can't branch sideways). It costs the branch's belts and nothing more, so
  the search takes it wherever it is the cheaper join. The splitter merge is still there for the
  search to choose.
- (Taken out in 3.9.2: a side-load took only a machine's or a drill's branch, and a belt port's
  branch went back to a splitter.)
- **The tree has a fourth move, `("side", side, straight child, side child)`**, kept by
  `states`, `_attach` and `_detach`, the kernel's `Mv::Side` / `How::Side`, and the native tree
  encoding (kind 3). It lays no splitter, so it counts and costs nothing beyond its belts.
- **The same three builds routed once now come out `0 merges, 1 splitters`:** the fork to `c`,
  plus `d` side-loaded onto `a`'s belt. That is the grown result, so the two ways of staging one
  net end the same.
- **Kernel 0.4.1** (`native/fkroute`, `fkroute.pyd` rebuilt). `FK_NATIVE=check` runs both
  searches on the new tests, and they agree.
- **Docs:**
  - `LANGUAGE.md` says how drivers and consumers join a net.
  - `STRATEGY.md` says a new factory joins the net that carries its item (an inserter off the
    belt, or a fork), more supply is one more driver (a side-load), and the two ways to stage a
    net end the same.

## Known limit

A side-load puts the whole joining branch on one lane of the belt it joins. Branches from belt
ports never side-load, but the search doesn't weigh flows: a branch collecting several machines
that together make more than a lane (7.5/s on yellow) can still side-load where that is cheaper.
The build's rate checks (`short-feed`) report what that costs.
