from base import *
d, lay = district("mall2", box=(45, 260, 93, 283), options=dict(cross=Scoped((), nets=(("cu", ("*",)),))), hold=[f"k{i}/c" for i in range(2, 5)], joins=(45, 246, 97, 283), loose=["purple", "packs"], later={"mall2_steel": ["k1/c"], "mall2_store": ["storen/"]})      # its light comes down from the port at (95, 237): the ribs over it stand an hour later
