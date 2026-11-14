"""Rory's two staging forms on one small design (tests/test_lane_growth.py's): ``a -> b``, then
``a -> b, c``, then ``a, x -> b, c``, grown build by build with what stands pinned, and routed
once with the later ends ``dnp``. Prints each build's route line for ``fe``, its carriers and
side-loads, and what each stage added or took away. Run from the v5 tree:
``python tools/lane_growth_demo.py``."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests.test_lane_growth import FINAL, STAGES, _Builds  # noqa: E402


class _Demo(_Builds):
    def runTest(self):
        pass


def _count(ents):
    n = {}
    for e in ents:
        n[e.name] = n.get(e.name, 0) + 1
    return ", ".join(f"{v} {k}" for k, v in sorted(n.items()))


def main():
    for form, builds in (("grown", STAGES),
                         ("routed once", (FINAL + "dnp c, x\n", FINAL + "dnp x\n", FINAL))):
        d = _Demo()
        d.setUp()
        try:
            print(f"== {form}")
            prev = None
            for k, src in enumerate(builds, 1):
                ents, text = d.build(src)
                keys = d.keys(ents)
                line = d.line(text).strip()
                print(f"  stage {k}: {_count(ents)}; side-loads {d.side_loads(ents)}")
                print(f"    {line}")
                if prev is not None:
                    print(f"    added {len(keys - prev)}, gone {len(prev - keys)}")
                prev = keys
        finally:
            d.doCleanups()


if __name__ == "__main__":
    main()
