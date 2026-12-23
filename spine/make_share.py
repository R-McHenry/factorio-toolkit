"""One splitter of the spine set anew: the plastic's first tap gives the red circuits half and no longer all they can take. While the wells were all the plastic there was, red circuits for
blue packs left the structures none, and every rocket and yellow pack stood still."""
from base import *
from make_lantern import ent
l = read_layout(os.path.join(OUT, "spine_2.fkp"))
e = l.entities["plastic_172t/s/1"]
(x, y), kept = l.xy(e), " ".join(f"{k}={v}" for k, v in e.attrs if k != "output_priority")
ent("share", [f"{e.name} {x},{y} {'NESW'[l.dir(e) // 4]} {kept}"])
got = standing_layout(elaborate(os.path.join(HERE, "share.fk")))
write_layout(got, os.path.join(OUT, "share.fkp"))
print([(k, v.name, got.xy(v), got.dir(v), v.attrs) for k, v in got.entities.items()], "was", (x, y), l.dir(e), e.attrs)
