"""Every district in the order they are pasted; each keeps off what comes before it.

    python make_all.py            compile them all, then look at the whole (lab/checks.py)
    python make_all.py mall       compile one
"""
import os, subprocess, sys

ORDER = ["plant", "cistern", "starter", "chain", "iron1", "stone1", "bank", "beltry", "armoury", "copper1", "coal1", "fe1", "cu1", "spine", "kiosk", "circuits",
         "mall", "stoneworks", "steel", "radar", "labs", "redgreen", "plant2", "spent", "fe2", "fe3", "cu2", "pipes", "oil", "concrete", "oretap", "strip", "red", "ports", "blue", "military",
         "robots", "blues", "wells", "corner", "red2", "wares", "mains", "purple", "yellow", "mall2", "stores", "packs", "silo", "floors", "freight", "marks", "mall3", "iron2", "fe4", "copper2", "cu3", "steelworks", "coal2", "iron3",
         "lasermaker", "road", "stone2", "uranium", "nuclear", "iron4", "guard", "pickets", "lasers", "copper4", "synth", "thick", "outpost", "pyre", "lantern", "swallow"]
ELSEWHERE = ["mines", "more", "vulcanus", "fulgora", "gleba", "aquilo", "albatross", "modules", "beacons", "cargo"]       # not on Nauvis, or read off what the others wrote
SCRIPT = dict.fromkeys(("fe1", "fe2", "fe3", "cu1", "cu2"), "columns")      # a script that makes several

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    for n in sys.argv[1:] or ORDER + ELSEWHERE:
        if n == "oretap":
            continue                    # make_concrete.py writes it
        args = [n] if n in SCRIPT else []
        subprocess.run([sys.executable, os.path.join(here, f"make_{SCRIPT.get(n, n)}.py"), *args], check=True)
    if not sys.argv[1:]:
        subprocess.run([sys.executable, os.path.join(here, "lab", "checks.py")], check=True)
