# Rails in the toolkit: a first look

*This page is the first look, kept as it was. Steps 1 to 5 of "The way there" are built since: see part 21 of `SPEC.md` and `fk/library/rail.fk` on the branch
`claude/rails`. Left: ports at an angle, raised rails.*

The question: can a generated train junction be wrapped as a module and used like any other, and what is a rail port?

## Short answer

Yes, wrapping works, after two small fixes in the toolkit. A signalled T junction with its roads went from the generator, through a
`Literal`, a compile and a paste into the game with all 125 pieces right, both built and as ghosts. Rail ports are less wild than they look: a
rail end can have 16 angles, but each angle has only one possible spot in every two-by-two square.

What is missing is the port and the net. Today the toolkit carries the rails but does not know they join.

## What was tried (Factorio 2.1.28, toolkit 0.4.0 with the mating work)

| Test | Result |
|---|---|
| The whole T as one wrapped literal | Refused at first: three signals beside curves count as standing on rail. With fix 1: complete, 125 of 125 pieces right in the game, 12 signals all on a rail, 10 blocks as expected |
| The same, pasted as ghosts | 125 of 125 right. No robots were asked to build them |
| The T and three roads as four modules, turned three ways | Refused at first: turned rails came out one tile from their box. With fix 2: all 98 rails where the rail kit puts them |
| Pasted one tile off the rail grid | **Silently wrong.** The game moved the rails by one tile and not the signals: no signal was on a rail. The toolkit reported nothing |
| Two modules that meet at 0, 22.5, 45 and 67.5 degrees | All compile. Except at 0 degrees, their boxes overlap by 2 to 4 cells and the joint is not on the edge of its box |

**Fix 1.** The toolkit's rail tiles were measured with a belt. A signal can stand nearer to a curve than a belt can. The probe allows any
signal there; the real rule should use the measured list of places (`clash.txt`).

**Fix 2.** The toolkit records a rail by its game position, which does not turn the way its other pieces do. Now a rail has an origin cell that
turns with its module.

Both are in `rail-probe.patch`, on a separate copy. They are not merged.

## What a rail port is

A belt port is the edge of a tile: a place, and one of four sides. A rail port is a **point with an angle**:

- **where:** a square of the game's two-by-two rail grid. The spot inside the square follows from the angle, so it need not be written;
- **which way:** one of 16 angles, 22.5 degrees apart;
- **which level:** ground or raised;
- **how many tracks:** one used both ways, or one each way, or two each way, with their spacing.

What follows from that:

1. **Four families.** Modules turn by quarter turns, so the 16 angles fall into four families: straight, 22.5, 45 and 67.5 degrees. Ports of two
   families never meet. A curve is the adapter between them.
2. **Place by the port, not by numbers.** Standing a module against a port gives a right place on the grid by itself. A module placed by
   numbers can be off the grid, and that must be an error.
3. **The box rule has to loosen.** A belt port must lie on the edge of its module's box. A slanted rail port cannot. Two modules that meet at
   a port need to be allowed to share the few cells around it.
4. **Signals belong to the meeting, not to a module.** Which signal stands there depends on whether a train may wait in the module it enters. So the
   toolkit has to place them, as the rail kit does now.
5. **Spacing at an angle.** Straight double track is 4 tiles apart. On the grid, the same at 22.5 and 67.5 degrees would be 4.47. At 45 degrees,
   it is 2.83, 5.66, or 4.24 with one track a little ahead of the other. This is worked out, not tested with trains.

## What a train net is

A belt net is a flow: sources, takers, an item, a rate. A train net is a **network**: the tracks that belong together. It has no item, no rate
and no arrow.

- Each module names its own net, whatever suits it: `track main: n, e, s, w`. Where two rail ports kiss, their nets become one. The names
  stay local, and the toolkit works out the whole network, as it already does for belts that meet.
- Most factories have one network in the end. Two networks are two nets that never kiss. **A kiss between two that are meant to be
  separate is an error**, and that is how they are kept apart.
- Two networks may cross without joining. On the ground they then share a block, so a train of one can hold up the other. That deserves a warning.

What the toolkit could promise about a train net, instead of a rate:

- every stop that should be served can be reached from the others, and the train can get back;
- a train that comes in by one port can leave by the ports the module says it can;
- no train waits inside a module that says it must not be waited in;
- later, no lock-ups, from the model.

## The way there

1. Take in the two fixes, and refuse a rail that is off the grid.
2. Rail interfaces: `plug` and `socket` with an angle, single and double track, straight family first. Mating by faces then works as for belts.
3. The train net: rails inside a module's literal are read as belonging to its net, nets join at a kiss, and the toolkit places the signals there.
4. The checks: reachable stops, networks kept apart.
5. The generators as modules: a junction by its size, instead of a file written beforehand.
6. The other three angle families, then raised rails.

After step 3 a train network could be used in a run.

## Not tested

Robots building the ghosts, raised rails, trains driving on the pasted network, double track at an angle, rails next to belts.
