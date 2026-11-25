"""bp.py: a hand-written list of entities -> a Factorio 2.x blueprint string.

  python hand/bp.py hand/NAME.txt        writes hand/NAME.bp   (paste: ./fk sim game paste hand/NAME.bp @X,Y as NAME)

One entity a line:   NAME X Y [DIR] [key=value ...]      (# starts a comment)
  X Y    the entity's top-left tile, relative to the paste origin (the centre is worked out
         from the size table below; unknown names are taken as 1x1)
  DIR    n e s w (default n). For an inserter it is the way items MOVE (n = picks from the
         south, drops to the north); the script turns it into the blueprint's own direction.
  recipe=iron-gear-wheel
  req=iron-plate:40,copper-plate:20      logistic requests (requester chest)
  filter=iron-ore                        inserter filter (comma list) / storage chest filter
  bar=4                                  chest slot limit
  lim=iron-gear-wheel<100                inserter: runs only while the logistic network holds fewer than N (lim=ITEM>N: more than N)
  type=input|output                      underground belt
A line `rep N DX DY` repeats the lines up to `end` N times, shifted by DX,DY each time.
"""
import base64, json, sys, zlib

SIZE = {"assembling-machine-1": (3, 3), "assembling-machine-2": (3, 3), "stone-furnace": (2, 2),
        "steel-furnace": (2, 2), "electric-furnace": (3, 3), "burner-mining-drill": (2, 2),
        "electric-mining-drill": (3, 3), "roboport": (4, 4), "lab": (3, 3), "solar-panel": (3, 3),
        "accumulator": (2, 2), "centrifuge": (3, 3), "splitter": (2, 1), "offshore-pump": (1, 1), "boiler": (3, 2),
        "steam-engine": (3, 5), "pumpjack": (3, 3), "oil-refinery": (5, 5), "chemical-plant": (3, 3),
        "radar": (3, 3), "storage-tank": (3, 3), "big-electric-pole": (2, 2), "substation": (2, 2),
        "gun-turret": (2, 2), "rocket-silo": (9, 9), "heat-exchanger": (3, 2), "steam-turbine": (3, 5), "nuclear-reactor": (5, 5), "pump": (1, 2), "beacon": (3, 3)}
DIR = {"n": 0, "e": 4, "s": 8, "w": 12}
INSERTERS = {"inserter", "burner-inserter", "long-handed-inserter", "fast-inserter", "bulk-inserter"}


def parse(text):
    lines = [l.split("#")[0].strip() for l in text.splitlines()]
    lines = [l for l in lines if l]
    out, i = [], 0

    def one(l, ox, oy):
        p = l.split()
        name, x, y = p[0], float(p[1]) + ox, float(p[2]) + oy
        d, kv = "n", {}
        for w in p[3:]:
            if "=" in w:
                k, v = w.split("=", 1)
                kv[k] = v
            else:
                d = w
        w_, h_ = SIZE.get(name, (1, 1))
        if DIR[d] in (4, 12) and name in ("splitter", "offshore-pump", "boiler", "steam-engine", "pump", "heat-exchanger", "steam-turbine"):
            w_, h_ = h_, w_
        e = {"name": name, "position": {"x": x + w_ / 2, "y": y + h_ / 2}}
        dd = DIR[d]
        if name in INSERTERS:
            dd = (dd + 8) % 16          # a blueprint inserter faces where it picks from
        if dd:
            e["direction"] = dd
        if "recipe" in kv:
            e["recipe"] = kv["recipe"]
        if "req" in kv:
            fs = []
            for k, it in enumerate(kv["req"].split(",")):
                n, c = it.split(":")
                fs.append({"index": k + 1, "name": n, "quality": "normal", "comparator": "=", "count": int(c)})
            e["request_filters"] = {"sections": [{"index": 1, "filters": fs}]}
        if "filter" in kv:
            if name in INSERTERS:
                e["use_filters"] = True
                e["filters"] = [{"index": k + 1, "name": n, "quality": "normal", "comparator": "="}
                                for k, n in enumerate(kv["filter"].split(","))]
            else:
                e["request_filters"] = {"sections": [{"index": 1, "filters": [
                    {"index": 1, "name": kv["filter"], "quality": "normal", "comparator": "=", "count": 0}]}]}
        if "lim" in kv:      # lim=ITEM<N : works only while the logistic network holds fewer than N
            op = "<" if "<" in kv["lim"] else ">"
            it, n = kv["lim"].split(op)
            e["control_behavior"] = {"connect_to_logistic_network": True, "logistic_condition": {
                "first_signal": {"type": "item", "name": it}, "constant": int(n), "comparator": op}}
        if "sfilter" in kv:  # (marten) splitter: sfilter=ITEM prio=left|right sends ITEM out that side
            e["filter"] = {"name": kv["sfilter"], "quality": "normal", "comparator": "="}
            e["output_priority"] = kv.get("prio", "left")
        elif "prio" in kv:   # splitter: prio=left|right alone = output priority, no filter
            e["output_priority"] = kv["prio"]
        if "bar" in kv:
            e["bar"] = int(kv["bar"])
        if "type" in kv:
            e["type"] = kv["type"]
        return e

    while i < len(lines):
        l = lines[i]
        if l.startswith("rep "):
            _, n, dx, dy = l.split()
            j = lines.index("end", i)
            for k in range(int(n)):
                for b in lines[i + 1:j]:
                    out.append(one(b, k * float(dx), k * float(dy)))
            i = j + 1
        else:
            out.append(one(l, 0, 0))
            i += 1
    for k, e in enumerate(out):
        e["entity_number"] = k + 1
    return out


def main():
    src = sys.argv[1]
    ents = parse(open(src, encoding="utf-8").read())
    doc = {"blueprint": {"item": "blueprint", "label": src, "entities": ents, "version": 562949954273281}}
    s = "0" + base64.b64encode(zlib.compress(json.dumps(doc).encode(), 9)).decode()
    dst = src.rsplit(".", 1)[0] + ".bp"
    open(dst, "w").write(s)
    print(f"{dst}: {len(ents)} entities")


main()
