"""The big iron field in the far east: its port first, for it shows the ground, then drills and lines. It stands on the far copper's poles and roboports."""
from base import *
from lines import *

FAR = read_terrain(os.path.join(HERE, "ground-copper.txt"))        # x 150..580, y -180..45
BAD = HARD | frozenset(FAR.blocking()) | frozenset(FAR.cliffs)
BOX = (170, -140, 567, 40)
if __name__ == "__main__":
    d, lay = district("iron3", box=BOX, edit=worked_out(ground=FAR), joins=(500, -135, 580, -60), options=dict(work=3_000_000),
                      keep=BAD | beyond(BOX, ports_of("copper2") + ports_of("iron2") + ports_of("iron3") + [(97, 50), (147, 29)]))
    part("iron3_lines", d, lay, ["p1"], nets=["a", "b"])
