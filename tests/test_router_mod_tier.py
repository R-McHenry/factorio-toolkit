"""A net placed at a belt the plain game has not (P2): the slow first belt of Bob's mods, with its own underground."""
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODE = '''
from fk.api import *
import tempfile, os
force("none")
src = """box (0, 0) (9, 2)
port a: in iron-plate @(0, 1, w) rate=1/s
port b: out iron-plate @(9, 1, e) rate=1/s
net n: a -> b
"""
with tempfile.TemporaryDirectory() as tmp:
    f = os.path.join(tmp, "x.fk")
    open(f, "w").write(src)
    d = elaborate(f)
t = asks(d)
r = route(d, standing_layout(d), t, options=Options(effort=Scoped(Effort(ground=True, tier="bob-basic-transport-belt"))))
print(judge(d, r.layout, t, routed=r).verdict.complete, sorted({e.name for e in r.layout.entities.values()}))
'''


class ModTier(unittest.TestCase):
    def test_P2_a_belt_of_a_mod_carries_a_net(self):
        got = subprocess.run([sys.executable, "-c", CODE], capture_output=True, text=True, timeout=60,
                             env={**os.environ, "FK_PACK": "bobang", "PYTHONPATH": ROOT})
        self.assertEqual(got.stdout.strip(), "True ['bob-basic-transport-belt']", got.stderr[-500:])


if __name__ == "__main__":
    unittest.main()
