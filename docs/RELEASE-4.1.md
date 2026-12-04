# 4.1.2: an inserter that drops onto lava or off a platform's edge: measured, and `VOID` in `fk hand check` (2026-12-03)

Rory's fact (2026-12-03, swarm FACTS.md): an inserter that drops onto a lava tile, or into empty
space off a space platform's edge, destroys the item.

**Measured** on a copy of the swarm's base (2.1.25, tick 53,773,200; the force's hand bonus +2,
bulk bonus +11). Each rig was a chest of 3,000 iron plates, an inserter, and a drop tile with
nothing on it, on Vulcanus (lava) and on platform swarm-1 (empty space off its foundation). Lava
and space gave the same numbers:

| inserter | plates destroyed in the first game minute | the rate |
|---|---|---|
| burner-inserter | 144 | 2.4/s |
| inserter | 156 | 2.6/s |
| long-handed-inserter | 225 | 3.75/s |
| fast-inserter | 450 | 7.5/s |
| bulk-inserter | 1,800 | 30/s |
| stack-inserter | 2,400 (the chest of 3,000 was empty within the second minute) | 40/s |

- **Nothing landed:** no item was left on the ground. Every inserter kept working, and so it
  destroys items at its full rate.
- **The control** was the same rigs dropping onto concrete. Each put 1 item on the ground and then
  waited (`waiting_for_space_in_destination`).
- **A second lava run** on a chunk generated first gave the same numbers. The first run's tiles had
  reverted afterwards: that chunk was generated late.
- **Which tiles:** the game's rule is the tile prototype's `destroys_dropped_items`, which only
  `lava` and `lava-hot` have. On a platform, empty space destroys items too.
- **Tiles that don't destroy items** (a fast inserter each):
  - empty space and `out-of-map` on a planet;
  - water, deep water and the ammoniacal oceans;
  - brash ice.

  These held the hand, with nothing dropped. Shallow and mud water and both oil oceans took one
  item onto the ground and then held, as ground does.

**What the toolkit could already do:**

- **Express it:** a hand file (an inserter line with nothing at its drop tile) and
  `Literal<file=...>` can describe one. The `.fk` language can't: a hand in a design always
  feeds a net or a machine, and there is no void consumer.
- **Build it:** `fk paste` and `fk sim paste` don't refuse a drop tile with nothing on it, or a
  lava or space tile. The router and placer never check what tile is under an inserter's drop
  position. In the lab, a pasted burner-inserter rig on Vulcanus was built and destroyed 72
  plates in 30 s.
- **The sim** is the real game, and so it behaves as measured.

**What 4.1.2 adds:**

- **The `VOID` check:** `fk hand GAME check FILE` (with the world read) now reads the tiles under
  the file's inserters' drop positions (`link.void_tiles`, `hand.drop_tiles`). An inserter
  dropping onto a lava tile, or onto empty space on a platform, with nothing standing there, is
  said as `VOID ...: the game destroys every item it drops, at the hand's full rate`, in place of
  `DROP`. Like every check, it warns and never gates.
- **The `DROP` line** for a file checked without the world now mentions that on lava, or off a
  platform's edge, the inserter destroys what it drops.
- **Tests:** tests/test_void_drop.py.

# 4.1.1: portal mods in a sim: Robot Attrition (2026-12-03)

Rory, 2026-12-03, on the swarm's game: "Use the portal mod" (Robot Attrition by Earendel, 0.7.0,
as "a hard but fair consequence to balance the convenience of using logistic bots").

**How it loads:** a game folder lists portal mods in `sim\portal-mods.txt`, as `NAME [VERSION]` a
line. The sim hard-links each zip from where the Factorio client's mod manager puts a portal
download (`FK_PORTAL_MODS`, else `%APPDATA%\Factorio\mods`). The built-in mods stay on, and the
mod's settings stay at their defaults (no mod-settings.dat). A zip is linked, never copied: if a
link can't be made, the sim stops. The mod's licence (Limited Distribution Only) is respected
that way, and no copy goes into the swarm's commons or a repo. Tests: tests/test_portal_mods.py.

**The mod**, 0.7.0, SHA-1 `137863c84a45d76c562ea7a8b1a13d6c5d477f0c` (as the portal lists it);
read before use:

- **Settings:** `robot-attrition-factor` (runtime-global, default 1, 0.001 to 1000) and
  `robot-attrition-repair` (startup, default "Disabled").
- **When it acts:** every 10 ticks, in each logistic network with more than 50 robots on the
  move, crashes build up at about factor × 1e-6 per busy robot per tick, weighted by its speed ×
  (items carried + 0.5).
- **A crash:**
  - the robot dies;
  - its cargo goes into a "Dropped cargo" container marked for deconstruction;
  - an explosion does 40 damage within 0.5 tiles, falling to 5 at 3.5 tiles, unless the mod's
    "Swarm safety" technology covers the network: 500 busy robots per researched level, after
    logistic-system; logistic and utility science, 100·L² units.
- **Which forces:** it watches only forces that have players. The swarm's has 1, disconnected,
  which counts.
- **Robot speed:** robots faster than 0.06 tiles a tick get a little slower (vanilla's 0.05 is
  untouched).

**Measured on a copy of the swarm's HEAD `wren-liqmall-live`** (tick 53,773,200, about 249h; 32.9
game minutes):

- **Robots:** 17,747 logistic robots on Nauvis, about 1,600 busy.
- **Crashes:** 61, all on Nauvis, about **111 a game hour** (24 in the first 15 minutes, 49 by
  27.8, 12 in a 5-minute stretch). Vulcanus and Fulgora had none: their networks have fewer than
  50 busy robots.
- **Containers:** of 12 crashes in 5 minutes, 5 left a container (3 or 4 steel plates or stone;
  a robot with nothing in its hands leaves none). They were around the bus and the mines (x 446
  to 832, y 21 to 112). Construction robots took each one within 0 to 6 game seconds, and none was
  left standing.
- **Damage:** at the end, 1 of 59,338 entities was damaged (a medium pole), with 373 repair packs
  in the network.

# 4.1.0: quality is part of an item's identity; `fk quality`; `fk plan` takes modules and beacons; facts read from 2.1.25 (2026-12-02)

Rory, 2026-12-02: fix the old facts about not supporting modules and beacons, make quality part
of every item's identity, start the quality calculator, then model support. "Initially the model
should at least know that a rare iron is not an input to common iron chest."

Before 4.1 the toolkit had no quality. Every item was keyed by name, and every place the game takes
a quality said `normal`. `modules=quality-module-3` was accepted, and the model counted it as a 5%
slowdown and nothing else. In the game its rare products would go onto the belt and stop at the
first machine set to a normal recipe.

**What changed:**

- **`fkcore/quality.py`: the item key.**
  - `iron-plate` is the normal plate, `iron-plate@rare` the rare one, and `iron-plate@normal` is
    written `iron-plate`. Every existing design means what it meant.
  - `roll(quality, effect, top)` is the game's roll. It matches `get_roll_chances` to six places on
    every table facts.json holds.
  - Also `machine_speed`, `module_effects` (a module at its quality) and `canon`, `split`, `key`.
- **The language.** A word may end in `@QUALITY` with no space: `items iron-plate@rare`,
  `recipe=iron-gear-wheel@rare`, `entity=assembling-machine-3@legendary`,
  `modules=quality-module-3@epic`. `@patch(...)` and `@(x, y)` are unchanged.
- **The catalog** looks names up by their base. `recipe_rates` and `craft_rate` key a recipe's
  items at its quality (fluids as they are), at the machine's quality speed.
- **Templates.**
  - A crafter's recipe quality keys what it needs and makes. Its machine quality sets its speed.
    Both go to `extra` (`recipe_quality`, `quality`) for the paste; `prototype` and `recipe` stay
    the game's names.
  - A recipe the game crafts only at normal (fluid ingredients: casting, oil) is refused at
    another quality.
  - `with_modules` uses each module at its quality. The modules' quality effect rolls item
    products up (`roll_makes`): with 4 normal Q3, gears come out 90% `iron-gear-wheel`, 9%
    `@uncommon`, 0.9% `@rare` and so on. Speed modules subtract, and the total never goes below 0.
  - A quality module in a machine or recipe that takes no quality is left out, with a
    `module-refused` check.
  - Labs take packs at any quality. A turret takes the ammo it names (`ammo=firearm-magazine@rare`),
    so its paste's `item=` stays one item.
- **Beacons** (`elaborate._beacons`) pass on their modules' quality effect too: a speed beacon
  takes quality away from a machine with quality modules (2 beacons of 2 speed-3 cancel 4 Q3).
  The machine's products roll again from `extra["unrolled"]`.
- **The rate model** needed no change. A rare plate is another key, so `Chest<item=iron-plate>`
  takes none of it, and the existing `SUSHI_SINK`, `CLOG` and no-taker lines say so. An assembler
  whose rare gears have nowhere to go stops, as in the game.
- **The paste.** `recipe=X@Q` becomes the blueprint's `recipe` and `recipe_quality`, and
  `quality=` becomes the entity's `quality`. Filters, requests, infinity filters, constant
  combinator signals and module requests carry the item's quality, through `codec`, `expand` and
  `hand`. A blueprint read back gives the same keys.
- **`fk plan --modules M --beacons N --beacon M`** (the old facts: "no modules, beacons or
  quality").
  - Modules go in every crafter with slots, as the game takes them: no productivity on a recipe
    that refuses it (a note says so), capped at the recipe's maximum, speed never below 20%.
  - Beacons are counted as `elaborate` counts them: 1.5 x 1/sqrt(N).
  - Quality modules are refused with a pointer to `fk quality`.
- **`fk quality ITEM RATE`** (`fkcore/qualityplan.py`), the quality calculator:
  - Crafters with quality modules below `--to`, recyclers on what comes out below it, and crafters
    with productivity at the target.
  - Per quality: ingredients arriving, crafts, crafters, items made and recyclers. Then the input
    the rate takes.
  - Solved by one sweep normal -> legendary. Quality only goes up, so each tier depends only on
    the ones below, and the one loop (recycling at the same tier) is a geometric series. It is not
    a system five times the item graph.
- **Facts read from 2.1.25** (`tools/read_facts.py`; they were 2.0.77):
  - New: `qualities` (levels, next and chain probabilities, the multipliers, and the game's roll
    tables), each module's `effects_by_quality`, each crafter's `speed_by_quality`, a recipe's
    `categories`, `can_set_quality` and quality exceptions (none in vanilla), and each machine's
    `base_effect`.
  - `base_effect` was never read before: the foundry's, EM plant's and biochamber's +50% now
    count, which `templates` already expected. The Gleba examples route for the higher rate: two
    fast inserters and one more pole in gleba-flux (206 entities, was 204), gleba-iron 188 (185).
    Checked by building gleba-flux with and without the biochamber's base effect.
  - 2.1 renamed things the reader asked for. It now reads `fuel_categories` (coal's category had
    gone null) and `get_fluid_usage_per_tick` (the steam engine's and turbine's steam rates had
    gone).
  - 2.1 gives recipes several categories (electronic-circuit is crafting and electromagnetics).
    The wrong-category check and the calculator use `facts.crafts`: a machine crafts a recipe when
    it crafts any of its categories.
  - A re-read keeps the sections and notes it doesn't read itself (`keep_unread`). Before, it
    would have dropped 4.0.28's `spoils`.
  - Other 2.1 changes, read as they are: a boiler (and a pipe) has wire connectors, and a
    boiler takes an enable condition; the landing pad's unloading bay is a new entity; module quality values are a tenth of 2.0's (2.5% is
    0.025); the recycler's and burner drill's drop offsets are -0.35 (same tile); several Space Age
    fluids' heat capacities and maximum temperatures; the railgun turret's buffer.

**Measured** (2.1.25 laptop server, the facts reader's own):

- `get_roll_chances(0.1)` from normal: 0.9, 0.09, 0.009, 0.0009, 0.0001. From epic: 0.9 and 0.1.
- `previous_probability` is 0 on every tier.
- With no quality unlocked, every roll stays at its input's quality. A roll stops at the force's
  highest unlocked quality.
- Machine quality: speed x1.3, 1.6, 1.9, 2.5. Machines with module slots get no more slots in
  vanilla (`quality_affects_module_slots` false).
- Gears to legendary with 4 normal Q3 in an assembling-machine-3 and a recycler: 1 legendary gear
  per 1211.7 crafts' worth of normal plates (2423 plates). With productivity-3 at the legendary
  tier, 1 per 1073.

**Not yet** (model support to come):

- The router doesn't sort qualities: no `>= rare` filters or quality-split belts.
- `fk quality` plans one item's loop: its ingredients come in at `--from`, and byproducts, beacons
  and power are not planned.
- A drill with quality modules rolls its ore in the model, unmeasured in the game.
- Conditions on item signals (`if=iron-plate@rare>5`) aren't parsed.

Tests: `tests/test_quality.py` (31). Full suite: see the merge commit.
