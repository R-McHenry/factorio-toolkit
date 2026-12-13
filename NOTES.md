# Notes

Calls made where the spec is silent, each with the promise it serves. Facts, newest last.

## Shape

- **One package, `fk`.** Its sub-packages follow the order data moves through a build
  (`fk/__init__.py` lists them). `tools/promises.py` lists every promise id with the files that
  name it, the ids with no `# TEST:` line, and the `# STUB:` lines (D2).
- **`fk/api.py` is B18's one file**: every function and data shape a script may use. The step
  functions themselves live in their packages and are plain; `api.py` wraps each with the run
  context's `step` (B20, B21). `docs/API.md` (B18's one document) is not written yet.
- **Step data are frozen dataclasses** that subclass `fk.report.Result` (`findings`, `lines`).
  A content key (`fk/build/content.py`) is computed from the fields; a field marked
  `metadata={"key": False}` is left out. `data { }` fields are marked so (M30, U2).
- **A step never times itself** (U4). The run context measures and says each step's time (U6).

## Geometry (part 2)

- `fk/geom/cells.py`, `transform.py`, `frame.py` are the prototype's, unchanged: they were
  already written to part 2. A coordinate system is `transform.Node`.
- **G7's one function** is `fk/geom/boundary.py` (`cell_of`, `to_game`, `from_game`). The
  arithmetic still sits in `cells.py` (`cell_of`, `centre_of`, `origin_of`) because the carried
  router imports it from there; the move into `boundary.py` is still to do.

## Language (part 17)

- **Paths** (M3): instances joined with `/`, a port is `<instance path>.<port>`, a net inside a
  module is `<instance path>/<net>`, a Stack's cell k is `<stack>/<k>`.
- **A file's parameter** is written `param name [= default]` at the top level (M8 says a file
  may declare parameters and gives no word for it).
- **A Literal's other parameters are substituted into its file** where the file writes `$name`
  (M27, M28). That is how one entity list serves a family of machines in the library, since M9
  forbids an expression calling into a catalog and `set` only sets game fields.
- **A port on a machine may leave out its items**; they are then the recipe's ingredients (an
  `in` port) or products (an `out` port) of the entity under it (M20 gives the ask this way; the
  items follow the same rule).
- **Cell ports** are written `@cells (x,y) (x,y) ...` or `@cells box (x0,y0) (x1,y1)` (M17
  gives no syntax).
- **`duty=`** is written on a connection (A2).
- **`seed NET: <entity line>`** and **`unroute NET`** are the source forms of S4. `hold` is a
  net word (M24, S5).
- **Old words are refused with the line to write** (M4): `size`, core machine/row/bus kinds,
  `lanes`/`width`/`lane` on a net, `cover`, `copper`, `when`, `n=auto`.

## Layout (part 13)

- **Key owners** (L2): an instance path; `~<net>` for a route (`~a|b` for two nets on one
  belt); `+<cover>` for a cover; `=<wire>` for a pole laid to carry a wire (Y9).
- **Who owns a route piece** (S1) is the attribute `own=player`; without it the piece is the
  toolkit's. A seed also carries `seed=1`, so `unhold` gives back a held route and keeps seeds.
- **Copper wires are layout rows** (`w <power id> copper a b`), because Y13 says the game's
  copper wires are the ones the layout has.
- The layout text is `fkp 3`: no plots, claims, marks, covers-with-params or port records.

## Router (parts 4, 7, 8)

- **Carried whole** in `fk/router/carried/` (37 modules, about 31,000 lines, its own copies of
  the prototype's connect, lanes, rates, fkp and the rest that it calls). Nothing outside
  `fk/router/crossing.py` imports it. `fk/router/carried/__init__.py` says what the crossing
  must build. The judge (`fk/judge`) is separate code against the project's own forms, so some
  graph code exists twice; that is the price of the one crossing.
- The kernel is `native/fkroute` without `place.rs` and `territory.rs`; `tools/native_build.py`
  builds it to `fk/router/carried/fkroute.pyd` (git-ignored).
- The carried router had no stop request. `carried/calls.py route(stop=...)` polls between nets.
- **Effort** (P2) is `router.options.Effort`; each option is `Scoped`: a default, with
  overrides by instance path and by net (build, module, net).
- **Units** (M15) are a list of instance paths the script passes to `route`.

## Facts

- `fk/facts/data` is the prototype's data without `packs/seablock` (C3: the supported game is
  Factorio 2.1).
- `fk.facts.rates.pump_rate` is a stub: no data file carries a pump speed (F2 says it must come
  from the game's data).
- `arms.of`, `pack.name`, `learned.path` no longer read the working directory or a game
  snapshot unless given one.

## Not carried

- The prototype's placers, `terrain.py` as a step input, `design.py` (routes on disk),
  `surface.py`/plots, stages, `avail.py` (replaced by option values, B19), shared saves
  (`commons`, `gateway`, `replica`), the spider, alerts, chat, capital, runstats pages.
- The measuring scripts (`prototype/tools/measure_*.py`, `read_facts.py`, `dump_catalog.*`):
  to bring into `tools/` when the game link is filled.
