"""The direct-insertion rows: an electric drill facing south drops into a stone furnace; one belt under the furnaces
carries coal on its north lane (from a requester at the west end) and takes the plates on its south lane, which
filtered hands lift into provider chests at the east end.

A unit at column cx, row y0 is drill rows y0..y0+2, furnace y0+3..y0+4, hands y0+5, belt y0+6.
"""

def row(y0, cxs, ore, chest="passive-provider-chest"):
    cxs = sorted(cxs)
    x0, x1 = cxs[0] - 1, cxs[-1] + 1
    out = []
    for i, cx in enumerate(cxs):
        out += [f"d{i}: electric-mining-drill {cx},{y0+1} S resource={ore}",
                f"f{i}: stone-furnace {cx},{y0+4}",
                f"c{i}: inserter {cx},{y0+5} S",
                f"p{i}: inserter {cx-1},{y0+5} N"]
    belt_from, belt_to = x0 - 3, x1 + 2
    for x in range(belt_from, belt_to):
        out.append(f"b{x - belt_from}: transport-belt {x},{y0+6} E")
    # coal: a requester, a hand down onto a stub that sideloads: all of it on the belt's north lane
    out += [f'coal: requester-chest {x0-2},{y0+3} request_filters=\'{{"sections":[{{"filters":[{{"comparator":"=","count":20,"index":1,"name":"coal","quality":"normal"}}],"index":1}}]}}\'',
            f"cin: inserter {x0-2},{y0+4} N", f"stub: transport-belt {x0-2},{y0+5} S"]
    filt = f"use_filters=true filters='[{{\"index\":1,\"name\":\"{ore.replace('-ore','')}-plate\",\"quality\":\"normal\",\"comparator\":\"=\"}}]'"
    # plates: one hand at the belt's end, one from the north beside it
    out += [f"o0: fast-inserter {x1+2},{y0+6} W {filt}", f"box0: {chest} {x1+3},{y0+6}",
            f"o1: fast-inserter {x1+1},{y0+5} S {filt}", f"box1: {chest} {x1+1},{y0+4}"]
    return out

def write(path, rows, first=0, extra=()):
    lines = list(extra)
    for k, (y0, cxs, ore, *chest) in enumerate(rows, first):
        lines += [f"r{k}_{l}" for l in row(y0, cxs, ore, *chest)]
    open(path, "w").write("# written by rows.py\n" + "\n".join(lines) + "\n")
