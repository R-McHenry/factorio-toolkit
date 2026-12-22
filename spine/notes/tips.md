# Tips from Rory (given at the start; reconcile with experience in "My words" below)

- One bus with an open end: producers and smelters load it at one end, a long spine runs from there, thin
  factories (ribs) line up against it, inputs and outputs on the end that meets the spine. More of a resource
  goes in at the head and reaches everyone. Survey, pick the corridor first: which items, order, belts each,
  gaps, slot width, which end extends, which side widens. Leave more room than seems needed.
- Ribs are little factories. The bus carries what many ribs need (plates, steel, circuits, plastic); a rib
  makes its own intermediates. Several belts of one material are one balanced group.
- Modules and nets: a rib once, as a module with parameters and ports; `Stack` for rows; nets for joins,
  so a move is a recompile.
- Circuits for decisions that repeat: mall limits (logistic condition on the output hand is simplest),
  reactor fuel on temperature, cracking on tank level, heavy consumers wait for stock. stock.fk.
- Sushi where many items go in small amounts: science past every lab, a mall loop, asteroid chunks. Count
  the belt and limit each item by circuit. Bulk on ordinary belts. Measure its rates in the sim.
- A short plan: paste a district, wait on something meaningful, paste the next; triggers and parallel
  tracks. Many carry/turn/at lines for one machine means a belt or circuit is missing (first minutes excepted).
- The ground matches the design: change the design, compile, paste over; `decon --dropped`; `fk compare`.
  The starter is scaffolding, out of the way, taken out when replaced.
- Rework is cheap; awkward to add to = look at the structure first. If it would not draw as a pretty SVG, it
  has debt. Look at the whole base this way at each milestone.
- Order: starter; survey and conventions; head, smelters, belt-fed mall; red and green on the lab belt and
  near nests mined out; oil, plastic, blue, robots' own rib, starter out, mine perimeter; lasting power,
  modules and beacons; purple, yellow, silo, space science; Vulcanus, Fulgora, Gleba by the same
  conventions; Aquilo; a ship for the edge.
- Game time is free. Construction robots build; logistic robots sparingly; belts and inserters move items.
- Nests: ~20 robots at once with landmines, in rounds, no ghosts elsewhere. Later a mine perimeter within
  construction reach, mines and repair packs stocked by the mall.
- Fuel one cell at a time under 650 degrees; measure the cells burnt under light load.
- Replay `from start` at each milestone. A save is a test aid, never the product.

# My words
(reconciled as the run teaches; newest last)
