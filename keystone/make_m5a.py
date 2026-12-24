"""M5a, the fuel works: Spine's uranium works (spine/out/uranium.fkp, read only) as they are, and our own way there: one more roboport and three big poles from M4's water line, acid from M4's at 296,150. Writes ents and out/m5a_way.fkp, out/m5a_frame.fkp."""
from base import *
from make_m4w import pipe_run
PORT, POLES = (404, 124), [(399, 168), (404, 140), (408, 112), (416, 84)]        # the first pole is M4's, the last the works'
run = pipe_run((296, 150), (296, 151), (400, 151), (400, 99), (405, 99)); ent("m5a_way", run)
if __name__ == "__main__":
    names = ("m1", "m3_long", "m4", "m4_water", "m4_frame", "m4_ports", "m4_silo", "m4_wells")
    lays = {n: read_layout(os.path.join(OUT, n + ".fkp")) for n in names}; lays["uranium"] = read_layout(os.path.join(ROOT, "spine", "out", "uranium.fkp"))
    way = os.path.join(OUT, "m5a_way.fkp"); L = []
    for i, l in enumerate(run): n, c, *d = l.split(); L.append(f"e w{i} {n} {c}" + (f" {d[0]}" if d else ""))
    open(way, "w").write("fkp 3 m5a_way\n" + "\n".join(L) + "\n")
    open(os.path.join(OUT, "m5a_frame.fkp"), "w").write("fkp 3 m5a_frame\n" + "".join(f"e p{i} big-electric-pole {x},{y}\n" for i, (x, y) in enumerate(POLES)) + f"e port roboport {PORT[0]},{PORT[1]}\ne q medium-electric-pole {PORT[0] + 3},{PORT[1] - 9}\ne r medium-electric-pole {PORT[0] + 3},{PORT[1] - 2}\n" + "".join(f"w 0 copper p{i} p{i + 1}\n" for i in range(3)) + "w 0 copper p2 q\nw 0 copper q r\n")
    w, f = read_layout(way), read_layout(os.path.join(OUT, "m5a_frame.fkp"))
    for n, l in lays.items():
        for t, k in (("way", w), ("frame", f)):
            hit = cells(k) & cells(l)
            if hit: print(t, "stands on", n, sorted(hit)[:6])
        print(n, "| pipes met", strangers(w, [l]), "| undergrounds", crossed(w, [(l, (0, 0))])) if strangers(w, [l]) or crossed(w, [(l, (0, 0))]) else None
    print(len(run), "pieces;", bill_of(w))
