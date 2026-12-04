# 4.2.0: `Void`, a buffer that can only be dumped into (2026-12-03)

Rory, 2026-12-03, asked how the language should voice the measured void drop (4.1.2): "yes, it can
probably be pretty simple and look like a special buffer that can only be dumped into".

**The kind.** The prelude has `kind Void = Chest<void>`.

```
v = Void @(20, 10)                  # on a lava tile, or empty space off a platform's edge
net waste: crusher -> v             # Void<item=stone> takes only stone
```

- **Nets and hands feed it.** It is laid out and routed as a 1x1 chest, with a wooden chest's
  footprint, so the router brings a belt and an inserter to it as to any chest.
- **It is never built.** `route.tag_dnp` marks its chest `dnp` (do not populate) on every build.
  Its belt and inserter stay live, so the paste lays them and not the chest. The inserter drops
  onto the bare tile under the chest.
  - **On lava or lava-hot,** or on empty space off a platform's edge, the game destroys every item
    at the hand's full rate (4.1.2).
  - **On a platform,** the foundation is laid for built entities only, so the Void's tile stays
    empty space.
- **The model takes it as an unlimited sink:** `sink`, no drain, and any item unless `item=` says
  which. It never fills, so there is no `CLOG`, `no-limit` or `SHARED_SINK` for it.
- **Nothing takes from it.** A net it drives is `cannot-carry`, with "it is a Void, where items are
  destroyed: nothing takes from it".
- **It takes `item=` only.** `rate=`, `limit=`/`bar=`, `chest=`, `request=`, `max=` and `trash=`
  are refused, because it is never built and never fills.

**The checks:**

- **Terrain (floorplan):** a Void is meant to stand on the terrain's blocked "other" ground (lava
  is there), so it never gets `on-water-or-cliff`. On plain ground, water or a cliff, it gets
  `void-ground` instead: the hand would drop one item there and stop.
- **Hand files:** a `void X Y` line is the same end, with no entity. An inserter dropping onto that
  tile is meant, so `fk hand check` gives no `VOID` line for it. With the world read
  (`fk hand GAME check`), `VOID-GROUND` says when that tile keeps items after all (plain ground,
  water). An inserter dropping onto lava or platform space with no `void` line still gets `VOID`
  (4.1.2).

**Lab check** (2026-12-03, a copy of the swarm base, toolkit from this branch):

- **The design:** `fk lab voidlab` built an infinity chest of iron plates, a belt, and two Voids
  (`Void` and `Void<item=iron-plate>`) on the lab surface. The diff said `dnp 2, ok 17`: the two
  Void chests were laid out and not pasted, and their fast inserters stood beside the empty
  tiles.
- **The run:** with those two tiles set to lava (lab scaffolding) and 2,000 plates in the chest,
  one game minute destroyed 337 plates. 20 were left on the belt, 3 in hands, and none on the
  ground. Every inserter stayed working. The Voids took all that the one inserter loading the belt
  brought.
- **Hand files, live:** a hand file of that inserter with a `void` line checked clean against the
  world. Without the line it was `VOID ... drops onto lava`.
- **Paper Vulcanus** (tests/test_void_end.py): a lava strip in a terrain file, an infinity chest
  on ground and a Void on the lava. The route ends in an inserter beside the Void, dropping onto
  it. Only the Void's chest is `dnp`, and there is no terrain line. The Void moved onto ground gets
  one `void-ground` line.

**Not changed:** `fk hand dump`/eject of a built design writes what stands, and a Void has
nothing standing. Add the `void X Y` line by hand.

Tests: tests/test_void_end.py (12).
