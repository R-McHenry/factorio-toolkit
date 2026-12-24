# fk: the spec

This file says what the toolkit is and what it promises a player. A player is whoever writes the
source and the make script: an AI or a person. Each promise has an id and is written so a test
can check it.

It describes geometry, the layout, nets, asks, the judge, the make script, the oracle, pictures,
the corpus, the planner and its plans, covers (power poles, roboports, beacons), the language,
working with a game, circuits and terrain. Shared saves are not part of it.

Automatic placement is not a feature of the toolkit. Where each thing stands is written by the
player, in source or in the make script (G8); no step chooses a position for a module.

- **D1.** This file is the only normative description of the toolkit's behaviour.
- **D2.** Every promise has an id. A test that checks a promise names its id.
- **D3.** A change in behaviour edits this file in the same commit.

## 1. Terms

- **Source**: the `.fk` files, and any other file the player chooses to include, such as a
  terrain file.
- **Make script**: a Python program that imports the toolkit and turns source into layouts.
- **Compile**: to run a make script, or the default one for a source (`fk compile`): source
  in, layouts out. A compile reads no game.
- **Step**: one part of a compile (elaborate, route, place poles, judge, and so on). A step is a
  function from data to data.
- **Cell**: one tile of the grid, named by two whole numbers `(x, y)`.
- **Origin**: the cell a thing is placed by.
- **Place**: to give an entity its cell in a layout. Placing is done in a design and by the
  steps of a compile: the player places machines, the router places belts, inserters and pipes,
  a cover tool places poles, roboports or beacons. Nothing placed is in a game yet.
- **Paste**: to put a layout, or one entity, into a game. Where building is not free, what is
  pasted is a ghost.
- **Built**: a pasted entity is built once it is no longer a ghost. The player builds a
  factory by pasting layouts; construction robots **construct** each ghost from items in
  storage.
- **Cover**: the poles, roboports or beacons placed to give other entities coverage (power, a
  logistic or construction area, a beacon's effect). The word is a noun: a cover is placed,
  and what is in its areas has coverage.
- **Edge**: a cell plus one of its sides (n, e, s or w).
- **Module**: a named part of a design, with parameters, ports and statements. A module may
  state its area.
- **Literal**: a blueprint or an entity list brought into a design whole.
- **Port**: where a module meets what is outside it: an edge port, a cell port, a wire port or a
  power port.
- **Library**: the `.fk` source shipped with the toolkit. Every machine, row and cell is a
  module in it.
- **Net**: a named set of connections that items or fluid must travel between.
- **Connection**: one place where a net meets a port. A connection is a **driver** (it puts
  items on the net) or a **consumer** (it takes them off).
- **Ask**: how much a connection must be able to carry, in items per second.
- **Intermittent**: a word the player writes on a connection whose rate is owed alone, apart
  from the net's other connections, such as a mall chest or an overflow chest.
- **Route**: the pieces placed to join a net's connections: belts, undergrounds, splitters,
  inserters, pipes.
- **Lane**: one side of a belt, left or right looking along the flow.
- **End**: a cell that at least one inserter takes from into a machine, and that nothing else
  leaves except inserters dropping into a sink. What feeds the cell does not matter: a belt, an
  underground exit, or an inserter.
- **Seed**: a route piece the player owns.
- **Unit**: a module the make script routes and stores as one, or the top level.
- **Layout**: the compile's output, a `.fkp` file listing every entity.
- **Judge**: the one piece of the toolkit that says what a route connects and carries.
- **Oracle**: a private game the toolkit starts to test a layout and then destroys.
- **Lua mode**: the oracle run on a design with no routes, its nets carried by a toolkit
  script.
- **Viewer**: a private game the toolkit starts to draw layouts. It shows no window and talks
  to no account or outside service.
- **Corpus**: the set of designs the router must be able to route.
- **Planner**: a private game on the player's machine, started from the run's own map, where
  time moves only when told to.
- **Reading**: what one read of an area of a game returns: every entity in the layout's own
  form, with its live state.

## 2. Geometry

**Cells**

- **G1.** The toolkit works in whole-number cells only. This holds for the source, layouts, modules,
  the judge and every position the toolkit prints or accepts. Nothing holds a half or a
  fractional position.
- **G2.** The axes are the game's: +x is east and +y is south.
- **G3.** A box is a pair of cells, its first `(x0, y0)` and its last `(x1, y1)`, with x0 <= x1
  and y0 <= y1. It holds columns x0 to x1 and rows y0 to y1, both included, in the cells of the
  thing it belongs to.
- **G4.** A shape's vertices are cells. A cell is in the shape when its centre is on or inside
  the polygon through the vertex cells' centres.
- **G5.** An area, wherever one is written or printed, is `X0,Y0,X1,Y1`: its first and last
  cells.
- **G6.** Reach and distance between things (poles, wires, beacons, roboports, inserters) are
  worked out from cell, size and direction when needed. They are not stored or passed on.

**The game boundary**

- **G7.** All conversion between cells and the game lives in one function, used when the
  toolkit pastes into a game or reads from one, and nowhere else.
  - A game position `(gx, gy)` is in cell `(floor(gx), floor(gy))`.
  - Cell `(x, y)` is game tile `(x, y)`.
  - An entity's game position is worked out from its origin cell, its size and its direction,
    and its origin cell is worked out from its game position the same way in reverse.

  There is no offset and no flip.

**Origins and rotation**

- **G8.** Every thing is placed by its origin: `@(x, y, rot r)` puts its origin cell at `(x, y)`
  in its parent. Nothing is placed by a corner. Nothing past the parser holds a corner, or a
  width and height in place of a box.
- **G9.** A rotation turns a thing about its origin cell, which stays put. A clockwise quarter
  turn maps a cell `(x, y)`, relative to the origin, to `(-y, x)`.
- **G10.** In the parent's cells, a rotation leaves a thing's origin where it is, and a move
  shifts the origin by that move. In the thing's own cells, neither changes anything.
- **G11.** A single entity's origin is fixed by convention, facing north, one axis at a time.
  Along an axis where the entity's side is odd, the origin's coordinate is that of the middle
  cell. Along an axis where the side is even, there are two middle cells, and the origin's
  coordinate is the higher of the two. The x and y found this way together name the origin
  cell.
  - A 3x3 assembler's origin is its middle cell.
  - A 2x2 furnace's origin is the higher-x, higher-y cell of its four.
  - A 1x2 pump's x is its only column, and its y is the higher of its two rows.
- **G12.** An entity turns like every other thing: its footprint is the north-facing footprint
  turned about the origin cell.

**Edges and ports**

- **G13.** An edge is named from the cell of the thing that owns it: a port from the module's
  inside cell and the side facing out, a belt's end from the belt's own cell. There is one name
  to write.
- **G14.** A pinned port is written as its edge, `@(x, y, side)`, or as the fluid box it stands
  at, `@m.fluid2` (M39). A lane, where one is named, is written on the side: `@(x, y, wL)`. Two
  ports may stand on one edge, a lane each, written as one line with a name for each lane, in
  lane order: `port ore, fuel: in iron-ore | coal @(x, y, w)` is port `ore` on the left lane and
  port `fuel` on the right, looking along the flow, the same as the two lines `@(x, y, wL)` and
  `@(x, y, wR)`. Written with one name, `port ab: in a | b @(x, y, w)` is a pair port: its lanes
  are the ports `ab.l` and `ab.r`. An unpinned port names only its side: `@w`, `@wL`.
- **G15.** Direction comes from the thing's own words, never from the edge's name: a port's `in`
  or `out`, a belt's facing, an inserter's pick-up and drop.
- **G16.** One helper knows that a cell's east edge is the west edge of the cell to its east.
  It answers whether two names are the same edge.

**Designs and pastes**

- **G17.** A design has one origin, its cell (0, 0). Pasting a layout at `@(X, Y, rot r)` puts
  the design's cell (0, 0) on world cell (X, Y) and turns the design about it.
- **G18.** An entity record (a layout line, a seed, a Literal's entity line) is an origin cell
  and a direction. Turning one turns its cell and adds to its direction.
- **G19.** A Literal or an in-game blueprint uses the game boundary's conversion. Blueprint
  tile `(x, y)` is cell `(x, y)`, and the Literal's origin is the blueprint's tile (0, 0).

**Values**

- **G20.** A position and a move are different kinds of value. A cell is a position. A step is a
  move between cells, or the way out across an edge. A cell minus a cell is a step, and a cell
  plus a step is a cell. A cell plus a cell has no meaning and is an error. A move shifts a
  cell and leaves a step as it is; a rotation turns both.
- **G21.** Every geometric value (a cell, a step, a direction, an edge, a box, a shape, an
  entity record) is in one coordinate system: the world, a design, or one instance of a module.
  Two instances of the same module are two systems. Values combine only within one system.
  One call converts a value to another system, and combining values of two systems without
  it is an error.
- **G22.** A value's numbers are read by naming the coordinate system the reader expects, and
  naming the wrong one is an error. Every number written to a file, handed to the router or
  sent to the game is read this way.
- **G23.** A fraction given where a cell, a step, a box or a direction is expected is an error.
  It is never rounded. The game boundary (G7) is the one place a fractional position is
  taken in.
- **G24.** The thing a layout entry belongs to (a net, a cover, a module) is not its coordinate
  system. A layout's entities are in the layout's own system; a module's port is in the
  module's.
- **G25.** A module's, a plot's and a Literal's area is a box or a shape about the thing's
  origin cell. The origin may be anywhere inside or outside the area. No area is given as a
  width and height.
- **G26.** A design compiled at turns 0, 1, 2 and 3 gives four layouts that are exact rotations of
  one another about its origin: entities, areas, ports, route cost, rates and checks.

Rails stand on a grid of their own, of two tiles: part 21.

## 3. Who decides what

- **R1.** The player declares what is wanted: modules, nets, connections, rates, and any seeds.
  The toolkit decides how: cells, route pieces, and the type and number of inserters at a
  connection. The router runs a single search pass on the nets, obstacles, and route settings
  it is given, without hidden retry or leak-repair loops; if the search produces a leak or
  invalid route, it fails immediately as a search defect rather than silently retrying around it.
- **R2.** When the toolkit cannot deliver what was declared, it places what fits and reports
  the gap. It does not refuse the compile and it does not stay silent.
- **R3.** `.fk` only declares things: instances, connections, rates, and settings on entities
  the player placed. Anything procedural, and anything aimed at a piece the toolkit placed, goes
  in the make script.
- **R4.** A setting the player writes on their own entity in source is honoured.
- **R5.** If a player could write a behaviour from the step data and the core's calls, it is a
  library script and not part of the core. A new feature is written as a script first.
- **T1.** A core promise always holds, whatever the make script does.
- **T2.** A default policy holds until a make script replaces it. Default policies are listed
  in part 11 and nowhere else.

## 4. Nets

- **N1.** A net is a named set of connections. Each connection is a port (M23), and states its
  role (driver or consumer), its items and its ask.
- **N2.** A net is carried by route pieces: belts, undergrounds, splitters and inserters for
  items, pipes for fluid. An inserter is a route piece like a belt. A net whose flow is more
  than one lane carries takes as many lanes, and belts, as its flow needs: the width is its
  total over what one belt of the tier it is placed at (P2) carries, rounded up. The drivers
  gathered onto one belt fill its two lanes evenly, each lane counted at what a lane of that
  tier carries. A net that ends on one lane of several belts splits while it is on both lanes,
  and each branch goes onto its one lane after the split.
- **N3.** A net's reach mode is a property the player writes: `reach belt`, `reach lane`,
  `balance belt`, `balance lane`, or `any`. The default is that every driver reaches every
  consumer; a net of more than one belt under it has its belts joined by a balancer, tried from
  the smallest size that holds them, the first whose placing the judge finds meeting every ask
  kept, else the next size placed. At each size the small balancer (the fewest splitters) is
  tried first and kept where it places and the judge finds every ask met; the throughput-unlimited
  one is placed only where the small one finds no place or is judged short. A `balance` net
  with more than one belt end among its drivers and more than one among its consumers is placed
  at two belts at least, joined by a balancer, where width is in the effort, even where its
  flow fits one belt. Under `any`, how much carrier a driver is counted to bring when
  the net is sized is read from what stands: a belt end loaded on both lanes is a belt, and a
  belt end loaded on one lane, or a hand, is a lane.
- **N4.** Every promise in parts 5 to 8 holds for every net, whatever carries it. The player
  does not need to know which code placed a net.
- **N5.** A fluid net is carried by pipes. Its pipes stay on the surface wherever a route on
  the surface joins it, and go underground only where the make script asks for that effort
  (P2). The player places pumps. A fluid run too long to join without one is reported as
  design-bound, "needs a pump".
- **N6.** A player can add a driver or a consumer to a net that already stands. A bus is a net a
  player builds this way: a net with inputs and outputs, to which inputs and outputs are added.
- **N7.** A sushi net is a net with more than one item: more than one item goes onto it (N13).
  It is written by listing the items with commas on its connections (`in gear, plate`). Whatever
  carries it, its items travel mixed. A belt's two lanes are two ports (G14), so nets on the two
  lanes of one belt are two nets that share it (part 8), whatever their items.
- **N8.** A sushi net carries `limited "TEXT"`. The text says what limits what goes onto the
  net; it is shown wherever the net is reported. The toolkit places no limit and checks none. The
  router places unfiltered hands from a sushi net; filtering them is the player's, by circuit. A
  sushi net without the word is a finding that names the net and says that nothing limits
  what goes onto it, so it fills.
- **N9.** The end of a sushi net is read on the flat design: a cell of its carriers that hands
  take from into a machine or a chest, and that nothing else leaves. What they feed there
  is a buffer (M32) whose port takes every item of the net. An end that is not is a finding
  naming the items with nowhere to go, or, where a machine there takes every item, saying that
  it blocks its carriers. A consumer at a module's edge port is not an end: the net goes on
  into the module. A consumer that takes from it on its way need not be a buffer.
- **N10.** A sushi net owes joining only: each driver of an item reaches each consumer of that
  item, and every item reaches the end. Its rates are not asked or judged, and the verdict says
  so for that net. The carriers needed for the sum of its rates are not worked out.
- **N11.** A loop is a sushi net whose end buffer has an out port that drives the same net. The
  judge traces no flow through a buffer, so a loop is judged as any net from the buffer's out
  port to its in port. A road of nets that meet port to port all the way round has no end and needs none.
- **N12.** A set name stands for several items wherever items are listed: `all` is every item,
  `fuel` is every fuel (`fuel CATEGORY` for one fuel category), and either may carry quality
  levels (`all@rare`). It is shorthand for writing the items out.
- **N13.** A connection takes or gives an item when its list holds the item by name or by a set
  name that includes it. Joining (N10) and the end rule (N9) are read that way.
- **E1.** The toolkit can find every end and report it.

## 5. Asks

- **A1.** An ask is a requirement on capacity: the route must be able to carry this much at
  this connection. It is not a prediction of flow. Flow in a running game is measured, not
  promised.
- **A2.** Asks are taken at nominal machine speed: the machine's full speed with its modules
  and beacons, times `duty=` where the player wrote one. Modules and beacons count as the game
  counts them (measured on 240 random machines). A beacon gives its modules' effects times the
  strength of its own quality, shared by the game's table for as many beacons as reach the
  machine, an empty one among them. A machine's own productivity counts on every recipe, also
  where no productivity module goes in. Productivity adds nothing to what a recipe gives back of
  its own ingredients. A mining drill of a better quality mines no faster, and quality modules
  roll what a drill digs. An item a recipe both takes and makes (the uranium-235 of kovarex
  enrichment) has its whole figure on each side: a port that feeds it asks all that is taken, one
  that empties it all that is made.
- **A3.** There is one ask table. It holds a figure for each connection and a total for each
  net. It is computed once, before routing, and stored. The router routes to it and the judge
  grades against it. No other figure is used for either purpose.
- **A4.** A net's asks are met when both of these hold: each connection alone can carry its
  figure, and all the net's connections together can carry the net's total at the same time,
  with no connection above its figure. A driver is graded on its own test alone: with the net
  drawing, the drivers together owe the net's total, so a driver that waits for room on a shared
  carrier is not short by itself. A driver is owed no more than the net's consumers draw: a
  driver offering more than is taken is never short. A net joined across a module's ports (J7)
  owes all its connections together no more than its own consumers draw and its own drivers
  give, whatever the ports between its parts state (A5). Where none of a net's consumers states
  a figure, they take what comes, as a driver owed nothing gives without limit: a net reads the
  same whichever way round it is written.
- **A5.** A player may write `rate=` on any connection. On a consumer it is the connection's
  figure. On a driver it is what the connection supplies. Where a net crosses from one module to
  another, the port on each side has its own figure. The player makes them match or leaves them
  different. The toolkit does not reconcile them. A part of a joined net that the router places on
  its own (cut at the player's belts or at a module's edge) is sized by its own connections'
  figures, never by the whole joined net's total.
- **A6.** Every connection has a figure, written or derived by policy. A connection marked
  `intermittent` states its rate. The route must carry that rate at the connection with the
  net's other consumers not drawing, and the connection is left out of the net's total and of
  the other connections' test. `rate=0` means only joining is owed.
- **A7.** An ask is met when the carried rate is within the tolerance of it. There is one
  tolerance. Its value is configuration, held in one place, and it is used everywhere an ask is
  compared.
- **A8.** The judge uses the same basis whether a unit is judged alone or in place.
- **A9.** A consumer with no figure that shares its net with other consumers is reported, with
  the advice to write `rate=`, and is owed joining only. It is routed to as any end is, and its
  cells are kept for its net.

## 6. Judging and the verdict

- **J1.** One judge grades every route, on three things: every driver reaches every consumer
  as the net's reach mode asks; nothing leaks (no item of one net reaches another net's
  connection, and no lane carries items the player did not put together); and the net's asks
  are met. A stretch of a net that its own ends do not show (a loop's, or a side road's that
  comes back to where it left) is owed as it is written: where it names a belt port and nothing
  stands on its side of the edge, the net is not connected.
  What arrives at a consumer's port is held against the nets that end there, on a belt
  that carries two nets as on any other. A hand of the design's own that takes from a place several
  nets take from is the hand of the net whose consumer it feeds.
- **J2.** A net that cannot be routed is reported with a reason. It is never raised as an
  error.
- **J3.** A shortfall is reported in one of three classes.
  - **Design-bound**, only when a stated bound proves it: supply below the ask, a port
    narrower than the ask, a seed in the way, a missing pump, or placements the player wrote
    that shut a connection in.
  - **Limited by setting**, when the player capped the toolkit's effort.
  - **Unresolved**, in every other case. It blames neither side.
- **J4.** A setting never turns a shortfall into design-bound.
- **J5.** Every compile ends with one verdict line. It says **complete** (every net connected,
  nothing leaking, every ask met, every belt of the design's own on a net or behind ports, J10),
  **short**, with counts of nets not routed, leaking, design-bound, limited by setting, and
  unresolved, or **unchecked**, where the nets are complete and belts of the design's own are on
  none (J9), or **in error**, where the nets there are are complete and part of what the source says is not in the
  layout or stands in a wrong place: an instance with no place, a port off its module's edge, a net's end that is
  not there. A short verdict counts those belts and those errors too. A script that does not call the judge is
  judged at the end.
- **J6.** The toolkit never stops a compile on a finding. Only source that cannot be read or a
  broken invariant stops a compile. A make script may choose to stop on anything.
- **J7.** The judge is handed the flat design: every entity and every route piece, with each
  connection's port resolved to the cells, the edge or the lane it stands on. Nets that meet at
  a port are one net. A port named in one role by several nets from one side is one end of
  them. The two lanes of an edge are two ports, so nets on different lanes never meet there,
  and nets that end at one cell port never meet there (M17). A driver and a consumer of one net
  on one edge, the driver's items crossing it the way the consumer takes them, kiss: the
  crossing joins them with nothing standing, and they are a place on a belt, not two ends.
  Module boundaries change nothing it finds, but for a Literal behind ports (J10). A reading of
  one net takes in that net's own pieces and the pieces they meet (what its items or its flow
  can come to, and what stands next to that), never the rest of the layout, and gives what the
  whole layout gives.
- **J8.** The judge reads no circuit. A limit, a condition or a signal never changes a verdict.
- **J9.** The judge reads belts through nets, so a belt no net reaches is not checked, and the
  judge says so. A belt of the design's own (transport belt, underground or splitter, M27) is on
  a net when items one of the nets puts on can come to it by the lane physics (F1), from any
  driver of the net or of a net joined to it; the belt a driver's edge port stands on is on
  the net too. The others are counted in the verdict (J5) and reported, a finding for each
  stretch that joins, with the edges it starts and ends at, the belts of a net it feeds, where
  it runs into a belt that takes nothing from it, and any underground end of it with no
  partner. A lead-in is not counted and is a warning with the edges it starts at: a line that
  nothing in the design feeds or takes from, every belt of which comes onto a net's belt. A net written between ports at those edges takes the stretch in, and where the
  belts already carry that net nothing is placed for it (S2). A unit judged alone takes its own
  `in` ports as places items come from (A8). Belts in a layout that are no part of the design
  are not counted, nor are hands and pipes on no net, nor the belts of a Literal behind ports
  (J10).
- **J10.** A Literal behind ports is read at the ports alone (M14). It is one whose module has
  ports and writes no net of its own. What a net brings to an `in` port of it is judged there, as
  at any port, and followed no further; what an `out` port says it gives is taken as given. The
  belts between are neither counted (J9) nor reported: that the inside does what the ports say is
  the author's word, and a run of the game shows it (O2). This is so at a cell port as at an edge
  port, and where the Literal is in a module within the one whose ports are named, if that one
  writes no net either. Items that come into the module where
  no net names a port are followed as anywhere, for no port speaks for them. A net written in the
  module, from port to port, has the inside read.

## 7. What stands

- **S1.** Every route piece has exactly one owner: the toolkit or the player.
- **S2.** Standing-route reuse is planned explicitly by the make script via `plan_routes`
  (which judges standing routes against the net as it is now, including its current ask, and
  classifies each net as kept, carried, held, grown, seeded, or fresh) and passed to `route(..., plan=p)`.
  When `route` is called without a `plan`, player seeds stand, a net the player's pieces already
  carry is carried, and every other net is routed fresh: no route of the toolkit's is kept or
  grown. A net none of whose standing pieces is the toolkit's (nothing of its own stands, or
  only the player's seeds) is read by the same test of the judge's that `plan_routes` makes.
  A piece two nets share (the belt of a lane pair) carries both: where one of the two is grown
  or placed again, the other is grown with it from what stands, and none of its pieces is lost.
  In `plan_routes` (and, for such a net, in `route` without a plan), before anything is placed
  for a net, the judge checks whether the layout as it stands carries it (the player's pieces,
  the seeds, a held route, or nothing at all where its ports kiss): first by the loosest reach,
  every driver reaching some consumer and every consumer reached by some driver, then as the
  judge grades the net. A net so carried gets nothing placed, is recorded as routed with no new
  piece, and is never failed for want of a way nor refused on
  its width. A part of a joined net inside a module that states an area, whose pieces stand
  (the module's routes pasted there) and reach its ports, is read by the judge alone, its
  ports as its ends: where it connects, leaks nothing and meets its own asks, it is kept as it
  stands, nothing placed there and nothing taken up, and the part outside ends at the module's
  port edge and lane (M16) and meets it there; the net stays one joined net (J7). Where it does not
  reach its port or is not carried, a finding names the module and what is missing, and that
  part is placed as any other.
- **S3.** The player's pieces are never moved, changed or removed by the toolkit. If a net
  falls short because of them, that is judged and reported. A hand of the player's that takes from a belt
  line of another net is no way into its machine for a net the router places: the router places a
  hand of its own.
- **S4.** The player has two words, each available in source and as a script call with the same
  meaning. - **seed**: these pieces stand, and the toolkit completes the route around them. -
  **unroute**: discard the route. An underground piece given as a seed without its `ug=` word is
  a finding, and the piece stands as written: the toolkit does not guess in or out. New drivers
  join the seeded pieces only where the net's reach is still met (for the default reach, where
  the seeds downstream reach every consumer they serve), every seed kept; where no such join
  exists, the router says which seed piece would have to change.
- **S5.** `hold` marks a net's whole current route as the player's; `unhold` gives it back. A
  held route is checked like seeds are: the toolkit completes it only when it does not
  connect. `fk seeds` prints a route as `seed` lines for the source.
- **S6.** A player who wants a net left entirely alone skips it in the make script.
- **S7.** Patching a piece the toolkit placed seeds that piece. So does a seed written where a
  piece the toolkit placed for the same net stands: the seed stands in its place.

## 8. Sharing a belt

- **H1.** One net riding on another net's belt never changes what either is owed. Host and rider
  each still meet their own asks. Where a net starts on a belt whose other lane carries another
  net's items that go no further (what a line's consumers left over), the router stops that lane
  where the net starts, by a piece that passes one lane (F1), so those items stay where their
  own net ends. That piece is never placed where the game would link it with another underground
  end (F1). A net may end at several belt ends, each shared with another net on the other lane,
  the same net at each or a different one; each still meets its own asks there. The lane is
  each end's own (G14): an ore net may end on the left lane of one furnace belt and on the
  right lane of the next. Two nets share a belt only from where one lane carries all that the
  rider's ends past it ask, and a belt both are on leads only to ends that both have.
- **H2.** A rider records its host. When the router places a host's route again, a rider whose
  pieces stood on the host's keeps them where the judge, reading the new layout, still finds
  them meeting its asks, and is placed again only where they do not. The judge reads only the
  layout as it stands.
- **H3.** The player can turn sharing off for a net, a module or a compile, in the make script.
- **H4.** A seeded piece on a shared belt is fixed for both nets. A piece two nets share is
  seeded under both, written `a|b` as the layout names it.

## 9. Reuse

- **U1.** Reuse is invisible. A result taken from a store is identical to the result of
  computing it fresh now. A fresh compile is one with empty stores and the same inputs. The
  committed layout, with the routes that stand in it, is one of those inputs (S2). Any
  difference between a normal compile and a fresh compile is a bug. A saved elaboration is keyed
  on the content of every file it read (the source, what it imports, its entity lists), not
  on a path.
- **U2.** A step's result depends only on the data passed into it. Stores key on the content
  of that data.
- **U3.** A change re-runs only the steps and units whose inputs changed.
- **U4.** The same inputs give the same result. No step reads a clock.
- **U5.** Effort inside a step is counted in work units. A wall-clock limit can stop a step
  and report it unfinished. It never produces a different stored result.
- **U6.** The toolkit promises nothing about how long a step takes. Each step reports its
  time.

## 10. The make script

**What it is**

- **B1.** A make script is Python that imports the toolkit. How it is structured and run is
  the player's business.
- **B2.** A make script reads source files only. It never reads or writes a real game. With
  no cells to stay off (Z5) it designs for open ground.
- **B3.** A compile produces one or more layouts, its reports, and a verdict. Applying a layout
  to a real game is a separate command, outside the script.
- **B4.** A script may write any number of layouts from one routed design, each holding the
  instances the script names by path (M3). The player applies each one, by a command or in a
  plan (K15).
- **B5.** With no script, the toolkit runs its default compile. That default is an ordinary
  shipped script, short enough to read and copy. It counts the roboports a design holds before it places more. It takes the force (F2) from
  `fk compile --research`; without it, it stops with that error.
- **B6.** `fk compile` runs a script, reports progress from every step, and honours a stop
  request between steps and between nets. `--background` runs it in the background.
  `fk build` is no command: it is a misuse that says the compile to write.

**What it can call**

- **B7.** Every toolkit command is a function that returns data. The command line prints what
  the function returns.
- **B8.** Each step is a function. It takes documented data and returns documented data: the
  netlist, the ask table, the routes, the layout rows.
- **B9.** The router and the judge can be called for a whole compile, for one unit, and for one
  net. A whole compile's routes are the calls for each unit in turn, innermost first, each on the
  layout the call before returned and given the unit records the calls before returned: the
  same routes, failures, unit keys and hulls. A make script may route one module kind alone,
  with given parameters, in its own frame, its edge ports the ends of its nets and its asks its
  own, and paste that module's routes at each copy of it, at any turn: the pasted pieces are
  named by the nets the outer design's router reads for that copy's parts (its joined nets), so
  the top level's route keeps them as standing (S2).
- **B10.** Each check is a call. The script chooses which checks run. A script's own findings
  appear in the same report and verdict as the toolkit's.
- **B11.** Step data can be searched by net, role, kind, area and instance path.

**What it can do with the results**

- **B12.** A script may read and change the data between steps, and may create, alter or remove (`remove_net`, `remove_instance`)
  instances and nets. Anything it changes is the player's (S1). A net a script adds joins the
  nets it meets at a port, as a written net does.
- **B13.** A step's result is a value. A script may hold several candidates, compare them, and
  pass on the one it chooses. Nothing is committed until then.
- **B14.** A patch is script code placed after a named step. It is applied again on every compile.
  It names its target by its cell relative to the enclosing module, together with the kind it
  expects there. A patch changes pieces that stand and cannot add one. One patch may name
  several targets and is one step; each target it misses is reported under the patch's name with
  its cell.
- **B15.** A patch that finds nothing, or something else, at its target is reported by name on
  every compile. It is never skipped silently.

**How it behaves**

- **B16.** Toolkit calls report design problems as data. A call raises only for a broken
  invariant or a misuse of the call. A path that names no file (a design, a kept reading, a
  terrain file) is a misuse whose message gives the full path looked at, the folder the script
  runs in, and the command that keeps such a file.
- **B17.** A step's result is saved when the step returns. A script that stops or fails loses
  nothing, and running it again resumes from what was saved.
- **B18.** The functions and data shapes a script uses are part of this spec. They are listed in
  one file and described in one document; changing one is a change to this spec.

**The run context**

- **B19.** A script holds the data. Each step takes the data the steps before it returned and
  returns new data; it never changes what it was given. Options are values (names, lists,
  numbers), never words to be parsed.
- **B20.** `fk compile` runs a script as Python would, with a run context around it. The context
  is what keeps B6, B10, B14 and B15, B17 and J5 for a compile: - **saving:** it saves each step's
  result as the step returns, keyed by the content of the step's inputs and options, and gives
  back a saved result in place of running a step whose inputs are as they were; - **progress and
  stop:** it says a line and writes a report for every step, and takes a stop request before a
  step and between nets; - **patches and findings:** it reports each patch that misses, by name,
  and every finding of every step, the script's own among them; - **the verdict:** it ends the
  compile with the verdict line, and when the script did not call the judge it judges the last
  step's result as saved. Findings from calls that edit the design are reported when the design
  is next given to a step.
- **B21.** The run context holds no compile data and changes nothing the script computes. A
  script run without it gets the same results; nothing is then saved, reported or judged for
  it.
- **B22.** (Proposed, pass 50.) The toolkit ships make-script recipes beside it, each using only the calls of B18, so a script can import or copy them.

**Help and notes**

- **B23.** `fk help` prints the toolkit's start page and `fk help TOPIC` one page of it
  (`fk/help/TOPIC.txt`); `fk help commands` lists the commands, each with its line: its words
  and what it does. A word that is no topic is answered with the topics there are.
- **B24.** The player keeps notes in a folder of plain text files, one
  page a topic (`TOPIC.md`): `notes` in the current folder, or the folder `FK_NOTES` names. A
  page is named for what it is about: a help topic (`plan`), a command (`inspect`), or a topic
  of the player's own.
  - `fk help` ends with the note pages there are, each with its first line.
  - `fk help TOPIC` prints the toolkit's page and then the player's page on it under the
    heading `Your notes`; a topic only the notes have is printed as a page of its own.
  - `fk CMD --help` ends with the player's page on that command, under the same heading.
  - `fk note TOPIC TEXT...` adds the text as a line to that page, making the page and the
    folder if there is none, and says which file it wrote. A topic is one plain word, so a page
    is always a file of the notes folder. The pages are edited as files otherwise.
  With no notes folder, help prints as B23 has it.
- **B25.** An installation may name the commands it serves
  (`FK_SERVES`, command words separated by commas). `fk help commands` then lists those
  commands only, each with its line, and any other command is answered `fk CMD: not served
  here` with a pointer to `fk help commands`. `fk help` is always served. With none named,
  every command is served. A name of two words (`sim table`) serves that one word of a
  command and no other, and is listed with a line of its own. Such an installation gives the
  game itself, so there a command's `--help` says nothing of `--folder` or `--sim`.

**The oracle**

- **O1.** The oracle is a private game that the toolkit starts for a test and destroys when
  the test ends. Nothing in it persists. It is not a place to work.
- **O2.** The oracle starts as a bare world with the stated force's research (F2). The test, written in code, supplies each driver at
  its written rate, or freely where it has none. At a consumer the sink takes up to the
  connection's ask. An intermittent connection is tested alone at its rate; with `rate=0` the
  sink takes only enough to show it is joined. A metered supply gives what its meter gives: its
  stand-in holds no store the design can draw down later, and a driver's figure is what the
  meter put in.
- **O3.** Inside the oracle a script may do four things: paste layouts, set supply and sinks
  at declared connections, advance time, and measure through toolkit calls. It may not run its
  own Lua. A reading that is missing is added to the toolkit as a call.
- **O4.** Oracle time is counted in game ticks. The same layout, test, tick count and game
  version give the same result. A measurement counts once the design's ends agree over three
  windows, the items the layout holds have stopped growing or falling, no item a machine
  waits for that a driver supplies is still filling, and no item a consumer end lacks is piling
  up in the layout by a good part of what that end lacks (a branch not yet backed up to the
  splitter that would send it on). One that does not
  settle within a stated bound of game time says so in its result.
- **O5.** An oracle measurement has the same shape as the judge's table: asked against got,
  for each connection.
- **O6.** In Lua mode the design's entities stand in the oracle with no route between them. A
  toolkit script moves each net's items from its drivers to its consumers. Nothing limits a move
  except the room the consumer has. Supply and sinks are set as in O2.
- **O7.** A Lua-mode measurement is the design's own figure: what each consumer takes and
  each recipe makes when every route carries all that is asked of it. It has O5's shape. It
  says nothing about any route. A connection the script cannot move items for is listed in the
  result.
- **O8.** The oracle reports what it generated for a measurement: the ground it pasted (each
  resource, its cells and amount, stand-in or the given terrain), what each supplied driver gave
  by item and amount, the ingredients it put into machines freely, and the research it granted.
  The report is part of the measurement and is printed with it.
- **O9.** The oracle runs trains on a layout: so many, made of the carriages the call names, each from a stop of its
  own. A train is sent to one of the stops that have room for it, stands there for the seconds asked, and is sent on; a stop
  is taken until its train is out of its block, as in the game (RL17). The result counts the arrivals at each stop and a
  minute, and says for what share of the time the trains drove, were held at a signal, stood at a stop or had no free stop to go to. A train that stands for good, a stop
  no train came to and two stops with no way between them are findings. These trains carry nothing. A measurement (O2)
  may run with trains as well, each in the words that ask a game for one: what they carry between stations is then in the
  figures, and the result says what each train does.
- **O10.** The oracle sends waves of biters against a layout: of the sizes the call names, one when the last is dead, on what
  that left standing. Who comes is drawn from the game's own table of what nests send at the evolution asked, or from a mix the
  call gives, and they come as the game's own attack groups do, 200 at most in one. The land is as wide as the layout and ends at its sides, so
  that none walks round it, unless the call leaves it open. A base stands behind the layout. A wave is held when all of it is dead in the time asked and the base is
  whole; the first that is not ends the run and is a finding. The result says for each wave who came, how many died, what fell, what is
  damaged, and the rounds, fluid and energy used. Every death is counted at its tick. Turrets are filled by hand each second with what the call names, and with fluid until they are full before the first wave, or by
  the design's own nets, which are supplied as in O2, and a turret found with nothing to shoot is a finding. Nothing is mended or replaced between waves, unless the call puts robots into the layout's
  roboports and a stock into its logistic chests: then what falls leaves a ghost, the next wave comes after the rest asked, and the result says how many robots each wave
  cost and what was still missing. What stands on the right side of a power switch has power only through it.

## 11. Default policies

- **P1. The automatic ask.** A connection with no stated rate gets its figure from this policy.
  - A net's total is the lesser of what its drivers supply and what its consumers need.
  - A consumer's figure is the lesser of its own need and the net's supply.
  - A driver's figure is the lesser of its own output and the net's need.
  - There is no fixed split between consumers or between drivers.
  - So a consumer with no need of its own that is alone on its net, such as an end-of-line
    chest, is owed the net's supply, and a source with no rate supplies the net's need.
  - A port where two nets meet passes figures through: to the net on one side it supplies
    what the net on its other side supplies, and needs what that net needs.
  - So at a merge (a module whose one net names its `in` ports and its `out` port), the nets
    written to it and the net out of it are one net (J7); each keeps its figures at its own
    connections (A5), the net out of it is supplied what the nets in supply, and a connection
    short of its figure is named with the net it is written in.
- **P2. Effort.** Unasked, the toolkit tries only the inserters at a connection. The other
  kinds of effort (lanes, ground, width) are tried only when the player asks in the make
  script, for a compile, a module or a net. The belt tier is not tried: the make script names the
  one tier a net is placed at, for a compile, a module or a net, and the lowest tier is placed where it
  names none. The pieces the router places new for a net, its belts, undergrounds and splitters,
  are of that tier, and its width follows from that tier and its ask (N2); the router picks no
  tier, and a faster one is only ever the script's choice. A setting that names more than one
  tier is refused as a misuse of the call. The router never changes the tier of a piece that
  stood before it (the player's, a kept route's), and the pieces it places new for a net are of
  exactly the tier named, slower than what stands or not: where the named tier differs from the
  tier the net's standing pieces are, the route's record names both, and each route record gives
  the tier its net stands at, for the script to read and name. A net the named tier leaves short
  is reported by the judge with the tier named, one belt's rate of it and the ask. A kept route that
  cannot carry its ask at its standing tier stands as it was and is reported short at that tier;
  a faster tier is the make script's to give, by a patch naming its cells. A net is placed once:
  one the judge then finds short is reported, not placed again, and more effort is the make
  script's to ask. The exceptions are a driver end short on a busy lane, which is placed again
  with more inserters, and a balancer's size (N3).

## 12. The corpus

- **C1.** The corpus is a measure of the router. It gives two results for each design: whether
  it routes complete, as the judge grades it, and at which round; and its score: for each
  consumer end, what the routed layout carries in the oracle as a share of the design's own
  figure in Lua mode, and the least of those shares. The share is the route's result with the
  design's capacity taken out. There is no threshold: every score is one the corpus wants to be
  good.
- **C2.** An entry is the design, its layout and its score. The layout, routed at the last round
  if no round is complete, is built in the oracle's bare world and measured, and each consumer
  end's share is stored with the entry. Two things refuse a score: an end where Lua mode makes
  nothing, and a measurement that did not settle. Everything else is reported beside the score
  and refuses nothing: whether it routes complete and at which round, how much of its ask the
  design makes (C4), an intermittent connection against its rate alone, the judge's connection
  test for the reach modes (which are not measured in the oracle), a sushi net's joining (N10),
  and the judge's figures against the game (C5). The report says when a score fell or rose
  against the stored one by more than measurement noise.
- **C3.** The supported game is Factorio 2.1. The corpus is measured again when that version
  changes. An entry states the force it is built and measured for (F2); an entry without one
  is an error.
- **C4.** A corpus design, its asks or its rounds change only for a reason from the design,
  written in the entry. A score changes with each measurement and needs no reason. A design that
  does not make an ask in Lua mode is reported as short by design; its score is the route
  against Lua mode.
- **C5.** The judge is accurate when its figure is within the judge tolerance of the oracle's,
  above or below. A larger gap is a fault in the judge or the lane physics, not in the design.
  The comparison is taken at the design's ends, the connections its top level names in a net,
  which the oracle drives at their asks. A connection inside the design is graded at full
  speed (A2), so the judge's figure there is what the route can carry, and what the game
  meters there is not compared.
- **C6.** The corpus is routed in a few rounds of increasing effort. A design passes at the
  first round that meets its asks, and the result records which round that was.
- **C7.** The judge tolerance, the score's noise (the move in a share that the report calls a
  fall or a rise) and the mark under which an ask is reported short by design are configuration,
  held in the same place as A7's. None of them refuses a score.

## 13. The layout and the game

**The layout**

- **L1.** A layout lists every entity, one to a line: its key, its name, its origin cell, its
  direction and its attributes (recipe, net, underground end and so on).
  An attribute that is a game setting is named as the game's blueprint names the field (a
  splitter's `input_priority`, `output_priority` and `filter`): the router writes it, the judge
  reads it, and the codec and the game's read carry it, under that one name.
  An inserter's `filter` is the exception in form: item names with bars between them
  (`coal|stone`), which the codec turns into the game's whitelist and back.
- **L2.** A key is `<owner>/<local>`. The owner is an instance path, a net, or a cover
  such as power. A layout matches a game by cell and name, never by the game's unit
  numbers.
- **L3.** The toolkit writes a layout in one canonical form. Loading and saving canonical text
  gives the same text.
- **L4.** A layout converts to a blueprint and back without change.
- **L5.** A layout file whose first line names the layout and leaves
  the version out (`fkp NAME`) is read as the current version.

**Invariants**

- **I1.** The writer refuses a layout that breaks an invariant, and this is the only thing that
  stops a compile by itself (J6). The invariants are: two entities on one cell, an entity outside
  its module's area, a key whose owner does not resolve, a duplicate key, a carrier with no net
  or with two nets on one lane, and a line that does not parse. An inserter has no lanes.
  It can carry several distinct nets written with +, subject to the judge's reach and leak checks.

**Writing the game**

- **W1.** A game is written only by the paste and the named calls of part 18 (X10 to X14).

**Lane physics**

- **F1.** The judge and the router hold these rules, each measured in the game.

| where | what happens to the lanes |
|---|---|
| straight belt, turn, underground pair, splitter | every item keeps its lane |
| a belt into the side of a belt | both incoming lanes go onto the target's near lane. A belt fed from one side with nothing behind it is a turn instead, and keeps its lanes |
| a belt into the side of an underground, either end | the incoming lane on the open side goes through, onto the near lane. The lane on the closed side is blocked |
| inserter drop onto a belt across its line | the far lane |
| inserter drop onto a belt along its line | the right lane, whichever way the inserter faces |
| inserter drop onto a turn, a splitter half or an underground end | as onto a belt. An underground exit takes drops from every side |
| inserter pick-up | both lanes, the nearer lane first. An unfiltered inserter takes whatever item its target takes, whichever net brought it: from a belt carrying two nets, an item of one reaching a connection of the other only is a leak (J1), unless the inserter is filtered or its target takes only one net's items |
| inserter drop onto a lane that already carries items | the items coming along the lane go first: it delivers at most the lesser of its rate and the lane's room left past its drop |
| inserter pick-up from a belt its route cannot fill | first come first served along the belt: each consumer, in the order items reach it, gets what still reaches it after those before it |
| a net of several items its route cannot carry whole | each item's shortfall is shared first come over that item's own connections, never onto another item's |
| splitter with a `filter` | the filter's item goes out only on the `output_priority` side (the left where none is set), every other item only on the other side, each keeping its lane. Where nothing on the filter's side takes its item, the item waits at the splitter and stops its lane behind it, every item on that lane with it; the other lane runs on (measured on 2.1.27: iron filtered left, copper on the same lane stopped after 57 plates, copper on the other lane ran on at its full 2.5/s) |
| drill drop | the near lane |
| pipes | no lanes |

  Two underground ends of one kind on one line within its reach whose tunnels face each other
  with nothing between (two exits back to back, two entrances pointing at each other) are linked
  by the game as it builds them, which turns one of them round. The judge reports such a pair,
  and the nets it carries are not connected; the router places no end where one would form.

- **F2.** Rates of belts, inserters and pumps come from the game's data, not from this file. A
  script reads the same data (`game_facts`, `Catalog`), and what a machine works at with given
  modules and beacons (`machine_work`, A2).
  The force a compile is for (its research: none, all, or named technologies with their
  prerequisites) is stated by the make script, once. The judge, the router and the oracle
  read that one statement; the hand sizes it gives come from the game's data. A step that
  needs a hand size with no force stated stops with an error that lists the options. The
  design does not state a force.
- **F3.** The game's data is one data set: every file read from one game with one mod set, each
  regenerated from a running game by a tool of the toolkit. The default data set is the
  supported game's (C3); another is read from another mod set into a data set of its own name
  and chosen for a compile by that name, once. A file a named data set lacks is the default's.
  A script reads it through the catalog: every entity and every recipe, and what a burner burns.
- **F4.** A technology's prerequisites, the recipes and qualities it unlocks, the bonuses it
  gives and its cost are data from the game: units, time per unit and science packs per unit for
  one researched in labs, or the trigger for one researched by doing something. A total over
  prerequisites is the script's own sum.

## 14. Pictures

- **V1.** `fk picture LAYOUT` draws a layout as the game draws it and writes an image file. As
  a call it returns the file's path, its size in pixels, the box of cells it shows and the zoom
  it was drawn at.
- **V2.** A picture is drawn in the viewer. The viewer holds only the layout being drawn; it
  never reads or writes a real game, and nothing in it is kept except the image.
- **V3.** The picture shows every entity of the layout at its origin cell and direction, with
  the attributes the game draws (recipe, filters, wires, modules), on open ground. With a
  terrain file, the ground is the terrain file's: its water and other blocking tiles, ore,
  cliffs, trees, rocks and nests. A tree, rock or nest where the layout builds is left out,
  as building there clears it.
- **V4.** No time passes for the layout: nothing moves and no machine works. Every net's belts
  are drawn full of the net's items, each lane with the items the design puts on it, and its
  pipes full of its fluid, unless the player asks for empty nets. Nothing else holds items.
  Where a net's items are not known, its carriers are drawn empty and the result says how
  many. A picture shows what was built and what each net carries, never how it runs.
- **V5.** The player gives the box of cells to show (default: the layout's box plus a margin
  of 2 cells) and the zoom, as pixels per cell (default 64, the sprites' own resolution).
- **V6.** A picture larger than the game draws in one piece (16384 pixels a side) is drawn in
  tiles and joined. The zoom is never lowered without the player asking.
- **V7.** A make script may call `picture` between steps, on any layout it holds. The viewer
  is not a real game, so B2 is unchanged.
- **V8.** When the viewer cannot start (the game is not installed, no graphics device, the
  calling library is missing), the call says so as data and draws nothing. It never raises
  for that (B16).
- **V9.** A picture is a report. No step takes one as input, so reuse (section 9) does not
  cover pictures.
- **V10.** `fk draw LAYOUT` draws a layout as a plan and writes an SVG file. It needs no game and runs
  wherever the toolkit does. Every entity is its cells in a colour of its kind: a belt with its direction and
  in the colour of its net, a hand from the cell it takes from to the one it drops on, a machine with its
  recipe, a rail as its curve, a signal by its kind, a train stop with its name. Modules are outlined and the
  outermost named, and each entity carries its key as a tooltip. Asked for blocks, it draws rails in colours by the
  block their signals put them in. It draws what stands in the layout, never how it runs.

## 15. The planner and its plans

A plan is a file played on the planner, a private copy of the run's game. Its actions are also
commands on the live game (K17).

- **K1.** Every statement of a plan starts when the play does. No statement waits on the line
  above it; the only order is what blocks write (K2).
- **K2.** In a `[ ... ]` block each item starts once the item before it is done. In a `( ... )`
  block the items start together, and the block is done once all of them are. An empty block
  is done at once. Blocks nest, and the file is one `( )` block. A comma that ends a word
  separates statements as a newline does; a `(` inside a condition belongs to the condition.
- **K3.** An action (`paste`, `remove`, `decon`, `game`, `save`, `speed`, `stop`,
  `warn`) acts as soon as it starts and is then done. A trigger (`on NAME [repeat TIME] when COND
  do ...`) is done the first time it acts; with `repeat` it goes on acting. `when COND` is done
  once its condition holds; `at TIME` once the game is at that time, at once if it is past it;
  `at +TIME` that long after it starts. Done means has acted: a paste is done when it is pasted,
  not when it is built.
- **K4.** A trigger in a `[ ]` block acts once the item before it is done and its own condition
  holds.
- **K5.** A wait (`when`, `at`) that nothing waits on, one not followed by an item in a `[ ]`
  block directly or through the blocks between, is refused before anything runs. The refusal
  names the line and what to write instead.
- **K29.** A plan line whose action has fewer words than the action takes, or a word that is
  no cell (`@X,Y`) where the action takes one, is refused before anything runs. The refusal
  names the line and writes the action with its words (`recipe @X,Y MACHINE RECIPE`). A wire's
  end is a cell and the entity on it (`wire @X,Y NAME @X,Y NAME red`), with its connector
  after a dot where it has several (`decider-combinator.out`). A word that is no area
  (`X0,Y0,X1,Y1`) where the action takes one is refused the same way, and so is a word after
  the area of a `remove` or a `decon`: they take all that stands there. The cell of a layout
  comes right after its file (`paste FILE @X,Y ghosts`, `remove --dropped FILE @X,Y`); a cell
  written without its `@` or later in the line, or a word the action does not know, is refused.
- **K30.** Where an action takes a direction it reads `N`, `E`, `S`, `W` as a layout writes
  them, as well as `0`, `4`, `8`, `12`; any other word there is refused as K29 has it.
- **K31.** An action that names an entity, item, recipe or technology the game does not have is
  refused with the name: `nothing in the game is named 'X'`. A play refuses the plan before
  anything runs, naming the line; a command refuses before it asks for a game.
- **K6.** The play ends at its `end` line's time (`end 8h`, `end +2h` from its start). With no
  end line it ends at the first look that finds every statement done. A `stop` action and `fk
  sim stop` end it at once: `fk sim stop` stops the game's time where it is, in the middle of a
  run of time too, and the play ends at that tick. The planner stays up unless the play
  started it.
- **K7.** The game is looked at every 10 game seconds while a started statement waits on a
  condition, and at each `at` time; when nothing waits, time runs on without a look. At a look,
  the started statements are read in the file's order until none more is done, so what a look
  does starts what waits on it in the same look; after an action the game is read again for the
  statements read after it. A look reads what the conditions it comes to ask, and no more
  (X23). The time between looks is a parameter of
  the play, 10 game seconds unless the script names another, one tick at least. A condition
  that comes true between two looks is acted on at the later one, so a play that looks every
  game second goes on within a second of what it waits for.
- **K8.** A play from a `from` line saves checkpoints. A checkpoint's key is the `from` line and
  every statement started by then: its place in the blocks, its words, and the content of the
  files it read if it had acted. A rerun resumes from the newest checkpoint whose key the plan
  still gives, at a tick not past its end; an edit to what had not started keeps it. The rows of
  the record are written once for all the checkpoints of a play, and those of a resumed play go
  on from the rows of the one it resumed from. How long one is kept is K38.
- **K9.** However a play ends, each statement never done gets a line: a condition's last look
  (the tests that held it, with what the game read), an `at` whose time did not come, or the
  line a statement that never started waits on.

**The planner game**

- **K10.** The planner is a private game on the player's machine, started from the run's own map
  at its first tick, or with no map from the planner's own scenario: a lab surface with no
  cliffs on a force of its own, everything researched. It never touches the live game. A
  planner that was up before a play is up after it, a kill of the play included, but for a
  kill in the moment the play restarts it on a save; one the play started for itself ends with
  it. Or it
  begins fresh from a kickoff: a new map made from map-gen settings and a seed, with nothing
  researched, kept as save state `bare`; the kit is then set up on it by one generic Lua call
  (X14) from a file the player can copy and change, and the result kept as save state `start`,
  where a plan's `from start` begins. Its report says what the kit placed and what it could not.
  A fresh start's map holds one player of the force, offline, a spectator with no character: a
  headless game whose force has no player charts nothing, and with one its radars reveal ground
  as they do in a game a person plays. The map has the ground, ore, cliffs and rocks its seed
  gives a new map. A start may be asked for with no player, and then says that it charts
  nothing.
- **K11.** Time stands still in it except while a play moves it on. The same save with the same
  actions gives the same game. While nothing moves its time it takes next to nothing of the
  machine; it is as fast as the machine allows, or as `speed` says, from a play's start until the
  play's process is gone, a kill included.
- **K12.** A save state is named, and can be saved, loaded and listed.
- **K13.** Every write and read of part 18 works on the planner by the same calls. The planner
  adds only time control, save states and building that is free.

**The plan is a web of actions**

- **K14.** A plan has no stages. It is actions and the conditions they wait on (K1, K2). A
  sequence is a `[ ]` block, and it is one action among the others.
- **K15.** A `paste` takes a layout a compile wrote, or one entity by name at a cell (X12);
  either written with `force` asks the game for the ground under it (X10). Which
  instances a layout holds is
  the make script's choice (M3), and a script may write any number of layouts from one routed
  design.
- **K16.** An action may be given a name. A condition may wait on a named action: on its being
  done, or on what it pasted being built. `flow ITEM >= RATE` holds when the game made that
  much of the item per second over the last game minute. A paste that marks upgrades is built
  when the upgrades are done. A paste is built when every piece it pasted stands as pasted,
  direction included: a piece it turned where it stood is built once it stands turned. A wait on
  a paste being built that never holds says, in its line (K9), what of the paste was not built.
  `have ITEM` is what the force's logistic networks hold of the item now, as the game counts
  it.
  On a layout paste marked `strict`, built checks every originally requested name and cell
  for a standing entity with the meaningful facing (X7), including any the game refused. A
  piece whose facing has no meaning may stand facing another way than it was pasted, on the
  same cells.
  Otherwise it tracks the accepted work as before. Straight pipe has no meaningful facing.
  Recipe, wiring and settings are checked separately by comparison.
- **K17.** Each action of a plan is also a command, written with the same words, that acts on
  the live game or on the planner. The live game is driven by those commands.

**What a play records**

- **K18.** A play records every action: when it started, when it was done and what it changed
  (X16). For a paste it also records when the last of it was built.
- **K19.** A play records the game at a fixed interval of game time: what the force made and
  used of each item, what stands, ghosts by kind, construction robots and logistic robots busy
  and idle, research, what the force's logistic networks hold and what of it is owed (K34), its
  alerts (K25, K32), and its electric networks, pollution and evolution (K33). The interval is
  a parameter of the play, one game minute unless the script names another. It also
  takes a capital read, unpriced, as the play starts, as it ends and at an interval of its own
  (60 game seconds unless the script names another; 0 for none): over the force's surface, each
  crafting machine name and recipe with its count, crafts finished since the read before,
  machine-seconds run, mean crafting speed, entities by status and modules in them; drills, labs
  and beacons by status; every other standing entity by name; every item by where it is (chests
  by kind, belts, machine inputs, machine outputs, inserter hands, robot cargo, the ground, every
  other inventory); robots in the air and in roboports; research done and under way.
- **K20.** The record holds every item and entity the game has. No list of watched names is
  built in.
- **K21.** A plan may ask for a view of part 18 at a time or on a condition: an area's reading,
  a walk of a net, a comparison with a layout. Its result goes into the record.
- **K22.** The record is data, one row for each interval and one for each action. Every table
  and line a player reads is made from it afterwards.
- **K23.** Two plays' records can be compared: for each named action, when it was done in each,
  and each item's totals at the same game times.
- **K27.** The table is the lines a player reads of one record (K22):
  - a row for each interval, or for every Nth and the last where a step is named: its game
    time to the second, what was made of each chosen item since the row above (the first row
    has none above it and shows `-`), ghosts, robots busy of all, research; two rows in one
    game second show as one, the later;
  - the chosen items are the ones named, else every item the play made, the most made first.
    A column count, where one is named, keeps that many; no item is left out without one;
  - a line at each action's time with its words and, under it, everything the action found
    (X16): what a paste did not paste and why, what a call was refused;
  - a line at each view's time (K21) with its result in full;
  - where the play stopped on a failure, a line saying so with the reason (the record keeps
    the reason: the line and words of the action that failed, and what it said);
  - each never-done line (K9).
  A script may add columns: a function of the record that gives a heading and a cell for each
  interval row. The toolkit's capital script (`scripts/capital.py`) gives two, working and idle, priced
  from the record's capital reads (K19); infrastructure stays in that script's own output.
- **K28.** `fk sim table RECORD` prints a record's table. `--items
  NAME,NAME`, `--columns N` and `--step N` choose the items, the column count and the row step;
  `power`, `pollution` and `evolution` among the names of `--items` add the columns of K33;
  `--with FILE.py` adds the columns that file's `columns(record)` returns. It reads the record
  file alone and needs no game.
  A material basket uses the same machine and recipe assumptions and shares coproducts
  across targets. K19 interval rows give separately measured production and use rates.
  A script can state per-item lab and roboport input demand and cap external refill.
  The result lists per-item supplies and sink rates, free ingredients outside the design,
  and depletion under declared inventory and refill assumptions. Physical delivery is separate.
- **K25.** A headless game has no player to hold the game's alerts, so a play reads its own from
  what stands, at each interval and, the kinds a condition asks, at each look: the force's
  entities destroyed and what it
  destroyed since the map began (`lost`, `kills`), its entities not at full health (`damaged`),
  ghosts whose item no logistic network of the force holds (`no-material`), ammo turrets
  with none (`no-ammo`), and the kinds of K32. A condition reads them: `alert KIND [NAME]
  [OP N]`, of NAME or all; with no comparison it holds while there is one at least. A kind that
  is no alert is refused with the kinds there are.
- **K26.** An action that writes or reads a place may end with `on SURFACE`: it acts on that
  surface of the game (another planet, a space platform's `platform-N`), and a wait on what it
  pasted being built reads that surface. A paste on a space platform first pastes foundation under
  every cell it occupies that is empty space, as tile ghosts the hub builds from what it holds, or
  at once where building is free; a cell joined to standing foundation by no chain of cells is
  one the platform never pastes: it gets nothing, and a warning names it. No platform is made
  free, on the planner either: a platform asked for waits until a rocket the player built is
  launched with its starter pack.
- **K32.** The alerts also hold, each by entity name and as the game stands at the look:
  - `no-power`: the force's entities that take electric power and have none or too little;
  - `no-fuel`: its burner entities with nothing burning and no fuel held;
  - `no-storage`: each of its logistic networks with a roboport whose storage chests have no
    empty slot, under the name of a roboport of the network;
  - `no-robots`: its ghosts and its orders (an entity ordered out, an upgrade ordered) that a
    construction area covers while no network covering them has a construction robot free;
  - `out-of-reach`: its ghosts and its orders that no construction area covers;
  - `no-research`: its labs, while nothing is being researched and the research queue is empty.

  `fk alerts` reads a game's alerts at once, on the live game or the planner, with the options
  a view takes (`--sim`, `--folder DIR`, `--from SAVE`). It prints a line for each kind that
  has any: the kind, its count, and each name with its count and the cells of the first few it
  counts (`--cells N`; 4 unless named). Its exit code is 1 while any alert stands; `lost` and
  `kills`, totals since the map began, do not count as standing.
- **K33.** Each interval row also holds: for each electric network that holds a pole of the
  force, the energy it made and used since the network began and the fraction of its demand
  that was met at the row's tick (1 where nothing asks); the surface's pollution, all of it;
  the enemy's evolution on the surface. The table shows them when asked by name among its
  chosen items, where they are no items and the items shown are the other names, else every
  item: `power` gives the mean power all the networks made and used since the row above and
  the least fraction met among them; `pollution` the surface's total; `evolution` a percent.
- **K34.** A condition also reads:
  - `robots construction|logistic [idle|busy] [OP N]`: the force's robots of that kind in its
    logistic networks, all of them, or those with no job, or those with one;
  - `free ITEM [OP N]`: what its logistic networks hold of the item less what is owed out of
    it: the item each ghost is built from, what ghosts and item requests ask for, and the item
    of each upgrade ordered. It is below 0 while more is owed than held;
  - `finished @X,Y [OP N]`: the crafts finished by the crafting machine standing on that cell
    since it was built, 0 where none stands;
  - `arrived NAME`: the spidertron of that name stands with no destination left. It does not
    hold while no spidertron has the name.

  With no comparison a count holds at 1 or more.
- **K35.** `research` skips a name already researched: a line says which, and it is no
  finding. A technology may be named without its level (`mining-productivity`): it is the
  first of its levels not researched yet, and K31 takes the name as one the game has. A
  technology with levels left, an infinite one among them, is queued at its next level, and a
  line says which. So one trigger refills the research queue each time it runs empty, for as
  long as a play runs: `on keep repeat 1m when alert no-research do research A B C`.

**A play that runs on its own**

- **K36.** `fk sim play PLAN --background` starts the play in a process of its own, with no
  console window, and returns at once, saying the files its lines and its record go to. Every
  play keeps its lines in a file beside its record, in the background or not. `fk sim status`
  says where the folder's play is: running or ended, the game's time, the last lines it
  printed, and once it has ended how it ended (its end line, every statement done, a `stop`
  action, `fk sim stop`, a failure with its reason) and its never-done lines (K9). `fk sim
  read` prints what the play has printed since the last `read`, so a line is read once;
  `--all` prints every line, `--grep TEXT` only the lines that hold TEXT, and `--until TIME`
  (`1h40m`, or `+10m` from where the play is) first holds until the play is at that game time
  or has ended. `fk sim stop` ends a play that runs (K6); with no play running it stops the
  planner. One play runs on a planner at a time: a second is refused with a line that names
  the first and says how to look in. `fk sim run TIME` plays a plan of one line, `end +TIME`:
  time moves on that long with no plan.
  While a play moves the planner on, a view of it (`fk look --sim`, `fk inspect --sim`, `fk
  stock --sim` and the other reads of part 18) works: the read is one call, the game answers
  it between two ticks, and its first line says the tick it read at. A load of a save state
  (`fk sim load NAME`, a view's `--from SAVE`) restarts the game, so while a play runs it is
  refused with a line that names the play and says how to look in.
- **K37.** Play and run with `--new-record` check for a record or log of that name
  before starting and refuse an existing one. The record of a play that has not ended is readable. Before each run of time the
  play adds the rows made since the last to the record's file, each as one whole line; a
  reader takes the whole lines, so it gets every row so far and no part of one. When the play
  ends the file is replaced, whole, by the finished record. `fk sim table RECORD` (K28) prints
  the table of a play that has not ended from its rows so far, and says that it has not ended.
- **K38.** A checkpoint (K8) is kept for 1 hour after its last use: being saved, loaded or
  resumed from. A play from a `from` line clears the older ones as it starts, each with its save
  state and the rows no other checkpoint shares, and says how many and how much. The time counts
  back from the folder's last use before that play, so the first play after days away still has
  what the last one left. `FK_CHECKPOINT_HOURS` names another number of hours; 0 keeps them for
  good. The player may have chosen checkpoints kept longer, 24 hours after their last use at
  most: `fk sim checkpoints [PLAN] --keep WHICH [--for TIME]`, for 24 hours unless `--for` says
  less. WHICH is a checkpoint's name, or a game time: the one PLAN would resume from if it ended
  then. Its rows stay with it. To ask is no use of it, and changes no other's time. A save state
  under a name the player gave is never cleared. `fk sim checkpoints` says how many there are by
  age, their size, which were asked for and what `--clear` would remove; `--clear` removes it;
  `--older TIME` names the age for either, and one asked for longer stays.

**Sizing**

- **K24.** The ratio calculator answers, for an item and a rate, the machines and raw inputs it
  takes, with every machine at full speed (A2), with the modules in them and the beacons round
  them that the script names. A make script may call it to fill a parameter (M11). The rate
  planner answers, for a design as built and its ask table, what each machine connection carries
  in steady state when the output ends take their asks and everything upstream backs up to them,
  as Lua mode measures it (O7): its planned rate, its nominal rate (A2 without `duty=`), and the
  `duty=` that asks it. A design that cannot make an ask is
  reported short by design, by how much, with its bottleneck. A net's draw is shared over its
  drivers in proportion to what each can give. What it cannot plan is listed with the reason.

## 16. Covers

A cover is the entities that serve others across an area rather than along a route: power
poles, roboports and beacons.

**The tools and the script**

- **Q1.** There are three cover tools: `place_poles` places poles, `place_roboports` roboports and
  `place_beacons` beacons. Each is a step (B8): it takes a layout and the targets to serve, and
  returns a layout holding only its own entities, with its findings. It changes neither the
  layout it read nor a game.
- **Q2.** A cover is data, and what becomes of it is the player's choice. The make script may
  add it to a factory's layout, write it as a layout of its own, change it, keep an earlier one
  in its place, or drop it. It reaches a game the way any layout does, by a paste the
  player runs (X10, B3).
- **Q3.** A cover tool decides from its inputs alone (U2). It reads no committed layout, keeps
  nothing from an earlier compile and has no rule of its own for keeping an entity. An entity the
  player wants to stay is one the player passes in as standing: it is worked around and counted
  as serving, never moved or removed (S3). `join_standing(layout, reading)` passes in what a
  reading (X1) shows standing: it returns the layout with the reading's electric poles, the
  copper wires between them, its roboports and its sources of power (ghosts among them,
  nothing ordered out), and the keys it gave the poles and the roboports.

**What a cover serves**

- **Q4.** An entity is in a pole's supply area or a beacon's effect area when one of its cells
  is, and in a roboport's logistic or construction area when its centre is (the game's tests).
  What each cover serves:
  - **power**: every target that runs on electricity or feeds it (a generator, a solar panel,
    an accumulator, an energy interface) is in a pole's supply area.
  - **robots, logistic**: every logistic chest and logistic gate among the targets is in a
    roboport's logistic area.
  - **robots, construction**: every target is in a roboport's construction area.
  - **beacons**: every target machine is in the effect area of as many beacons as the player
    asks for it.
- **Q5.** `place_roboports` has the two modes `logistic` and `construction`. The player names one; a call
  with neither is an error that lists both.

**Connection**

- **Q6.** A power cover is one electric network for each power net id it is given (M26). Two
  poles join when the straight-line (Euclidean) distance between their positions is within the
  lesser of their wire reaches. Every pole of one id joins the others of that id through poles
  of the cover, or through standing poles the player passes in. Poles of different ids are never
  joined (Y13).
- **Q7.** A robot cover is one logistic network. Two roboports join when their logistic areas,
  which are squares, touch or overlap: the gap between them is zero along x and along y
  (Chebyshev distance). Every roboport of the cover joins the others through roboports of the
  cover, or through standing roboports the player passes in.
- **Q8.** Beacons have no connection rule.
- **Q9.** Supply, logistic, construction and effect areas and wire reaches come from the game's
  data (F2) and are worked out from cell, size and direction when needed (G6).
- **Q12.** A power port of a switch is served by a copper wire from a pole of that port's power
  net to that side of the switch. The poles of a switch's two sides are not joined to each
  other, and may stand within reach of each other (Y14).
- **Q13.** `place_poles` takes one pole kind, or several in order of preference. The first is
  the kind it places. A later kind is placed only for what the kinds before it cannot do: a
  target none of them has a free spot to supply, a gap no chain of poles of one of them bridges,
  a switch side none of them reaches. A call that names one kind places only that kind. The
  findings (Q10) and the one network for each id (Q6) hold across the kinds. A call that names
  no kind is an error that lists them.

**Findings**

- **Q10.** A cover tool reports, as data, what it could not do and repairs nothing (R2, J6): a
  target it leaves unserved, an entity of the cover that serves no target, and a cover that is
  not one network, listing its parts.
- **Q11.** Each cover has a check that is a call (B10). It reads a layout as it stands, whatever
  placed it, and reports the same findings. A kept cover that no longer serves its targets is
  reported on every compile that runs the check. A pole placed only to carry a circuit wire is not a
  power pole: the power check reads it as neither part of a network nor idle.
- **Q14.** The power budget has a check of its own that is a call (B10). For each power net id
  of a layout (M26) it weighs what the net's sources of power make against what its consumers
  draw at full work; ids a power switch joins are weighed as one. It reports `power-short`
  where the consumers draw more than the sources make, with both figures and the kinds that
  draw most, and `no-source` where a net has consumers and nothing that makes power. A source
  the player passes in as standing counts (Q3). The figures are the game's (F2): a consumer's
  energy use, with the consumption its modules and the beacons that reach it give it, and its
  drain; a machine that burns fuel draws no electricity; an accumulator is neither a consumer
  nor a source; a solar panel counts at its average over a day, and a finding that counts one
  says so. A net with a source whose output the game's data does not give is not reported
  short.

## 17. The language

**Files and names**

- **M1.** Source is `.fk` text. A file holds module definitions, kind definitions, parameters,
  and the statements of its top level, which is itself a design.
- **M2.** `import NAME from "FILE"` brings in a module, a kind or an interface of another file: the one beside
  this file, else the library's. A file never imports itself, so one with a library file's name can use that one.
- **M3.** Every instance, port and net has a path: its own name after the names of the instances
  it stands inside. A path is stable across compiles. A make script names things by path.
- **M4.** A line the parser refuses says the line to write instead.

**Instances and kinds**

- **M5.** An instance is `name = Kind<params> @(x, y, rot r)`: a kind, its parameters, its
  origin cell and its turn (G8), or the face it stands by in place of the cell and the turn (M47).
- **M6.** A kind is a module, a `Stack` or a `Literal`. The core has no machine kinds, no row
  kinds and no bus kind.
- **M7.** `kind Name = Kind<params>` names a kind with some parameters filled.

**Parameters and expressions**

- **M8.** A module or a file may declare parameters, each with or without a default. `$name`
  stands for the parameter's value.
- **M9.** A number may be written as an expression over parameters: `+ - * /`, parentheses,
  `ceil`, `floor`, `min`, `max`, `width` (M50). An expression has no conditions, no loops and no calls into a
  game or a catalog.
- **M10.** Where a whole number is expected, an expression that gives a fraction is an error
  that names `ceil` and `floor` (G23). A unit is written outside the expression: `rate=($columns
  * 0.9)/s`.
- **M11.** A parameter with no default and no value from the make script is reported by name,
  as is every expression that depends on it. The toolkit never picks a value.
- **M12.** Every compile reports each parameter and expression with the value it came to.

**Modules**

- **M13.** A module is a named design with parameters, ports and statements. It may state its
  area as a `box` or a `shape` about its origin (G3). A box's cells may be expressions. A module
  that states no area and stands nothing has an origin and ports only, each named from a cell
  about its origin as any port is (the library's merge).
- **M14.** Nothing outside a module reaches inside it except through a port: no net, no wire and
  no power net. This holds whether or not the module states an area. A module that states an
  area is shut both ways. A net written outside it places nothing inside its box and reaches it
  only at its edge ports: a joined net's outer part ends at the port's edge (M16), whether or
  not its inside stands, and whatever stands inside, and the inside part is placed inside the box
  from that edge. The inside part is read alone in its box: where the module's own pieces carry
  it, nothing is placed for it; where they do not, it is routed inside the box from the port (from
  the module's own piece on the cell by the port, where one stands). A machine end its own hands
  already take from the module's line is carried; where the rest lack only their hands, the part
  is those hands, each from that line, and nothing else is placed. This holds for belts and
  pipes, and for a net with seeds or a held route of the player's: each seed goes with the part
  whose box holds it. A net written inside places
  nothing outside its box, whatever it ends at: a machine inside the module or the module's own
  edge ports. A box inside a box follows the same rule at each level. Where a net does not fit
  under the rule, the router says so, naming the module it is held to or shut out of. Both
  moves have named exceptions the make script gives in the route call's options, for a compile,
  a module or a net: a net that may place through the boxes of modules it is not written in, and
  an inside net that may leave its own box.
- **M15.** Which modules are routed and stored as one is the make script's choice.

**Ports**

- **M16.** An edge port is the edge of one of the module's cells (G13, G14). A belt or a pipe
  crosses it. A port that names a lane is that lane of the belt; one that names none is the
  whole belt. To a route a belt or pipe port is a connector on that edge, taking no tile on either
  side: a route on either side ends with its own piece on its cell by the edge, its last belt
  pointing across or its first belt fed across, and may turn on that cell. Nothing is placed for
  the port, and nothing standing across the edge is read to say where or how the route ends.
  Two ports with one cell between them are joined by one piece on that cell. Two ports on one
  edge, with no cell between them, are joined with nothing placed where the items cross the edge
  the way the consumer takes them, on its lanes; where they do not, the router refuses the net
  and names both ports. Two nets on the two lanes of one belt cross a port as that one belt,
  on each side of it. A net names a pair port by one of its lanes (`ab.l`, `ab.r`); a net naming a pair
  port whole is an error. A port's name is written once in its module: a second writing of a
  name already a port is an error naming the line of both.
  A module's `in` port and `out` port may stand on one edge, one facing in and one facing out
  (the west edge of a cell is the east edge of the cell to its west, G16): they kiss.
  When a module states an area, its edge ports are on the edge of that area to be reachable
  (M14): an edge port whose edge is not on the area's boundary is a finding naming the module,
  the port and its cell and side, saying it cannot be reached from outside the module.
- **M17.** A cell port is one or more of a module's cells, in any shape: a machine's own cells
  where it stands on one, a single cell, a row, a ring. It is written as cells and boxes together,
  `@cells (0, 0) box (2, 0) (4, 0)`. An inserter outside the module takes from one of
  those cells or drops into one: from whatever of the module's own stands on them, never from what
  another module has there. The router places that inserter as it places any route piece (N2),
  and where the port has several things on its cells it chooses which to meet, by the way the net
  comes and which have a free cell beside them, and meets more of them where the hands at one do
  not carry the ask.
  A cell port has no lanes and is never written with `|`. Each net that ends there is a net of
  its own, owed its own hands and asked only its own items, and nets that end there are never
  joined (N1).
- **M18.** A wire port names an entity of the module's Literal and one of that entity's
  connectors. It makes connectivity only and states no signals.
- **M19.** Every module has one power port, which need not be written. A switch module has two
  written power ports, each a copper connector on a named entity.
- **M20.** An edge port or a cell port states its direction and its items, and carries its own
  ask (A5). Where the port stands on a machine, the ask comes from the Literal's entity: its
  recipe, modules and beacons (A2).

**Stacks**

- **M21.** `Stack<cell=Module, n=COUNT>` is COUNT instances of one module in a line. The
  module's mating ports come in pairs: an `out` and an `in` port with the same items on the
  same lane on opposite sides (a pair port mates lane by lane), and each pair meets when one
  cell stands after another.
  The step from one cell to the next follows from the mating. A pair may run against the
  others (a belt that flows the other way): it mates backwards, and gives the opposite step.
  `along=PORT` names the port the Stack grows across; naming an `in` port grows it upstream, so
  the end the items leave by stays where it is as COUNT rises. A Stack of none stands and holds
  nothing; a Stack of one needs no mating. Two rail ports on opposite sides (RL5) mate as well. A
  track has no direction, so where only rail ports mate the Stack grows to the right or down
  unless `along=` says.
- **M22.** A cell's other ports are named by index: `s[k].p`, `s[-1].p` for the last cell,
  `s[*].p` for every cell. A port that neither mates nor is named by a net is reported as a
  warning.

**Nets and power nets**

- **M23.** A net is `net name [words]: drivers -> consumers`. Every connection is a port, by
  path.
- **M24.** The words a net may carry are its reach mode (N3), `hold` (S5) and `limited`. A
  connection may carry `rate=` and `intermittent`.
- **M25.** `intermittent` requires a rate. The route must carry that rate at the connection,
  tested with the net's other consumers not drawing, and the connection is left out of their
  test. `rate=0` means only joining is owed.
- **M26.** A power net is written only to reach a switch's port: `power labs: sw.right ->
  labfield.power`. Every other power port is in its parent's power net. The compile gives each
  power port a net id, and two things are electrically apart exactly when their ids differ.

**Literals and settings**

- **M27.** `Literal<file=...>` brings in a blueprint or an entity list whole, about the
  Literal's origin (G19). Its entities are the player's (S3). A Literal has no ports and is
  never a connection.
- **M28.** `set ENTITY: field = value` sets a game field of a named entity of the module's
  Literal, or its modules (M38). The value may be a parameter or an expression.
- **M36.** A Literal's other parameters are put into its file where it writes `$name`.
  `$name.underground`, `$name.splitter` and `$name.belt` put in the entity of that type that
  runs at the belt speed of the entity `$name` names, read from the game's data. Where the game
  has none at that speed, or more than one, it is an error that names the entity.
- **M37.** An instance's kind may be a parameter: `u = $machine<recipe=$recipe> @(6, 1, rot 3)`.
  The parameter holds a word, the name of a module, a kind, `Stack` or `Literal`; a word that
  names a kind, here or as a Stack's `cell=` (M21), is read in the file where the word is
  written. The instance is what the named kind written by name would be. Its parameters and
  ports are checked for each value when the design is elaborated: an argument the named module
  does not declare, or a port a net names that it does not have, is reported with the module's
  name and the parameter that named it. The word is one of its parent's parameters, and so in
  the parent's content key.
- **M38.** `set ENTITY: modules = [NAME, ...]` gives an entity of the module's Literal its
  modules in slot order. The toolkit writes them as the game's item requests into the entity's
  module inventory, one slot each; a name that is no module, or more modules than the entity
  has slots, is an error. In any list, `NAME * N` stands for N copies of NAME, N a whole number
  that may be an expression (M9, M10): `modules = [speed-module-2 * 2, productivity-module-2 * 2]`.
- **M39.** An edge port may stand at a fluid box of an entity of the module's Literal:
  `port fin: in @m.fluid2` is the pipe connection of fluid box 2 of the entity `m`, the boxes
  numbered as the game numbers the entity's prototype boxes. Its cell and side are read from
  the game's data for the entity's place and turn, so the port turns with the module (G9) like
  any edge port. Written with no items, it carries the fluid the entity's recipe puts in that
  box; a box the recipe leaves empty carries nothing, and naming its port in a net is an error.
  A box with more than one pipe connection, an entity without the box, or a name that is no
  entity of the Literal is an error that names the edges to write instead (M4).
- **M41.** A cell port that names a fluid is the fluid box of that fluid of the machine it
  stands on (M17), the one that takes it for an `in` port and the one that gives it for an `out`
  port where the recipe has both. A pipe meets the box at any of its pipe connections that is free, and two
  boxes of one net that meet connection on connection are joined with nothing placed. A box
  that is an end of a net passes the net's fluid on to what its other connections join, one way
  where the game's connection is one way: boilers side by side share their water through their
  boxes, and an engine takes its steam through the engine before it. The judge follows a net's
  fluid through the boxes of the net's own ends and through no other machine.
- **M42.** A pipe of a module's own that stands on the cell inside one of the module's fluid
  edge ports carries that port's net: the net's pipes outside the module join it across the
  port's edge with nothing else placed, and what that pipe reaches inside the module, through
  the module's own pipes and the boxes of the net's ends (M41), is carried as it stands.

**Interfaces and mating**

- **M45.** `interface NAME<params> { ... }` names a row of belts across an edge. Each line is a lane:
  `iron: out iron-plate`, its name, the way its items cross where the row is a plug, and its items,
  written as a port's are (M20): one list, or `left | right` for the two halves of the belt. A lane stands on
  the tile after the lane before it, or `@N` tiles from the first. It may carry `rate=`, one for each
  half where it has two, and `limited "TEXT"` (N8), which the nets made for it carry.
- **M46.** `plug NAME: Interface<args> @(x, y, side)` and `socket NAME: ...` put an interface on an
  edge of a module: a face. The first lane crosses the written edge. The others follow it clockwise
  about the module for a plug and counter-clockwise for a socket, and a socket's lanes cross the other
  way, so a plug and a socket of one interface meet lane for lane. A face is the edge ports
  `NAME.LANE` (M16), and `NAME.LANE.l` and `NAME.LANE.r` where a lane has two halves (G14). An interface
  that reads the same from both sides, a two-way road, is its own mate: any two of its faces meet. A
  face off the edge of the module's stated area is an error.
- **M47.** An instance may be placed by its faces in the place of a cell: `r = Right @s.o` stands
  `r` so that one of its faces meets the face `o` of `s`, turned as that asks, with nothing between
  them. `@o` is the module's own face `o`, which the instance's face then stands on, crossed the same way.
  Where more than one face can meet, `by NAME` says which; the toolkit does not pick. Two faces meet
  only when they are of one interface with the same parameters. The order the instances are written in does
  not matter. A Stack stands by a face of its first cell and grows away from it.
- **M48.** `g = Straight<length=fit> @s.o to t.i` gives `length` the one value at which the far face
  of `g` meets `t.i` (`to t.i by NAME` says which face). The value is found from the formulas of the faces
  (M9), before anything is placed, and is reported like any other (M12). At most two sizes may be
  `fit`. Where no whole size closes the gap, or more than one set does, it is an error that says
  which, and by how much. With no size written `fit`, `to` holds the written sizes to the gap.
- **M49.** Where two faces of a module's instances meet, however they were placed, their lanes are
  joined, a net for each; the same holds where an instance's face stands on the module's own. A lane that
  a written net names is left to that net. Faces that touch and do not meet are an error that names
  both. A net whose ends are whole faces, `net run: i -> o`, is a net for each lane, by the lanes'
  names. A face that meets nothing is open, and its ports are reported as any unused port is (M22).
- **M50.** A module may take the interface of its faces as a parameter: `module Run<of, length=4>` with `socket i: $of
  @(0, 0, w)`. The parameter holds the name of an interface, read in the file where the word is written.
  `width($of)` in an expression is the tiles the interface takes along an edge. An instance placed by a face (M47) need not say
  it: it is the interface of that face, with its parameters' values. A value that names no interface is an error, and
  where a module takes more than one, all but one are written. The library's runs, turns and steps of a bus
  (`belts.fk`) and its sushi crossings (`sushi.fk`) are written so.

**The library and free data**

- **M29.** The library is `.fk` source shipped with the toolkit. It holds every machine, row,
  cell, switch and bus. A player reads it, copies it and changes it. Nothing in it is known to
  the core by name.
- **M30.** An instance, a module, a net, a port or a file may carry `data { key = value, ... }`.
  The toolkit gives it no meaning and hands it to the make script with the thing's path. A
  change to `data` alone changes no step's result (U2).
- **M31.** The language assumes poles, roboports and beacons are placed by the compile's cover tools
  (part 16). The power cover takes the power net ids as input, places one network for each id, and
  joins no poles of different ids.
- **M40.** The decisions a factory makes about its stock while it runs are library modules of
  combinators and wires (Y5, Y8): a reader of the logistic network's contents onto a wire, a
  bill that gives one signal while the stock meets every line of it and another while it
  misses any, a gate on one condition, a band each way (on below a low mark until a high one,
  and the reverse) held by one decider's own memory, a duty that opens part of every period,
  and a maker and a taker whose hand reads one signal. Each is wired in by its ports. No step of
  the toolkit reads a game to make them work.

**Buffers and item names**

- **M32.** `module NAME buffer { ... }` is a buffer: a module at whose ports the flow is cut. It
  may hold anything a module holds, machines included.
- **M33.** A buffer has a wire port that reads what it holds. A buffer without one is an error.
- **M34.** Outside a buffer, what goes in at its ports is taken as a sink and what comes out as
  a supply; no ask passes through it. Inside, a buffer is judged as any module, with its in
  ports as supply. A buffer made of belts is read from outside as a chest is: items brought to a
  cell port are in it, and what a hand outside takes there is the item its net is owed, whichever
  of the buffer's belts it reaches; at an edge port the belt that crosses is cut at the edge. So two
  nets at a ring of belts never meet round it. A player typically writes `intermittent` on its
  ports.
- **M35.** An item at another quality is another item. `iron-plate` is the normal plate,
  `iron-plate@rare` the rare one.

## 18. Working with a game

**Reading**

- **X1.** There is one read of a game: an area in, a reading out. A reading lists every entity
  in the area in the layout's own form (name, origin cell, direction, attributes, wires), with
  its live state: what it holds, what it is doing, and whether it is a ghost or ordered out.
  A read with no area is everything the force has on the surface, and its reading's area is
  the box that holds it. A reading also carries what each entity asks the logistic network for
  (a requester or buffer chest's requests, item and count), and what is ordered into each and
  has not arrived, robots still to bring it (a carry in, a pasted fuel or module order). A reading kept in a file (`fk read
  -o FILE`) loads back through a call of B18, and its layout is what a compile keeps off and
  joins.
  Readings include inserter targets and observed pole and logistic chest network identities
  where exposed. A separate snapshot gives deployed robots, cargo, orders, energy, charging,
  network counts and optional item supply. Spatial counts use current positions. Interval
  averages weight samples by elapsed ticks to the next observation. For a normal-quality
  item the snapshot distinguishes targeted pickups, targeted deliveries, cargo and
  construction obligations grouped by the networks the game says cover each job.
  A play can sample deployed robots independently every N ticks from its actual start
  or resume point and at its end, without extra condition looks. The CLI writes these
  observations to a separate new JSON lines file when --robot-ticks is positive.
- **X2.** Every view is a function of a reading and, optionally, a layout: inspect, walk,
  compare, census, stock, and look, which also takes the terrain of its area (X19). No view
  makes a game call of its own. The view commands, and the views a plan asks for (K21), take the
  area as an optional word; without it they show everything the force has on the surface, and a
  comparison the layout's own box where it stands. An entity's inspect line shows its requests
  beside what it holds (`request stone=80 | chest stone=50`), and what it awaits where robots
  have yet to bring it (`awaits uranium-fuel-cell=10`). On the planner a view command, a
  comparison and a terrain read take `--from SAVE`: that save state is loaded before the read,
  and the planner stays at it. On the command line an area that starts below zero
  (`-22,18,-18,22`) is read as the area, with no `--` before it.
- **X19.** The look is a view of a reading, the terrain of its area (Z1) and, optionally, a
  layout, drawn as text: one character a cell, rows with y increasing downward, a header with
  the area and the tick, x and y axes to count from, and a legend of only the characters that
  appear, each with the names it stands for and a count (entities counted, ground in cells, a
  resource with its amount). Ground and what stands never share a character: the ground is `.`
  free, `?` ungenerated, `~` a tile that blocks building, `#` a cliff, `t` a tree, `r` a rock,
  `n` a nest, and a lower-case letter a resource (`i` iron ore, `c` copper ore, `k` coal, `s`
  stone, `u` uranium ore, `o` crude oil, `x` any other); what stands occupies every cell it
  covers, a transport belt as `^ > v <` by its direction and every other entity as an upper-case
  letter or a sign by its kind (`*` a kind with none of its own), and a ghost of any kind as
  `%`. With a layout, the layout is drawn where it would stand once pasted at `--at`, and each
  cell where it lands on a blocking tile, a cliff, a tree, a rock, a nest, ungenerated ground or
  an entity that stands and is not that same entity (a spidertron, which walks over what is
  built, is none) is `!`, the legend saying what each lands on. `--scale N` draws one character
  for N by N cells; a merged character is the first of: `!`, what stands (the kind on the most
  cells), a ghost, a cliff, a blocking tile, a nest, whichever of a tree, a rock or a resource
  is on the most cells, free, ungenerated, and the legend says so. Without `--scale` a character
  is one cell, or, for an area whose picture would pass 12000 characters, the least N that keeps
  it under. The command reads the area and its terrain; the look itself makes no game call.
  Without an area it draws the box of everything the force has on the surface, joined with a
  layout's box where it stands.
- **X22.** The chart is a read of its own: how many of the surface's chunks the force has
  charted, how many the game has generated, the box in cells that holds the charted ones, and a
  map of the chunks drawn a character a chunk. It says when the force has no player: on a
  headless game such a force charts nothing, whatever stands. `fk chart` prints it and takes the
  words a view command takes for its game.
- **X23.** What a play's look asks (K7) of a game that runs on this machine, under Windows or
  Linux, is read where the game keeps it, in its own memory, and not through Lua: the tick, what
  was made and used, the logistic networks' stock and robots, research, the ghosts by name, what
  is owed (K34), the alerts of what waits (`no-material`, `no-robots`, `out-of-reach`), `no-ammo`,
  `no-research`, what the force has destroyed and lost, and, for a wait on a paste being built
  (K16), what stands, is a ghost or is ordered out on the cells waited for and which way it faces.
  What stands on those cells is read again within a tick only after an action that can change it.
  A count of what stands is one short call, and so is what item requests ask for, where there are
  any; the other alerts, which take the status of everything that stands, are a whole sample (K19).
  So a look costs what it asks, not what the factory holds. A reading (X1) and the ground of an area (Z2) come
  from there too: what stands, where, which way and in what state, the items on belts, in chests
  and machines and in inserters' hands, what an inserter reaches, the tiles, ores, cliffs, trees,
  rocks and nests. What the game works out only when asked (a blueprint's settings, wires, a
  status, a pipe's share of its fluid, a network's number) comes in one call for the whole area. A
  view takes the parts it uses: a look no settings, wires or live state; a comparison the contents
  only of what the layout asks items of. The memory is only read. Where each thing is comes from
  the symbols shipped with the game, worked out once for each build of it. A Linux build's symbols
  do not say where a class keeps its members: that comes with fk, for the builds it was held
  against. The answers are the ones Lua gives, and are held against them: two of each kind of
  entity when a game is first read, and the figures at every interval row. A game with no symbols,
  a Linux build fk has no table for, a game on another system or another machine, or one whose
  memory does not agree, is read through Lua, with the same answers; where it could have been
  read, the play or the view command says so, with the reason. So is a small area that is the
  first thing a command reads, as opening the memory takes longer. `FK_MEMORY=0` reads every game
  through Lua.
- **X3.** From a reading alone the toolkit works out the nets that stand: which entities carry
  which items between which machines. A found net has the same form as a declared one, with a
  generated name.
  A reading exposes the judge's lane graph and identifies underground side feeds that
  block one incoming belt lane. A ghost is not yet a physical carrier.
- **X4.** Given a layout, each entity of the reading is matched to a layout entity by cell and
  name (L2) and carries its key, its instance path and its net. A script takes the matched
  reading, with the nets that stand (X3) filled in for the rest, through a call of B18.
- **X5.** A view prints the same lines with and without a layout. With one, a line names the
  path and the declared net. Without one, it names the cell and the found net.
- **X6.** Entities the layout does not explain are in every view, under their found nets. They
  are not a separate kind of thing.

**Comparing**

- **X7.** A comparison lists three things as data: what is in the game and not in the layout,
  what is in the layout and not in the game, and what stands in both with other settings or
  wires. A piece the game stands facing another way than it was pasted (a furnace, a roboport
  and a substation always north, a steam engine one of two ways) is the same piece. A
  difference in the game and not in the layout says whether the record (X17) has it.
- **X8.** Each difference can be resolved either way, and each way is a call: the game's side
  written into source, or the layout's side written into the game.
- **X9.** A reading converts to a Literal file and back without change (L4). With its found nets
  it is a starting point for source: a module holding the Literal, with ports where the found
  nets cross its edge.

**Writing**

  An editable export uses labelled entity lines and internal wire rows accepted by Literal.
  Each observed copper component gets its own local power id. A section of a wider reading
  returns crossing wires and straddling entity keys alongside the selected origins.
- **X10.** A paste is the only write of a layout. It pastes what the layout has and removes only
  what stands on those cells. On a game where building is free a paste builds at once, and
  carries out itself the upgrades the game would otherwise only mark. Written with `ghosts`
  it pastes ghosts, for the game's robots to construct. A paste pastes what the game would paste for a
  player's paste and reports the rest (R2): each piece the game pastes no ghost for, and why, is
  not pasted; a cliff under the paste is cleared (destroyed where building is free, else ordered
  out) and water under it landfilled (pasted where building is free, else landfill ghosts), and
  each is reported with its cells. Written with `force` a paste asks the game for any ground
  under it that the game has not generated, so a paste with `ghosts` pastes its ghosts there too;
  ground still not generated after is reported (R2). Without `force` a paste onto ground the game
  has not generated pastes nothing, generates nothing and says so. A piece the layout pastes on a
  cell where the same piece stands turned another way ends turned as the layout has it: the old
  one is ordered out and the new one pasted as a ghost (taken up and pasted at once where building
  is free), and the paste reports the piece as turned.
- **X11.** Removal is a call: by area, by a list of entities, by a comparison's "not in the
  layout" list, or everything the record has that the layout dropped (`--dropped LAYOUT`).
  `remove` takes the pieces away at once; `decon` orders them out, for the game's robots to
  carry to storage. An entity the layout replaces in place by another of its fast-replace
  group (an upgrade) is not dropped: the paste swaps it. A paste removes nothing for being
  absent from the layout.
- **X12.** One entity is pasted by name at a cell, `paste NAME @X,Y [DIR] [force]`, for what a
  blueprint does not paste. `paste` tells its two forms apart by the first word: a layout file
  has an extension, an entity name has none. It pastes only what the game lets a player build
  there; a cell the game refuses a player (a cliff, water, an entity in the way, no resource
  under a drill, a pump off the shore, ground not generated) gets nothing and is reported with
  the reason (R2). Written with `force` it asks the game for the ground under it first, as a
  layout's paste does (X10). `place` is no action of a plan or command: a line that starts
  with it is refused before anything runs, saying that placing is done in a design and an
  entity is pasted in the game.
- **X13.** Each free action of the game is a named call: turning an entity, setting a recipe or
  a request, adding or cutting a wire, ordering an upgrade, queueing research. An action the game
  would not do for a player, such as a quarter turn of an entity that is not square, is refused
  and reported with the reason (R2).
  A recipe change reports the items the game removes as part of the change.
- **X14.** Generic Lua is a call, for actions no named call covers. `game --file NAME WORD ...`
  hands the file its words as `ARGS` (`ARGS.words` in order, `ARGS.kv` for `KEY=VALUE` words);
  a NAME the plan's folder does not hold is read from the library, whose Lua files are such
  calls: the spider's and the space platforms'.
- **X15.** No write registers a handler or a command. Every game call takes seconds at most.
- **X16.** Every write returns what it changed, as data, and is logged with its call and its
  tick.
- **X17.** The toolkit keeps one record of what its writes pasted in a game: each entity's key,
  its net, and the paste or call that pasted it. It is kept with the game folder and is the only
  source for "this is the toolkit's". The record informs; it removes nothing. Each row carries
  the surface it was pasted on: a write keeps to its own surface's rows, and what the record says
  of one surface (a comparison, what a stage no longer holds) is read from that surface's rows.
- **X18.** Having construction robots carry items into or out of an entity is a call: an
  entity, an item, a count, in or out, and optionally the inventory and a slot index. It is the
  game's own item request on that entity (or on its ghost, when only a ghost stands): robots
  bring the items from the network or take them to it, and the request waits until they do.
  Without a named inventory the entity's kind picks it: fuel into a burner, modules into
  module slots, ammunition into a turret, robots into a roboport, otherwise a machine's input
  or a chest. The slot index is for an inventory whose slots are each meant to be packed. The
  call returns what it asked for and what the network holds of the item (X16), and is a plan
  action like the other game calls. It stands alone: no paste, cover, step or library module
  makes it, and a layout carries no such request. It is for what belts and logistic robots do
  not reach: fuel in the early game, starting a recipe loop, military work. Moving items as a
  matter of course is the work of belts and logistic robots.
- **X20.** A paste that leaves ghosts says what it lacks. What it changed (X16) carries its bill:
  each item robots must bring for it, how many are needed, and how many the force's logistic
  networks on the surface hold now, as `have` counts them (K16); on a space platform what its
  hub holds counts too, the hub being what builds there. The bill counts the item that places
  each ghost the paste pasted, tile ghosts among them (landfill under it, foundation on a
  platform), the item of each piece it marked for upgrade, and the modules and fuel it orders
  into entities, ghost or standing; an item of a quality other than normal is `ITEM@QUALITY`.
  The paste's lines, which `fk paste` prints and a play's table shows under the action (K27),
  name what is held short, the most missing first: `short: transport-belt 240 of 100 held,
  ...`. A short item that no recipe the force has unlocked makes is named with the technology
  that unlocks one: `needs research: assembling-machine-2 (automation-2)`. Both lines inform
  and refuse nothing: robots construct a ghost whose item the network holds, researched or
  not, and the other ghosts wait. A paste that lacks nothing has no such line, and where
  building is free a paste has no bill. The counting is part of the paste's own game call
  (X15).
- **X21.** One entity pasted as a ghost (X12) returns its bill and says what is short in the
  same lines (X20).

## 19. Circuits

**Signals**

- **Y1.** `signal x` declares a signal the compile assigns. `signal x = signal-T` pins it to a
  game signal.
- **Y2.** One authority owns every signal of a design. It refuses a second claim on the same
  game signal, and every compile reports the map of names to game signals.

**Wires**

- **Y3.** `wire NAME red|green: drivers -> readers` is one wire network of one colour.
- **Y4.** Each end of a wire is a connector of a named entity of the module's Literal, or a wire
  port (M18). A wire reaches into another module only through its wire port. A Stack's cells are
  named by index as a net names them (M22): `s[k].p`, `s[-1].p`, and `s[*].p` for an end on every
  cell. A connector word
  the entity's kind does not have is a finding when the design is elaborated; `in` on an entity
  with one connector names that connector.
- **Y5.** Every wire is written in source. The core adds no wire and puts no entity on a wire
  the source did not put it on, except the poles that carry it: its own (Y9) and, where the
  script asks, the power poles (Y18). A wire that a condition or a guard needs is written in the
  library module that holds it.
- **Y6.** Which signals share a wire is the player's choice. Signals on one wire from several
  drivers add, and the compile says which wires have more than one driver. A module's own wire
  port, wired from outside, adds no driver to the wire.
- **Y7.** A wire with no driver, a wire with no reader, and two wires of one colour on one
  connector are each reported.

**Settings**

- **Y8.** Every circuit setting is a `set` on a named entity (M28), written as the game's
  blueprint has the field. The toolkit puts in parameters and signal names and interprets
  nothing else. Selector combinators, a recipe set by a signal and requests set by a signal are
  fields like any other.

**Placing wires**

- **Y9.** Placing a wire is a compile step. It turns each written wire into wire segments between
  its connectors, each within the reach the game's data gives (Q9), and carries a wire that is
  too long along poles.
- **Y10.** The step reports each wire it could not place and places nothing in its place.

**What circuits are not part of**

- **Y11.** Circuits are not part of the rate model, the judge or the oracle. A make script may
  mark a machine or a net as not flowing for a judgement. What a circuit does over time is
  tested by the player's own tests.
- **Y12.** A condition on the logistic network needs no wire. The entity that carries it is
  reported as needing logistic cover (part 16).

**Copper wires**

Measured in the game (2.1.27): poles pasted in one blueprint get exactly the copper wires the
blueprint lists. A pasted pole joins a pole in its reach that the blueprint does not list,
standing or ghost. A paste adds a listed wire between standing poles and removes none. A pole
that dies leaves a ghost that keeps its wires. A pole removed with no ghost left joins its
former neighbours to each other.

- **Y13.** For every pole the toolkit places, the copper wires in the game are the ones the layout
  has: poles of one power net id (M26) are joined, and poles of different ids never are. The
  player does nothing for it and is told only when it fails. A paste cuts every copper wire the game has between two poles of the layout that the layout lacks (the game joins the neighbours of a pole lost with no ghost), and returns each cut.
  Selection can explicitly retain standing anchors by key, keeping wires between retained ends.
  A script can assign declared power ids to standing poles independently of game network numbers.
- **Y14.** Every write that pastes a pole lists each pole within reach of it, standing or ghost,
  with the layout's wires. This holds for a layout of one pole and for a pole pasted by name (X12),
  which joins nothing by itself.
- **Y15.** Nothing reacts in the game after a write to keep the wires right, so the same save
  with the same actions gives the same wires (K11).
- **Y16.** A pole that dies and is rebuilt from its ghost keeps its wires with no write. A pole
  lost with no ghost is pasted again by the same paste, with its wires.
- **Y17.** A pole a person builds by hand in the game joins every pole in its reach. The
  comparison lists the wires it made that the layout lacks (X7), and cutting them is a call
  (X13).
- **Y18.** A make script may have the step carry a wire on the power poles that stand in the
  layout (the covers' and its own): pole to pole within circuit reach, entering and leaving at
  the poles nearest its ends, with poles of the wire's own only where they leave a gap, as few
  as can join it. A script may also have a wire placed to every pole of a set it names (every
  power pole, those of one power net or network, those that serve one instance), so one signal
  reaches them all, and may name poles a riding wire keeps off. A power pole that carries a
  circuit wire stays the power cover's: its copper wires and the power check are unchanged
  (Q11, Y13).
- **Y19.** A pole carries at most one wire of each colour: two wires of one colour on one pole
  are one network in the game. A riding wire keeps off a pole another wire of its colour is
  on. A wire that must reach such a pole is reported and not placed (Y10), and two wires of one
  colour joined in a layout are reported.
- **Y20.** A list a circuit field holds, a constant combinator's filters, a requester's sections,
  is passed to a module as one parameter written as the game's blueprint writes it (M8, Y8),
  and put whole where the module's `set` writes the parameter. The language has no form that
  turns a map of item to count into such a list.

**Not yet handled**

- Copper wires of big poles and substations, of another force's poles, and of a pole replaced
  by an upgrade: not measured.
- A test in the game that drives a signal and reads one.

## 20. Terrain

The toolkit hands the player the ground as data and stops there. What the ground means for a
factory (where to build, which cells a route must go round, which ore a drill stands on) is
worked out by the player: in the make script, as ordinary Python over the terrain data, or by
reading the file directly. This is meant: such decisions are programming a player does well, and
the toolkit does not hold them.

- **Z1.** A terrain file is data about the ground of a game over a box of cells: the cells that
  block building (water and other tiles), the resource cells with their amounts, cliffs, trees
  and rocks, nests, and the cells not yet generated. Every position in it is a cell. A cliff is
  the cells it occupies, as measured from the game for each cliff kind and orientation.
- **Z2.** A terrain file is generated from a game's map by a call: an area in, a terrain file
  out. The call changes nothing in the game and generates no chunk. A script can read a game's
  ground as terrain and write it as a terrain file, by calls of the API.
- **Z3.** A make script may read a terrain file: one call gives its contents as documented
  data (B18). The file is plain text a player may also read directly.
- **Z4.** No step reads a terrain file on its own, and the toolkit draws no conclusion from
  one. Turning terrain into cells to stay off is the script's own code.
- **Z5.** The router and the covers take a set of cells to stay off, as an option (B19). They
  place nothing on those cells.
- **Z6.** The toolkit answers from measured facts where the game lets a piece stand on such
  ground, by calls of the API: no piece may stand with its footprint on a cell a cliff occupies
  (the toolkit holds this for every kind, though the game lets some kinds graze one); an
  underground's span may cross a cliff; an offshore pump stands on land with the cells ahead of
  it water. These are facts about cliffs and shores only: other ground, such as lava, has rules
  of its own.
- **Z7.** A space platform's ground is terrain like a planet's: its empty space is a blocking
  tile, its foundation every other cell, and a terrain carries the surface's properties
  (pressure, gravity and the rest). A script may make a platform's ground with no game, from
  the cells it means to place foundation on.
- **Z8.** Whether an entity may stand on a surface at all is the game's surface conditions over
  the surface's properties, read from the game: a chest or a furnace never stands on a platform,
  a thruster or an asteroid collector never on a planet.
- **Z9.** The toolkit answers from measured facts where a thruster and an asteroid collector may
  stand: each needs foundation under some cells round it and empty space on others (the
  thruster's exhaust, the collector's mouth), as cells per direction. A check a script calls
  with the ground it hands over reports, as findings, each piece the game would not let stand on
  that ground: a surface condition, a footprint on empty space, a thruster's or collector's
  cells, a cliff under a footprint. Without ground handed over it finds nothing (Z4). Asked to,
  the check judges the ground as the layout's paste leaves it, with the foundation K26's paste
  pastes under the layout. The toolkit also answers, with no game, what foundation asked on given
  cells pastes (the cells a chain joins to standing foundation, as K26's paste does; the rest are
  islands) and what it does on a standing thruster's or collector's empty cells, as measured:
  nothing is removed; as tile ghosts the hub never builds them and the cells stay empty space;
  pasted at once the tiles go in under the entity, which still stands.

## 21. Rails

Ground rails, junctions, their signals and the ports trains cross. Raised rails are left out, and so are rail
ports at an angle to their edge.

**Rails and their grid**

- **RL1.** The game stands every rail on a grid of two tiles: each kind of rail in each direction has
  one place on it. A layout holds a rail as it holds any entity, and a rail turns with its module (G9).
- **RL2.** A rail or a rail port that is off that grid, once its module is placed, is an error. It names the
  instance and the nearest place that puts it right. A layout off the grid is not written (I1), and one
  that holds rails is not pasted an odd number of tiles from where it stands: the game would move the rails
  by a tile and leave the signals. Instances that stand against a misplaced one are not named too, and a rail
  port that is off the grid of its module's other ports is named with its own place.
- **RL3.** Rails may lie across one another. A rail signal may stand where the game lets it stand beside a
  rail, as measured for each kind of rail and each direction of rail and signal, and nowhere else.

**Rail ports**

- **RL4.** An interface (M45) may be of tracks in place of belts: `line: track`, one track that trains use both
  ways, or `come: in track` and `go: out track @4`, a track each way, four tiles apart, trains keeping to the
  right. A track has no items and no rate.
- **RL5.** A face (M46) of such an interface is a rail port: the place where the track crosses the edge of the
  module, straight across it. A track is two tiles wide: it crosses the edge of the written cell and of the next
  one, on the side its lanes follow. Both kinds are their own mates (M46). Placing by faces, sizes written `fit`
  and faces that touch and do not meet are as for belts (M47, M48, M49). A port written at an angle is an error
  that says it is not supported.

**The train net**

- **RL6.** `track NAME: a.e, b.w` is a line of a train net: it names rail ports, with no items and no
  rate. It says that a train can drive from each of them to each other, by the ways the ports allow. A line may
  name one port, which is then on the net. `track NAME: w, n -> s, e` asks for the ways from each port before the
  arrow to each after it, and for none back; `w -> w` is a way back out by the port the train came in by. A module's
  own line may also name a train stop of its Literal: the track ends there, where the front of a stopped train
  stands, and a train can drive to the stop and back.
- **RL7.** A train net's name belongs to its module, and no net of items there may have it. Lines of one name in
  one module are one net, each line owing its own ports. Nets are joined where a port of one is a port of the other and where rail ports meet:
  the whole is a network, called by the name of its outermost net. Where rail ports meet that no line names
  together, they are joined by a net of their own (M49).
- **RL8.** Two names in one module say two networks. Where they end up joined, by ports that meet, by nets
  further in or by the rails themselves, it is an error that names both and the place.

**Laying track**

- **RL9.** A step lays the track the lines ask for. Where a line has two ports that standing rails do not join, it
  lays the shortest track between them, one or two abreast as the ports are, with a price on bends: inside the
  box of the module the line is written in, outside the boxes of others (M14), and clear of everything that
  stands. The rails are route pieces of the network (N2). It never crosses a standing track. Where rails already
  begin at one of the ports, it lays nothing.
- **RL10.** Where the lines of a net on its module's own ports ask for ways that meet (more than two ports, an
  arrow, one track against two, two roads that cross), the step designs a junction in the module's box: a track for
  every way, each of a shape of its own, so chosen that as many pairs of ways as it finds can be driven at once
  (RL15), and the shorter track among equals. The ports may stand anywhere on the edge. What it finds is the same
  however the module is turned, and is designed once for all its copies. Ways that meet are laid in no other place:
  between modules a line has two ports of one kind. A line that cannot be laid is a finding with the reason, the way
  that has no track and what would make room for it.
- **RL11.** `track NAME wait: ...` says that a train may stop on the track of that line and hold up no other. A
  line without it may not be waited in. Two tracks side by side that the toolkit laid may be waited in when each is
  as long as the longest train, a length the script gives; one track used both ways only
  where it ends at a train stop. Nor may a train wait where ways meet.
- **RL12.** Where a rail port is crossed, the step stands the signals: for each way a train may cross, a rail signal
  into a track it may wait in and a chain signal into any other. A track used both ways has two, exactly opposite
  one another. Two long tracks the toolkit laid get rail signals along them, a train's length or more apart. The
  signals are route pieces of the network and are never written by hand at a port; where there is no room for one, or
  one stands there already, it is a finding.

- **RL15.** Inside a module where no train may wait, the step stands chain signals, so that trains whose ways do not
  touch drive at once: the fewest that let through every pair of ways that signals could let through, each where the
  game would let a player put it. Where the signals for all those pairs are in each other's way, it adds pairs while it
  can. It does so for rails it laid and for rails a Literal brings in; where a signal stands in the module already, it
  adds none. It reports for each junction the ways, the pairs that can be driven at once and the most its track allows.

**The judge**

- **RL13.** A line is met when a train can drive on the rails of the layout from each of its ports to each other, in
  the way each is crossed, past every signal on the way: a signal on one side of a track alone lets trains by one
  way only. A line inside a module is judged on what stands in the module. Where a line is not met, the judge says
  which way is missing and where the track stops, and the verdict counts it (J5).
- **RL14.** A rail port with no rail at it inside its module is a finding, unless a line of that module says it
  already.
- **RL16.** Every train stop that rails join to others can be reached from each of them, by a train that may leave its
  stop either way; one that cannot is a finding with the stops it is cut off from, as is a stop with no rail beside it.
- **RL17.** The game counts a train at its stop, and against the stop's limit, until the whole train has left the block of
  rails the stop is in, and no longer. So the track the toolkit lays to a stop is one block. Where a train that has left that
  block can still come to stand on the one way in to the stop, the next train is sent while it is in the way, and the two can
  wait for each other for good: a warning names the stop, the two signals and how long a train can stand there.
