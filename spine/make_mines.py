"""What the spider's robots set at an enemy: a round of mines for a nest, a block of turrets for a demolisher (lua/arm.lua orders
its rounds in)."""
from base import *
from make_lantern import ent
ent("mines", [f"land-mine {x},{y}" for y in range(-8, 9, 4) for x in range(-8, 9, 4) if x * x + y * y <= 100])
ent("guns", [f"gun-turret {x},{y}" for y in range(-4, 5, 2) for x in range(-4, 7, 2)])
for n in ("mines", "guns"):
    write_layout(standing_layout(elaborate(os.path.join(HERE, n + ".fk"))), os.path.join(OUT, n + ".fkp"))
