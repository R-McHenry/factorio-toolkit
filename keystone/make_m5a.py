"""M5a, the fuel works: Spine's uranium works (spine/out/uranium.fkp, read only) as they are, and our own way there: two more roboports (the second holds the works: their hands ask the network how many cells there are) and three big poles from M4's water line, acid from M4's at 296,150. Writes ents and out/m5a_way.fkp, out/m5a_frame.fkp."""
from base import *
from make_m4w import pipe_run
PORT, POLES = (404, 124), [(399, 168), (404, 140), (401, 114), (414, 108), (416, 84)]        # round the cliffs from 392,81 to 425,123, and the third where M4's port still reaches (row 113); the first pole is M4's, the last the works'
run = pipe_run((296, 150), (296, 151), (400, 151), (400, 99), (405, 99)); ent("m5a_way", run)
if __name__ == "__main__":
    names = ("m1", "m3_long", "m4", "m4_water", "m4_frame", "m4_ports", "m4_silo", "m4_wells")
    lays = {n: read_layout(os.path.join(OUT, n + ".fkp")) for n in names}; lays["uranium"] = read_layout(os.path.join(ROOT, "spine", "out", "uranium.fkp"))
    way = os.path.join(OUT, "m5a_way.fkp"); L = []
    for i, l in enumerate(run): n, c, *d = l.split(); L.append(f"e w{i} {n} {c}" + (f" {d[0]}" if d else ""))
    open(way, "w").write("fkp 3 m5a_way\n" + "\n".join(L) + "\n")
    open(os.path.join(OUT, "m5a_frame.fkp"), "w").write("fkp 3 m5a_frame\n" + "".join(f"e p{i} big-electric-pole {x},{y}\n" for i, (x, y) in enumerate(POLES)) + f"e port roboport {PORT[0]},{PORT[1]}\ne port2 roboport 411,104\ne s medium-electric-pole 414,104\nw 0 copper p3 s\ne q medium-electric-pole {PORT[0] - 2},{PORT[1] - 5}\ne r medium-electric-pole {PORT[0] + 3},{PORT[1] - 2}\n" + "".join(f"w 0 copper p{i} p{i + 1}\n" for i in range(len(POLES) - 1)) + "w 0 copper p2 q\nw 0 copper q r\n")
    w, f = read_layout(way), read_layout(os.path.join(OUT, "m5a_frame.fkp"))
    for n, l in lays.items():
        for t, k in (("way", w), ("frame", f)):
            hit = cells(k) & cells(l)
            if hit: print(t, "stands on", n, sorted(hit)[:6])
        print(n, "| pipes met", strangers(w, [l]), "| undergrounds", crossed(w, [(l, (0, 0))])) if strangers(w, [l]) or crossed(w, [(l, (0, 0))]) else None
    print(len(run), "pieces;", bill_of(w))
    # the works themselves: Spine's file with a plain chest where theirs asks carriers for iron (we have no such chest to spare); robots fill it, 200 plates for 200 cells
    t = open(os.path.join(ROOT, "spine", "out", "uranium.fkp")).read(); L = []
    for l in t.split("\n"):
        if " requester-chest 417,84" in l: l = l.split(" requester-chest ")[0] + " steel-chest 417,84"
        L.append(l)
    first = ("electric-mining-drill", "pipe", "pipe-to-ground", "transport-belt", "medium-electric-pole", "big-electric-pole")      # the drills and what they need: their first ore makes centrifuges known
    isfirst = lambda l: l.startswith("e ") and l.split()[2] in first
    head = [l for l in L if l.startswith(("fkp", "area", "inst"))]
    open(os.path.join(OUT, "m5a_drills.fkp"), "w").write("\n".join(head + [l for l in L if isfirst(l)] + [l for l in L if l.startswith("w ") and "copper" in l]) + "\n")
    open(os.path.join(OUT, "m5a_works.fkp"), "w").write("\n".join(l for l in L if not isfirst(l) and not (l.startswith("w ") and "copper" in l)))
    lim = lambda item, n: f"connect_to_logistic_network=true logistic_condition='{{\"comparator\":\"<\",\"constant\":{n},\"first_signal\":{{\"name\":\"{item}\",\"type\":\"item\"}}}}'"
    # iron and gears off M4's belts, and more red circuits off R1's tap: what four centrifuges take
    open(os.path.join(OUT, "m5a_taps.fkp"), "w").write("fkp 3 m5a_taps\n" + f"e h0 inserter 169,155 W {lim('iron-plate', 1200)}\ne c0 passive-provider-chest 170,155\ne h1 inserter 182,193 W {lim('iron-gear-wheel', 450)}\ne c1 passive-provider-chest 183,193\ne h2 inserter 216,136 N {lim('advanced-circuit', 600)}\ne c2 passive-provider-chest 216,137\ne p0 medium-electric-pole 170,156\ne s0 medium-electric-pole 173,155\nw 0 copper p0 s0\n")      # the pole: this hand stood dark through three rehearsals
    from make_m6 import job, block
    G = [(388, 96), (420, 112), (448, 100), (396, 71), (438, 90), (436, 79), (416, 74)]      # the last three: at 9:48 of a rehearsal a raid from the north-east walked in between the others and took all four centrifuges
    plan = ["# M5a, the fuel works (written by make_m5a.py): uranium, and cells for the kit's reactor, whose own hundred are gone by hour 12. Its first ore opens nuclear power.", "from m4b",
        "paste out/m5a_taps.fkp @0,0 ghosts", "game --file ../spine/lua/first.lua uranium-mining      # to the front of the queue: at hour 9 thirty of the kit's hundred cells are left", "paste out/m5a_frame.fkp @0,0 ghosts", "w: paste out/m5a_way.fkp @0,0 ghosts",
        "[ when built w"] + [l for i, (x, y) in enumerate(G) for l in (f"  g{i}: paste out/guns12.fkp @{x},{y} ghosts force", f"  game --file lua/arm.lua {x - 1},{y - 1},{x + 7},{y + 5} firearm-magazine=15")] + ["  when research uranium-mining and built g0 and built g1 and built g2", "  dr: paste out/m5a_drills.fkp @0,0 ghosts force", "  when built dr and research uranium-processing", "  game --file ../spine/lua/first.lua nuclear-power", "  u: paste out/m5a_works.fkp @0,0 ghosts force", "  when built u", "  save m5b", "  carry iron-plate 600 in @417,84 --name steel-chest", "  when research nuclear-power and have uranium-fuel-cell >= 40", "  save m5a", "]"]
    # four centrifuges on a bench of their own beside the yard (M6 wants the silo's maker for its pack), the concrete out of the silo's maker's first machine by way of the robots' stock
    open(os.path.join(OUT, "cent_bench.fkp"), "w").write("fkp 3 cent_bench\n" + "".join(f"e {l}\n" for l in ['m assembling-machine-2 286,186', 'h0 fast-inserter 288,185 E', 'h1 fast-inserter 288,186 E', 'h2 fast-inserter 288,187 E', 'c0 steel-chest 289,185', 'c1 steel-chest 289,186', 'c2 steel-chest 289,187', 'h3 fast-inserter 286,184 N', 'c3 steel-chest 286,183', 'o inserter 287,184 S', 'oc passive-provider-chest 287,183', 'p medium-electric-pole 290,184', 'r medium-electric-pole 284,184', 'q medium-electric-pole 294,184', 'k inserter 62,39 N', 'kc passive-provider-chest 62,40']) + "w 0 copper p q\nw 0 copper p r\n")
    plan += ["[ paste out/yard_frame.fkp @0,0 ghosts", "  when made rocket-silo >= 1      # until then all concrete is the silo's, and the bench's hand at 62,39 would take it into stock", "  paste out/cent_bench.fkp @0,0 ghosts", "  carry stone-brick 220 in @59,37 --name steel-chest", "  at +2m", "  carry iron-ore 44 in @59,37 --name steel-chest", "  when research uranium-processing", "  recipe @286,186 assembling-machine-2 centrifuge"]
    for item, n, c in (("steel-plate", 200, "289,185"), ("iron-gear-wheel", 400, "289,186"), ("advanced-circuit", 400, "289,187"), ("concrete", 400, "286,183")): plan += [f"  when have {item} >= {n}", f"  carry {item} {n} in @{c} --name steel-chest"]
    plan += ["]"]
    plan += ["on keep repeat 1m when alert no-research do research uranium-mining nuclear-power solar-energy", "end +180m", ""]
    open(os.path.join(HERE, "m5a.plan"), "w").write("\n".join(plan))
