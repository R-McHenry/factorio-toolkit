"""fk.judge: the one piece of the toolkit that says what a route connects and carries (part 6).

- ``flat``       the flat design the judge is handed: every entity, every route piece, each
                 connection's port resolved to cells or an edge (J7)
- ``carriers``   the directed carrier graph of a layout: what feeds what
- ``lanes``      the lane graph, by the lane physics (F1)
- ``flow``       what the lanes carry: each connection alone and all together (A4)
- ``reach``      the connection test for each reach mode, balance included (N3, C2)
- ``leaks``      items of one net reaching another's connection; lanes the player did not put
                 together (J1)
- ``ends``       every end, found and reported (E1)
- ``offnet``     the design's own belts that no net reaches (J9)
- ``shortfall``  a shortfall's class: design-bound, limited by setting, unresolved (J3, J4)
- ``table``      ``Judged``, its rows and the verdict (J5, O5)
- ``calls``      ``judge``, ``judge_unit``, ``judge_net``, ``ends`` (B9, A8)

Circuits are not part of the judge (Y11, J8): no verdict reads a wire, a signal or a condition;
``unwired`` warns of a wire of the design that the layout lacks (J12).
"""
from .table import Judged, JudgeRow, JudgeNet, Verdict
from .calls import judge, judge_unit, judge_net, ends

__all__ = ["Judged", "JudgeRow", "JudgeNet", "Verdict", "judge", "judge_unit", "judge_net", "ends"]
