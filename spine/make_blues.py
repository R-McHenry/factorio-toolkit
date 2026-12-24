from base import *
# six oil wells lie under this slot: their pumpjacks' ground, and a cell round it for the pipe, stays free (wells.fk comes after)
WELLS = [(168, 239), (173, 244), (176, 236), (176, 241), (186, 240), (192, 238)]
free = {(x + a, y + b) for x, y in WELLS for a in (-1, 0, 1, 2) for b in (-2, -1, 0, 1)}
d, lay = district("blues", box=(141, 236, 214, 259), hold=["kept/c"], keep=free)
