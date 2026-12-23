"""The big field's next two rows, to the heads of the nearer field's (iron4.fk): two roboports first, then drills and lines."""
from base import *
from lines import *

FAR = read_terrain(os.path.join(HERE, "ground-copper.txt"))        # x 150..580, y -180..45
BAD = HARD | frozenset(FAR.blocking()) | frozenset(FAR.cliffs)
BOX = (300, -140, 567, -30)
if __name__ == "__main__":
    d, lay = district("iron4", box=BOX, edit=worked_out(ground=FAR), joins=(300, -140, 580, -40), options=dict(work=3_000_000), over={(308, -57), (308, -50)},
                      keep=BAD | beyond(BOX, ports_of("copper2") + ports_of("iron2") + ports_of("iron3") + ports_of("iron4")))
    part("iron4_ports", d, lay, ["p1", "p2"], nets=[])
