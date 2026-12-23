from base import *
d, lay = district("mall2", box=(45, 260, 93, 283), options=dict(cross=Scoped((), nets=(("cu", ("*",)),))), hold=[f"k{i}/c" for i in range(1, 5)])
