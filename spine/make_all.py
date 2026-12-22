"""Every district in the order they are pasted; each keeps off what comes before it.

    python make_all.py            compile them all
    python make_all.py mall       compile one
"""
import os, subprocess, sys

ORDER = ["plant", "starter", "chain", "iron1", "stone1", "bank", "copper1", "coal1", "fe1", "cu1", "spine", "kiosk", "circuits",
         "mall", "stoneworks", "steel", "labs", "redgreen", "plant2", "fe2", "fe3", "cu2", "pipes", "oil", "strip", "red", "ports", "blue"]
SCRIPT = dict.fromkeys(("fe1", "fe2", "fe3", "cu1", "cu2"), "columns")      # a script that makes several

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    for n in sys.argv[1:] or ORDER:
        subprocess.run([sys.executable, os.path.join(here, f"make_{SCRIPT.get(n, n)}.py"), n], check=True)
