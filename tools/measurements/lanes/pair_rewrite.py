"""Pass 37: sort every pair port of the corpus into a whole belt or two ports, and rewrite the
source to the new port rules (G14, M16, M17, J7).

    python pair_rewrite.py DUMP.json --sort OUT.md        the sort, as a list (nothing written)
    python pair_rewrite.py DUMP.json --write              rewrite each design.fk in place

DUMP.json is ``pair_dump.py``'s reading of the designs, elaborated as they were before the pass
(when an edge of two lanes was one port and every net naming it took both lanes).

The rules it follows (the owner's, pass 37):

- A port ``x | x`` of one item that one net is written over (nothing treats its lanes apart) is
  a whole belt: written ``in x``. Before the pass the language could not tell its two lanes
  apart (every net naming it took both, and nets meeting at it joined), so every same-item pair
  port is one net's; a doubtful one (its net's drivers are several one-item lines, which the
  router placed lane by lane, pass 18) is marked for the owner and still written as a whole belt,
  the reading that keeps the elaborated nets as they route today.
- A port ``a | b`` of two items is two ports on one edge, a lane each, named in lane order:
  ``port fe_in, cu_in: in iron-plate | copper-plate``. The names come from the items (or the
  parameters, ``$a | $b`` -> ``a_in, b_in``).
- A net that names a two-item port takes the lane its own items are on (its connections at
  other ports); a net whose own items are on both lanes (a cell's inner net over its pair belt)
  is written as two nets, one a lane, each with the connections whose items are its lane's
  (a machine whose port takes both lanes' items is in both). A lane part with nothing but pair
  ports where the net had other connections is left out (a leftover lane passed on).
- ``|`` on a cells port becomes a comma list (M17).
"""
import json
import os
import re
import sys
from collections import defaultdict

ABBR = {"iron-plate": "fe", "copper-plate": "cu", "steel-plate": "steel",
        "electronic-circuit": "green", "advanced-circuit": "red", "processing-unit": "pu",
        "plastic-bar": "plastic", "stone": "stone", "stone-brick": "brick",
        "electric-engine-unit": "engine", "battery": "battery", "iron-gear-wheel": "gear",
        "engine-unit": "engine", "sulfur": "sulfur", "copper-cable": "cable"}

PORT_RE = re.compile(r"^(\s*)port\s+([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(in|out)\s+(.*?)\s*(@.*)$")
NET_RE = re.compile(r"^(\s*)net\s+([A-Za-z_][A-Za-z0-9_]*)(.*?):\s*(.*)$")
MODULE_RE = re.compile(r"^\s*module\s+([A-Za-z_][A-Za-z0-9_]*)")


def flat(items):
    return [i for ln in items for i in ln]


def lane_words(text):
    """``a | b`` -> (["a"], ["b"]): the written items of each lane."""
    parts = [p.strip() for p in text.split("|")]
    return [[w.strip() for w in p.split(",") if w.strip()] for p in parts]


class Design:
    def __init__(self, path, data):
        self.path = path
        self.ports, self.nets, self.insts = data["ports"], data["nets"], data["insts"]
        self.lines = open(path, encoding="utf-8").read().split("\n")
        self.module_at = self._modules()

    def _modules(self):
        """{line number (1-based): the module whose body holds it, "" at the top}."""
        out, cur, depth = {}, "", 0
        for k, text in enumerate(self.lines, 1):
            m = MODULE_RE.match(text)
            if m and depth == 0:
                cur = m.group(1)
            out[k] = cur if depth > 0 or m else ""
            depth += text.count("{") - text.count("}")
            if depth == 0 and not m:
                cur = ""
        return out

    def module_of_inst(self, inst):
        return self.insts[inst]["of"] if inst else ""


def pair_ports(d):
    """{line: {"name", "module", "edges": [port path...], "same": bool per instance}} for every
    edge port line of two lanes."""
    rows = {}
    for p, port in d.ports.items():
        if port["kind"] != "edge" or len(port["items"]) != 2:
            continue
        r = rows.setdefault(port["line"], {"name": port["name"], "paths": [], "same": set(),
                                           "lanes": set()})
        r["paths"].append(p)
        lo, hi = port["items"]
        r["same"].add(bool(lo) and set(lo) == set(hi))
        r["lanes"].add((tuple(lo), tuple(hi)))
    return rows


def resolve(d, scope, ref):
    """The port paths a written reference names from ``scope`` (as elaboration resolves it)."""
    m = re.fullmatch(r"(.+?)\.([A-Za-z_][A-Za-z0-9_]*)", ref)
    if m is None:                                   # the module's own port from inside
        p = f"{scope}.{ref}"
        return [p] if p in d.ports else []
    path, port = m.group(1), m.group(2)
    bases = [scope]
    for part in path.split("/"):
        mi = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)(?:\[(-?\d+|\*)\])?", part)
        name, idx = mi.group(1), mi.group(2)
        nxt = []
        for b in bases:
            c = f"{b}/{name}" if b else name
            if idx is None:
                nxt.append(c)
            else:
                cells = sorted(int(k.rsplit("/", 1)[1]) for k in d.insts
                               if k.startswith(c + "/") and k.count("/") == c.count("/") + 1
                               and k.rsplit("/", 1)[1].isdigit())
                if idx == "*":
                    nxt += [f"{c}/{k}" for k in cells]
                else:
                    k = int(idx)
                    k = cells[k] if k >= 0 else cells[k] if cells else None
                    if k is not None:
                        nxt.append(f"{c}/{k}")
        bases = nxt
    return [f"{b}.{port}" for b in bases if f"{b}.{port}" in d.ports]


def split_conns(text):
    """``a.p rate=1/s, b.q -> c.r`` -> ([driver texts], [consumer texts])."""
    drv, _, con = text.partition("->")
    return ([c.strip() for c in drv.split(",") if c.strip()],
            [c.strip() for c in con.split(",") if c.strip()])


def conn_ref(conn_text):
    return conn_text.split()[0]


LANE_SPLIT = {}


def lane_split(folder):
    """{design: {net placed as `net=g|g` in some round's layout}} from a corpus run's layouts."""
    out = {}
    for f in os.listdir(folder):
        if not f.endswith(".fkp"):
            continue
        name = f.split(".")[0]
        for m in re.finditer(r"net=([^ |\n]+)\|\1(?=[ \n])", open(os.path.join(folder, f), encoding="utf-8").read()):
            out.setdefault(name, set()).add(m.group(1))
    return out


def main():
    dump = json.load(open(sys.argv[1]))
    mode = sys.argv[2]
    if "--layouts" in sys.argv:
        LANE_SPLIT.update(lane_split(sys.argv[sys.argv.index("--layouts") + 1]))
    sort_rows, problems = [], []
    for path, data in sorted(dump.items()):
        d = Design(path, data)
        design_name = os.path.basename(os.path.dirname(path))
        pp = pair_ports(d)
        # the port lines: whole or two (mixed instances are a problem)
        kind = {}
        for line, r in pp.items():
            if r["same"] == {True}:
                kind[line] = "whole"
            elif r["same"] == {False}:
                kind[line] = "two"
            else:
                kind[line] = "mixed"
                problems.append(f"{design_name}:{line} port {r['name']}: same item in some "
                                "instances, two in others")
        two_paths = {p: line for line, r in pp.items() if kind[line] == "two" for p in r["paths"]}
        whole_paths = {p: line for line, r in pp.items() if kind[line] == "whole"
                       for p in r["paths"]}
        # each module's ports, for names
        mod_ports = defaultdict(set)
        for p, port in d.ports.items():
            mod_ports[d.module_of_inst(port["instance"])].add(port["name"])
        # new names of each two-item port line
        names = {}
        for line, r in pp.items():
            if kind[line] != "two":
                continue
            m = PORT_RE.match(d.lines[line - 1])
            words = lane_words(m.group(4))
            name = r["name"]
            stem, suf = (name.rsplit("_", 1) + [""])[:2] if "_" in name else (name, "")
            if suf not in ("in", "out"):
                stem, suf = name, ""
            tags = []
            for w in words:
                w0 = w[0] if w else "x"
                tags.append(w0[1:] if w0.startswith("$") else ABBR.get(w0, w0.split("-")[0]))
            if tags[0] == tags[1]:
                tags = [tags[0] + "_l", tags[1] + "_r"]
            mod = d.module_at.get(line, "")
            taken = mod_ports[mod] - {name}
            new = [f"{t}_{suf}" if suf else f"{name}_{t}" for t in tags]
            if any(n in taken for n in new):
                new = [f"{stem}_{t}_{suf}" if suf else f"{name}_{t}" for t in tags]
            names[line] = new
        # the nets that name a two-item port: their lanes
        net_lines = defaultdict(list)
        for n, net in d.nets.items():
            if "/mate" in n:
                continue
            if any(c[0] in two_paths for c in net["conns"]):
                net_lines[net["line"]].append(n)
        decisions = {}
        for line, members in sorted(net_lines.items()):
            text = d.lines[line - 1]
            m = NET_RE.match(text)
            if m is None:
                problems.append(f"{design_name}:{line} net line not on one line: {text.strip()}")
                continue
            drv, con = split_conns(m.group(4))
            per_inst = []
            for n in members:
                net = d.nets[n]
                scope = net["scope"]
                items_at = {}
                for port, role, its in net["conns"]:
                    items_at.setdefault(port, set()).update(its)
                own = set()
                for port, role, its in net["conns"]:
                    if port not in two_paths:
                        own |= set(its)
                lanes_of_ref, items_of_ref, line_of_ref = {}, {}, {}
                for c in drv + con:
                    ref = conn_ref(c)
                    ps = resolve(d, scope, ref)
                    if not ps:
                        problems.append(f"{design_name}:{line} {n}: {ref} resolves to nothing")
                        continue
                    if all(p in two_paths for p in ps):
                        line_of_ref[ref] = two_paths[ps[0]]
                        lanes = set()
                        for p in ps:
                            lo, hi = d.ports[p]["items"]
                            if not own:
                                lanes |= {"L", "R"}
                            else:
                                if own & set(lo):
                                    lanes.add("L")
                                if own & set(hi):
                                    lanes.add("R")
                        lanes_of_ref[ref] = frozenset(lanes)
                    else:
                        its = set()
                        for p in ps:
                            its |= items_at.get(p, set())
                        items_of_ref[ref] = frozenset(its)
                per_inst.append((lanes_of_ref, items_of_ref, line_of_ref))
            # one decision for the line, the same in every instance
            first = per_inst[0]
            if any(pi[0] != first[0] for pi in per_inst):
                problems.append(f"{design_name}:{line} net {m.group(2)}: lanes differ between "
                                f"instances {[sorted((k, sorted(v)) for k, v in pi[0].items()) for pi in per_inst]}")
            decisions[line] = (m, drv, con, per_inst)
        # the sort rows
        for line, r in sorted(pp.items()):
            nets_here = sorted({d.nets[n]["joined"] for n in d.nets
                                if any(c[0] in r["paths"] for c in d.nets[n]["conns"])})
            doubt = ""
            if kind[line] == "whole":
                # a net placed lane by lane today (the router's `g|g`, pass 18: several one-item
                # lines kept a lane each): the player may have meant a net a lane
                split = [j for j in nets_here if j in LANE_SPLIT.get(design_name, ())]
                if split:
                    doubt = (f"net {', '.join(split[:3])} is placed lane by lane today (`net="
                             f"{split[0]}|{split[0]}`): a net a lane was a possible reading")
            sort_rows.append((design_name, line, r["name"], kind[line],
                              d.lines[line - 1].strip(), nets_here, doubt,
                              names.get(line)))
        if mode == "--write":
            write(d, pp, kind, names, decisions, two_paths, problems, design_name)
    if mode == "--sort":
        report(sort_rows, problems, sys.argv[3])
    for p in problems:
        print("PROBLEM", p)


def write(d, pp, kind, names, decisions, two_paths, problems, design_name):
    lines = list(d.lines)
    # ports
    for line, r in pp.items():
        text = lines[line - 1]
        m = PORT_RE.match(text)
        indent, name, way, items, at = m.groups()
        words = lane_words(items)
        if kind[line] == "whole":
            lines[line - 1] = f"{indent}port {name}: {way} {', '.join(words[0])} {at}"
        elif kind[line] == "two":
            a, b = names[line]
            lines[line - 1] = f"{indent}port {a}, {b}: {way} {items} {at}"
    # along= of a Stack over a two-item port: the left lane's new name, in the cell's module
    renamed = {}
    for line, r in pp.items():
        if kind[line] == "two":
            renamed[(d.module_at.get(line, ""), r["name"])] = names[line][0]
    for k, text in enumerate(lines):
        m = re.search(r"cell=([A-Za-z_][A-Za-z0-9_]*)", text)
        if m:
            for (mod, old), new in renamed.items():
                if mod == m.group(1):
                    text = re.sub(rf"\balong={re.escape(old)}\b", f"along={new}", text)
        lines[k] = text
    # the new name of a two-item port path's lane
    lane_name = {}
    for p, line in two_paths.items():
        lane_name[p] = dict(zip(("L", "R"), names[line]))
    # nets
    for line, (m, drv, con, per_inst) in decisions.items():
        indent, net, words, _rest = m.groups()
        lanes_of_ref, items_of_ref, line_of_ref = per_inst[0]
        both = any(len(v) == 2 for v in lanes_of_ref.values())

        def renamed_ref(ref, ln):
            # `s1[0].in_in` -> `s1[0].fe_in`; `in_in` (own port) -> `fe_in`
            head, dot, port = ref.rpartition(".")
            new = dict(zip(("L", "R"), names[line_of_ref[ref]]))[ln]
            return f"{head}{dot}{new}" if dot else new

        def conn_text(c, ln):
            ref = conn_ref(c)
            rest = c[len(ref):]
            if ref in lanes_of_ref:
                return renamed_ref(ref, ln) + rest
            return c

        if not both:
            ln = None
            for v in lanes_of_ref.values():
                ln = next(iter(v)) if v else None
            if ln is None:
                problems.append(f"{design_name}:{line} net {net}: no lane")
                continue
            new_d = [conn_text(c, ln) for c in drv]
            new_c = [conn_text(c, ln) for c in con]
            lines[line - 1] = f"{indent}net {net}{words}: {', '.join(new_d)} -> {', '.join(new_c)}"
            continue
        # two lane nets
        out = []
        # the items of each lane over every pair port of the net
        lane_items = {"L": set(), "R": set()}
        for ref in lanes_of_ref:
            p = next(p for p, l2 in two_paths.items() if l2 == line_of_ref[ref])
            lo, hi = d.ports[p]["items"]
            lane_items["L"] |= set(lo)
            lane_items["R"] |= set(hi)
        had_other = bool(items_of_ref)
        for ln in ("L", "R"):
            keep_d, keep_c, other = [], [], False
            for side, src in ((keep_d, drv), (keep_c, con)):
                for c in src:
                    ref = conn_ref(c)
                    if ref in lanes_of_ref:
                        if ln in lanes_of_ref[ref]:
                            side.append(conn_text(c, ln))
                    else:
                        its = items_of_ref.get(ref, frozenset())
                        if not its or its & lane_items[ln]:
                            side.append(c)
                            other = True
            if had_other and not other:
                problems.append(f"{design_name}:{line} net {net}: its {ln} lane part has only "
                                "pair ports: left out (a leftover lane)")
                continue
            if not keep_d or not (keep_c or keep_d):
                problems.append(f"{design_name}:{line} net {net}: its {ln} lane part has no driver")
            tag = renamed_ref(next(iter(lanes_of_ref)), ln).rpartition(".")[2]
            tag = tag.rsplit("_", 1)[0] if tag.endswith(("_in", "_out")) else tag
            out.append(f"{indent}net {net}_{tag}{words}: {', '.join(keep_d)} -> {', '.join(keep_c)}")
        lines[line - 1] = "\n".join(out)
    # cells ports with `|` (M17)
    for k, text in enumerate(lines):
        m = PORT_RE.match(text)
        if m and "@cells" in m.group(5) and "|" in m.group(4):
            indent, name, way, items, at = m.groups()
            lines[k] = f"{indent}port {name}: {way} {', '.join(flat(lane_words(items)))} {at}"
    open(d.path, "w", encoding="utf-8", newline="\n").write("\n".join(lines))


def report(rows, problems, out):
    whole = [r for r in rows if r[3] == "whole"]
    two = [r for r in rows if r[3] == "two"]
    lines = ["# Pair ports of the corpus, sorted (pass 37)", "",
             "Made by `tools/measurements/lanes/pair_rewrite.py --sort` from the designs as "
             "they stood before the pass. Before it, an edge of two lanes was one port, every "
             "net that named it took both lanes, and nets meeting there joined: so a pair port "
             "of one item (`x | x`) could only ever be one net's, a whole belt. The sort "
             "follows the owner's rules (G14, J7): one net over `x | x` is a whole belt, written "
             "`in x`; `a | b` is two ports, a lane each, and its nets one a lane.", "",
             f"- same item, one net, whole belt: {len(whole)} port lines",
             f"- two items, two ports (a net a lane): {len(two)} port lines",
             f"- same item, two nets: 0 port lines (none can be written before the pass: two "
             "nets naming one port joined into one)",
             f"- doubtful (marked below; written as a whole belt, the reading that keeps the "
             f"elaborated nets as they route today): {sum(1 for r in whole if r[6])}", ""]
    lines += ["## Doubtful, for the owner", ""]
    for r in whole:
        if r[6]:
            lines.append(f"- {r[0]}:{r[1]} `{r[4]}`: {r[6]}")
    lines += ["", "## Same item: whole belt (written `in x`)", ""]
    for r in whole:
        lines.append(f"- {r[0]}:{r[1]} `{r[4]}` (net {', '.join(r[5][:3])}"
                     f"{'...' if len(r[5]) > 3 else ''}){' DOUBTFUL' if r[6] else ''}")
    lines += ["", "## Two items: two ports", ""]
    for r in two:
        lines.append(f"- {r[0]}:{r[1]} `{r[4]}` -> `port {', '.join(r[7])}`")
    if problems:
        lines += ["", "## Notes from the rewrite", ""] + [f"- {p}" for p in problems]
    open(out, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
