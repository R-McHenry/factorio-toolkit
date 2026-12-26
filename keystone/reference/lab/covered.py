"""Every stock limit and logistic chest of the plan's files, against the ports of the plan: python3.12 keystone/lab/covered.py"""
import glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
files = [m for p in glob.glob(os.path.join(HERE, "*.plan")) for m in re.findall(r"paste out/(\w+)\.fkp", open(p).read())]
ports = {(8, 8)} | {tuple(l.xy(e)) for f in set(files) for l in [read_layout(os.path.join(OUT, f + ".fkp"))] for e in l.entities.values() if e.name == "roboport"}
bad = uncovered(sorted(set(files)), ports)
print(len(set(files)), "files,", len(ports), "ports,", len(bad), "pieces out of reach"); [print("  ", *b) for b in bad]
far = [(f, e.name, *l.xy(e)) for f in sorted(set(files)) for l in [read_layout(os.path.join(OUT, f + ".fkp"))] for e in l.entities.values() if not built_from(ports, l.xy(e))]
print(len(far), "pieces where no roboport builds", far[:5])
sys.exit(bool(bad or far))
