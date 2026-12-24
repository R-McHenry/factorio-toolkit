from base import *
# the acid pipes of the blue circuits run through the field: a pipe where one of them opens to would be one with it, and the crude ran in their acid
STEP = {None: (0, -1), 0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
BESIDE = {(x + dx, y + dy) for lay in [read_layout(f) for n in ("blues", "robots", "mains") for f in files(n)] for e in lay.entities.values() if e.name.startswith("pipe")
          for x, y in [lay.xy(e)] for dx, dy in ([STEP[lay.dir(e)]] if e.name == "pipe-to-ground" else [(1, 0), (-1, 0), (0, 1), (0, -1)])}
d, lay = district("wells", box=(166, 105, 226, 259), keep=BESIDE | {(195, 240)})      # and where the batteries' chest will stand (stores.fkp)
