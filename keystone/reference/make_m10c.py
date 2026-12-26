"""M10c: the two Processors in the place of M4's BlueCircuits (m10c.fk), on h15.json without it. Writes the decon lines that clear the ground too."""
from base import *
if __name__ == "__main__":
    st = Stands("h15.json"); r = st.readings[0]; L = r.layout; site, box = rect(180, 98, 221, 146), rect(178, 97, 237, 146)
    # all of the old works and what brought it its goods inside the box goes; poles only where the new works stand
    wells = {tuple(l.split()[3].split(",")) for l in open(os.path.join(OUT, "m4_wells.fkp")) if l.startswith("e ") and "pipe" in l}; through = {(int(x), int(y)) for x, y in wells}      # the crude's way to the refineries, down column 223: cleared once with the rest, and M4 stood without oil for hours
    drop = [k for k, e in L.entities.items() if tuple(L.xy(e)) in (site if is_pole(e) else box) and e.name != "roboport" and tuple(L.xy(e)) not in through]
    left = L.with_entities(remove=drop); st.readings[0] = dataclasses.replace(r, layout=left); st.cells = cells(left)
    print(len(drop), "pieces go; of", len(set(drop)), "poles", sum(is_pole(L.entities[k]) for k in drop))
    kept = [(L.xy(e), e.name) for e in L.entities.values() if tuple(L.xy(e)) in rect(178, 97, 217, 146) and tuple(L.xy(e)) not in {tuple(L.xy(L.entities[k])) for k in drop}]; print("kept in the big box:", kept)
    district("m10c", box=(176, 97, 246, 146), stands=st, research="all", hands=("inserter", "long-handed-inserter", "fast-inserter"), joins=[(238, 122), (237, 122)], parts={"m10c": []})
    # what the new works puts back in the same place stays: six belts ordered out and pasted again as they were left the play waiting for ever for the old ones to go
    n = read_layout(os.path.join(OUT, "m10c.fkp")); same = {(e.name, tuple(n.xy(e)), n.dir(e) or 0) for e in n.entities.values()}; drop = [k for k in drop if (L.entities[k].name, tuple(L.xy(L.entities[k])), L.dir(L.entities[k]) or 0) not in same or L.xy(L.entities[k])[0] <= 217]
    open(os.path.join(OUT, "m10c_old.fkp"), "w").write("fkp 3 m10c_old\n" + "".join(f"e o{n} {L.entities[k].name} {L.xy(L.entities[k])[0]},{L.xy(L.entities[k])[1]}\n" for n, k in enumerate(drop) if L.xy(L.entities[k])[0] > 217))
    out = ["decon 178,97,217,146"] + takeout("m10c_old"); print(len(out), "orders clear it"); open(os.path.join(HERE, "ents", "m10c_goes.txt"), "w").write("\n".join(out) + "\n")
