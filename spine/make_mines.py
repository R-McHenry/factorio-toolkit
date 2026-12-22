from base import *
from make_lantern import ent
ent("mines", [f"land-mine {x},{y}" for y in range(-8, 9, 4) for x in range(-8, 9, 4) if x * x + y * y <= 100])
write_layout(standing_layout(elaborate(os.path.join(HERE, "mines.fk"))), os.path.join(OUT, "mines.fkp"))
