"""fk.design: syntax -> the design (SPEC part 17, part 4, G8-G25).

- ``model``      the design as data: instances, ports, nets, connections, power nets, signals,
                 wires, settings, the player's entities. The netlist of B8.
- ``source``     files and imports -> the modules and kinds in scope (M1, M2, M7, M29)
- ``elaborate``  the ``elaborate`` step: source + parameter values -> ``Design`` (M3-M30)
- ``stack``      ``Stack<cell=, n=>``: mating, the step between cells, indexed ports (M21, M22)
- ``literal``    ``Literal<file=>``: a blueprint or an entity list brought in whole (M27, G19)
- ``power``      power ports and power net ids (M19, M26)
- ``search``     step data searched by net, role, kind, area and instance path (B11)
- ``edit``       a script's own changes to a design: add or alter instances and nets (B12, N6)
"""
from .model import (Design, Instance, Port, Net, Connection, PowerNet, Signal, WireNet,
                    WireEnd, Setting, Seed)
from .elaborate import elaborate

__all__ = ["Design", "Instance", "Port", "Net", "Connection", "PowerNet", "Signal", "WireNet",
           "WireEnd", "Setting", "Seed", "elaborate"]
