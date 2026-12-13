"""The search: routes for one posed call, in cells (private to ``fk.router``).

``fk.router.unit`` calls ``route.route_layout`` with what ``fk.router.problem.pose`` made, and
reads the answer back through ``fk.router.answer``. Nothing else calls in, but the tests.

What it reads
  * ``problem.Problem`` (the netlist ``flat``): ends as named machines of Literals
    (``Machine``, ``Owner``), nets with their items, ends, widths, lanes and figures
    (``NetSpec``), lane ``pairs``, ``lane_of``, holds and ``leftovers``.
  * a ``rows.Layout``: every entity a ``rows.Entity`` (key, name, origin cell, direction,
    attrs), copied for the search (``rows.copied``); the instance records are ``fkp.Inst``.
  * ``bounds`` and every box it holds leave their last column and row out (half-open, the
    kernel's form too; ``rows.box_in`` / ``box_out``); ``blocked`` and every tile set are cells.
    A direction is 0 north, 4 east, 8 south, 12 west (sixteenths); a search heading is 0..3.
  * settings: ``routesettings.NetSettings`` per scope (from ``Options``, ``fk.router.settings``),
    the hands a carry hand may be, costs, the ask table (``steps.AskTable``, A3).

What it gives
  * ``route.Routed``: the layout with the carriers added (turned back into cells by
    ``rows.leave``), ``routed``, ``failed`` {net: why}, ``kept``, ``patched``, ``rides``,
    ``lines``; and each net to ``on_net`` the moment it lands.

The modules
  route (the driver: jobs, standing routes, the unit's negotiation, repair), lanesearch and
  lanejob (the lane-state search, the Python twin of the kernel's leg), steiner (the grid,
  prices and the kernel feed), unitroute (the negotiation), connect and lanes (the carrier and
  lane graphs), fluid_route, pairs, ribbons, widebal, tiers (belt tiers per connector), rates,
  routed and throughput (the rate models), handopts, routesettings, settingwords, avail (the
  buildable snapshot), rows (the router's rows), fkp (the cell layout record), expand and hull
  (frames), steps (the ask table), compiled (the module name a unit is recorded under).
  ``fkroute.pyd`` is the Rust kernel (``tools/native_build.py`` from ``native/fkroute``);
  without it the search runs in Python with the same result, ``FK_NATIVE=0`` forces Python and
  ``FK_NATIVE=check`` runs both. A kernel whose version is not ``lanesearch.KERNEL`` raises
  ``lanesearch.KernelMismatch``.

Where an order still depends on an entity's game centre (the router ordered by centres before it
held cells), ``rows.centre_key`` works the centre out of the cell, so every old order stays (U4).
Module state: ``route.PROGRESS``, the availability snapshot (``avail``), the physics table, the
catalog's ground memo. The modules' comments cite the prototype's documents and releases; the
spec is the only statement of intent.
"""
