"""The far coal: it stands in the far copper's network, on its poles."""
from base import *
from lines import *

FAR = read_terrain(os.path.join(HERE, "ground-copper.txt"))        # x 150..580, y -180..45
BAD = HARD | frozenset(FAR.blocking()) | frozenset(FAR.cliffs)
BOX = (137, -164, 412, 47)          # kept free besides: the way of the steelworks' two ore lines, as in make_copper2.py
if __name__ == "__main__":
    d, lay = district("coal2", box=BOX, edit=worked_out(ground=FAR), options=dict(work=3_000_000), over={(137, 46)}, later={"coal2_join": ["j/"]},
                      keep=BAD | rect(174, 36, 195, 41) | beyond(BOX, ports_of("copper2") + ports_of("iron2") + [(97, 50), (147, 29)]))
