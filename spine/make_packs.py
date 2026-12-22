from base import *
TOP, END, READS = 236, 296, [(96, 254), (97, 278), (96, 289)]
with open(os.path.join(HERE, "ents", "packbelts.ent"), "w") as f:
    f.write("# written by make_packs.py: the loop, and the end of the purple rib's belt\n")
    pts = [(96, y, "S") for y in range(TOP, END)] + [(96, END, "E")] + [(97, y, "N") for y in range(END, TOP - 1, -1)]
    f.write("".join(f"transport-belt {x},{y} {d}\n" for x, y, d in pts if (x, y) not in READS))
    f.write("transport-belt 94,254 S\ntransport-belt 94,255 S\n")
d, lay = district("packs", box=(86, 236, 99, 296))
