# How I work this run

What holds, sorted by the moment it serves. The number behind a line is what it cost to learn; the word in `code` is the check that shows it.
`tips.md` is the diary these come from, `design.md` the site they are applied to. A line that stops being true is rewritten, not added to.

## The product
The plan and the designs are the product; a save is a test aid. What a run finds goes back into the design, and the whole is played `from start` at each milestone.
A slip found at ten hours costs three quarters of an hour to play again from nothing. A game mended by hand costs that at every replay after.

## Drawing a district
- One `.fk`, one make script, one job. Everything that flows is a net between ports; a thing that cannot be a net is a tile in a module with ports (`nets`, and `unchecked=0` from the compiler).
- Several belts of one material pass a balancer before they part. Rows of drills are worth different amounts, and a column on one row died with all that waited for both.
- What the hands can really lift is a number of the plan's hour, not of the finished tech tree (`hands`; red circuits got 40 % of their cable).
- Two eaters on one short thing share by design, never by luck. On a belt, share at the split. **A pipe has no priority**: put the one that everything hangs on before a pump, the bulk eater behind it,
  and open the pump on the tank's level. Plastic drank the petroleum, sulfur went, and with it acid, batteries, builders and mines (five hours, twice).
- What fills a store stops above the level where what empties it begins. What everything hangs on can drain even when nobody eats: a chest, a fire, a crusher at the end.
- Every closed store has a budget of slots, written where the limits are set: a hub, a pad, a sushi loop (`laps`, `make_cargo.py`).
- A hand that takes from something mixed gets a filter, above all one that stands before its machine does. The first thing it finds it holds for ever (Gleba's chambers an hour, a ship's railguns two days) (`before`, `idle`).

## Before a paste goes into the plan
`python lab/checks.py` runs what no single compile sees; two minutes. It asks, for the files in the order of the plan:
do two files want one cell (`clash`), touch pipes (`touch`), cut each other below ground (`cut`), run on into each other (`runon`), leave a line open (`holes`);
is each pole, port and hand lit and in reach when it is pasted, whatever branch wins the race (`whole`, `reach`, `hang`); does each rib's feed stand before it (`fed`);
is each thing made by somebody, unlocked, and in store in the number a rocket wants (`unmade`, `techs`, `stocked`, `lifts`, `early`); has each place a gun (`covered`).
Then `fk sim play spine.plan --check`, and for a run that already stands `lab/back.py`: the same change written two ways cost nothing or sixteen hours.

## Writing the plan
- Before a `when`: who ends this wait, and what else stands behind it? Wait for the thing itself, by name, and for something plain; not for the clock, not for a sign that usually goes with it.
- What keeps everything alive has a branch of its own with only its true needs before it. The base died once behind six provider chests that a lower branch wanted.
- The builders' own chain comes first of all: mines, robots, batteries, acid, sulfur. Every other shortage is repaired by them.
- Builders' trips are the scarce thing till the tenth hour. Spend them on what the whole base waits for, counted in plates a minute (330 copper a minute for four hours, with the cure ready to paste).
- Research never stands idle for want of an entry (`gaps`, `times`): safety in a short line on top, one line for each colour of pack with something left in it, and what opens by a deed is in the plan where
  the deed can first be done. 2.7 hours went to one study that waited for a pack nobody made yet.
- Reordering a plan moves every shortage: run the checks again, and count who now takes the kit's last ten.

## Holding ground
- Take, then hold. Mines hold a line and kill what comes over it; they take no ground from a colony with big worms, and re-laying them in its reach costs a builder a piece (1,000 an hour at the far colony).
- Reach decides: big worm 38, medium 30, small 25; laser 24; a spider's rockets 36; robots 55 from their port. A stand of mine that builders must mend lies outside what shoots at it.
- A nest falls to twenty robots with mines in rounds while it is small, to the armed spider from its middle when it is not. Both are cheap in the first hour a nest stands, so look for new ones before each round (`nests_all.lua`).
- Count what dies while mending, not only what is mended (`losses.py`). A wall replaced without fail is a wall that is too thin.
- What guards a place goes there with it. Whatever makes its own trouble (eggs, a worm's round) has its own standing guns.

## Ships and planets
- A trip is a list; what stays aboard after it takes the next trip's room, and a pad goes on asking for what it was ever sent. Every list says what it keeps (`only=yes`, `keeps`), and the home pad takes the rest down before the far voyage.
- A ship leaves on its own stock, asked at the stop that can fill it, with the way home in the bill. It carries spares for everything its guns hang on.
- A planet is a chain where each link feeds the next. Rehearse the chain on a bench with a real ship; where things rot, build from the end that eats.
- A lesson about one trip or one planet is looked for in all the others the same day.

## While it plays
- One number of the whole (plates a minute, builders, studies) every hour of the game, and a look when it stands still for two looks.
- A shortage is followed up to the first machine that lacks something, and from there to who took it (`rib.lua`, `makers.lua`, `eats.lua`). What shows is seldom where it is.
- After every stretch `refused.py`: a paste that was refused says so once and never again.
- What comes next is played ahead on a bench from the run's own save. A bench proves only what I did not help along by hand; note each help, and find who does it in the run.
- The run and its watcher name their stop: builders under a hundred, no study for half an hour, eighty pieces an hour lost.

## Keeping it clean
- One plan, one make script a district, no old versions: git has them. A fix that lives only in a running game or in one layout file goes into its make script before the next replay.
- `notes/next.md` holds what waits for the next replay, and is empty after it.
- At each milestone: a picture of the whole (`picture.py`), `strays`, `missing`, and this page read against what happened.
