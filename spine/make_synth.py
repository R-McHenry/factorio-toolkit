"""The coal's plastic (synth.fk), with the splitter that puts it on the oil rib's own belt."""
from base import *
if __name__ == "__main__":
    district("synth", box=(153, 40, 268, 155), over={(155, 153)}, later={"synth_join": ["j/"]}, options=dict(work=4_000_000))
