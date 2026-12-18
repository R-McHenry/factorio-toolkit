"""fk.circuits: signals, wires, placing wires, copper wires (SPEC part 19).

- ``signals``  the one authority that owns every signal of a design (Y1, Y2)
- ``wires``    wire networks as written, resolved to connectors, and their checks (Y3-Y7)
- ``settings`` ``set`` values with parameters and signal names put in, nothing interpreted (Y8)
- ``lay``      the wire step: written wires -> wire segments within reach (Y9, Y10)
- ``ride``     a wire carried on the power poles that stand, on the script's word (Y18)
- ``copper``   the copper wires of the poles the toolkit places (Y13-Y17)

Every wire is written in source; the core adds no wire and puts no entity on a wire the source
did not put it on (Y5). Circuits are not part of the rate model, the judge or the oracle (Y11).
Not yet handled: copper wires of big poles and substations, of another force's poles, of a pole
replaced by an upgrade; a test in the game that drives a signal and reads one.
"""
# TEST: Y5 the layout's circuit wires are exactly the ones the source's wires give
# TEST: Y11 no module of fk.judge, fk.asks or fk.oracle imports fk.circuits
