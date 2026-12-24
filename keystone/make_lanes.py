"""The launch yard's light oil hangs on its gas, the gas on its little plastic, and that on the structures' casters. M11a's plastic comes onto the lane next to the casters' hands and the yard's own is left standing on the far one:
the refineries fill with gas, and rocket fuel falls from 36 a minute to 11. So the lanes change places in front of LowDensity (203,-108): the yard's from the west onto the near lane, M11a's from the east onto the far one. Writes out/plastic_lanes.fkp."""
from base import *
E = ["a transport-belt 203,-110 W", "b transport-belt 202,-110 W", "c transport-belt 201,-110 S", "d transport-belt 201,-109 E", "e transport-belt 202,-109 E", "f transport-belt 203,-109 S", "g transport-belt 203,-108 S",
     "u1 underground-belt 201,-108 E ug=in", "u2 underground-belt 205,-108 E ug=out", "h transport-belt 206,-108 N", "i transport-belt 206,-109 W", "j transport-belt 205,-109 W", "k transport-belt 204,-109 W"]
open(os.path.join(OUT, "plastic_lanes.fkp"), "w").write("fkp 3 plastic_lanes\n" + "".join(f"e {l}\n" for l in E)); print(len(E), "pieces")
