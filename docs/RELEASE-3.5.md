# 3.5.0: a paste that behaves like the player's (2026-11-12)

The paste track of `assessment-20261112\PLAN-PASTE.md` (P0-P4), from the bootstrap's friction:
three paste paths with three rule sets, drills that went stale, a hand-built T1 under a T2 that
never upgraded, and a MISMATCH refusal with four ways out. Branch `claude/68-paste-engine`; the
measurements are in `docs\notes-68-paste.md`, the tests in `tests/test_paste.py` (28, joins the
merge set) and the changed `tests/test_placements.py`, `test_own.py`, `test_circuits.py`. Merge
set on the tree merged with 3.4.4: 681 tests OK (29 skipped). On a laptop server (`python
tools/paste_probe.py engine`, 2.1.24) every case of the notes' "The engine on a laptop server"
holds: a lab block pasted twice places 0 and writes 0, an asm-1 holding 10 plates upgrades to
asm-2 with the 10 plates, a T2 over a foreign T1 is held with one line and upgraded after
`fk own`.

## One classifier, two executors (`fkcore.paste`, `fkcore.apply`)

Every design row in scope gets one verdict against what stands, from the diff before the paste:
`same`, `new`, `settings`, `rotate`, `upgrade`, `replace`, `clear`, `refuse` (held: foreign),
`stuck` (the lab only). The apply line counts them: `paste: 40 same, 2 settings, 1 rotate, 1
upgrade`. The fast-replace groups and boxes come from the game (`fkcore/data/replace-groups.json`,
299 entities, 2.1.24 with Space Age).

- **Settings are written where the entity stands.** A drill, pumpjack or offshore pump takes no
  settings from a paste (measured): a Lua writer sets the control behaviour after it
  (`get_or_create_control_behavior`). A drill's new condition reports `written ... by Lua, a paste
  writes none on a mining-drill`, and nothing is ordered out (3.4: ordered out and laid again). A
  ghost with old settings keeps its ghost: the paste writes them on it.
- **Turned carriers are turned.** A belt, an inserter, a splitter's half turn, an underground's
  reversed flow: a direction write (Rory 11-12: rotating and configuring remotely is fair play).
  Only what no write reaches (a splitter's quarter turn, the other underground end) is replaced.
- **On the lab, upgrades keep their contents.** `create_entity{fast_replace=true, spill=false}`
  for the same box, `spill=true` for a splitter over belts (the belt's items move onto it); the
  T1 is no longer destroyed and placed new. A ghost that would not revive is named before the
  unmark removes it, and an upgrade or deconstruction mark nothing will carry out is a `stuck`
  line.

## `fk paste` on the engine (P3)

The pasted rows are a design of their own (`placements.paste_surface`) applied like a build's
(`apply.paste_at`): diff, verdicts, upgrades, turns, settings, the wire pass, and on a free
surface the revive and fast-replace. Its rows are the toolkit's under `paste/<id>`; the rest of
the own record is foreign to it, so a paste never takes up the base's entities. Pasted twice at one
origin it places 0 and writes 0 (`paste: 2 same`); a row the file dropped is taken up.

## Foreign things: friction with two ways out (P4)

Rory 11-12: things outside the design in the way cause friction, and the fix is to adopt or take
ownership. The MISMATCH refusal and its four commands go; a foreign entity on a design row holds
that row and gets one `foreign` line naming the area and two commands:

- **`fk adopt AREA --write`**: it becomes source. A foreign machine of the row's group and size
  (a hand-built assembling-machine-1 under a designed -2) is written into the instance's line as
  its building (`machine=assembling-machine-1`): the next build mates it and lays nothing. An
  instance with more than one machine is not rewritten. Carriers stay `--into FACTORY/NET` (P5).
- **`fk own AREA`**: it becomes the toolkit's (own rows under `owned/X_Y/`; their `last_user` no
  longer makes them foreign). The next build mates, upgrades, replaces or takes it up.
- **`fk build --over-foreign`** (and `fk paste --over-foreign`) does the `fk own` for one build;
  `stop_on foreign` holds the whole paste (`stop_on mismatch` still works).
- **`fk build --hold`**: make-before-break, from fk-sim's `replay.hold_gone`. The toolkit's
  dropped carriers whose tiles no new row needs stay up while the new rows in their nets are
  unbuilt (`out\held\<surface>.json`); `fk wait built` orders them out once nothing is left.

## Docs

TOOLKIT "Placements" (foreign things, adopt or own) and the build section (what a paste does to
what stands); EXAMPLES chapter 14 (the foreign section replaces the mismatch one); START's chapter
list. FAIR-PLAY already had Rory's 11-12 line on rotating and configuring.
