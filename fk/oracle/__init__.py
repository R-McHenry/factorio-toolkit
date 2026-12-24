"""fk.oracle: a private game the toolkit starts to test a layout and then destroys (O1-O7).

- ``oracle``    the oracle: start, paste layouts, set supply and sinks, advance time, measure,
                destroy (O1-O5)
- ``lua_mode``  the design run with no routes, its nets carried by a toolkit script (O6, O7)
- ``trains``    trains on a layout: arrivals, what holds them up, who stands for good (O9)
- ``scenario``  the bare world the oracle starts as (O2)

Nothing in the oracle persists; it is not a place to work (O1). A script inside it may do four
things and may not run its own Lua (O3). Circuits are not part of the oracle (Y11).
"""
from .oracle import Oracle, Measurement, measure
from .lua_mode import lua_mode
from .trains import run_trains, TrainRun

__all__ = ["Oracle", "Measurement", "measure", "lua_mode", "run_trains", "TrainRun"]
