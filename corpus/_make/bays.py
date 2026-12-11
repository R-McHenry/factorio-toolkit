"""Write the megabase bay and chain entries of the corpus from lab-session (read-only there).

    python corpus/_make/bays.py [NAME ...]

Each entry copies the lab build's own sources (``lab-session/fk-run/lab/<lab>/``: ``lab_feed.fk``
and every file it imports, transitively, and the Literal files they name) and its layout
``lab_feed.fkp`` (the factory layout of the lab build: the design's own entities, poles
included; the lab's stand-ins are written into the world by ``standin.feed``, never into this
file). The asks are the plan's (``lab-session/MEGABASE-PLAN.md``), the inputs worked out with the
toolkit's ratio calculator ``fkcore.plan.plan`` (assembling machine 3 and electric furnace,
productivity module 2 in every crafter that takes it, as ``pucells.fk``'s kinds), never measured
figures. Not run by the tests.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.dirname(HERE)
REPO = os.path.dirname(CORPUS)
sys.path.insert(0, REPO)
LAB = os.path.normpath(os.path.join(REPO, "..", "..", "..", "..", "lab-session", "fk-run", "lab"))
if not os.path.isdir(LAB):
    LAB = r"C:\Users\Admin\zybo\factorio-design\lab-session\fk-run\lab"

from fkcore import plan as planmod  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()
#: the plan's target: 1000 SPM of each colour (MEGABASE-PLAN.md, top), written there as 16.7/s
#: (its rounding); the lead's ruling 12-07: 1000/60 exactly
SCI = 1000 / 60
PLAN_KW = dict(asm="assembling-machine-3", furnace="electric-furnace",
               modules="productivity-module-2")

#: entry -> (lab dir, product, the bay's or chain's product rate /s, why, raw items (hub or fluid
#: inputs), chains in it, {output port: share of the product}, {input port: (item, share of the
#: plan's raw item, or None: the plan does not split it)})
CHAIN_IN = {"cu": "copper-ore", "fe": "iron-ore", "coal": "coal", "stone": "stone"}


def _ores(chain_ports, chains):
    """Ore ports: s{j}n feeds chain 1, s{j}s chain 2 (the slot contract); each is half the
    bay's need of its ore, or None where two ports of one ore feed one chain."""
    out = {}
    for port, item, both in chain_ports:
        out[port] = (item, None if both else 1.0 / chains)
    return out


def _split(ores):
    """The two copper columns of a PU or LDS chain: s1 feeds the chain's cu_in, s2 its cu_in2;
    each port's share of the chain's copper is the nominal need of the furnaces it feeds."""
    ores = dict(ores)
    for port, (c, cp) in {"s1n": ("c1", "cu_in"), "s1s": ("c2", "cu_in"),
                          "s2n": ("c1", "cu_in2"), "s2s": ("c2", "cu_in2")}.items():
        ores[port] = ("copper-ore", ("split", c, cp, ("cu_in", "cu_in2")))
    return ores


def bay(lab, product, rate, why, raw, outs, ores, hub):
    ins = dict(ores)
    for port, item in hub.items():
        ins[port] = (item, 1.0)
    return {"lab": lab, "product": product, "rate": rate, "why": why, "raw": raw, "outs": outs,
            "ins": ins}


def chain(lab, product, rate, why, raw, outs, ins):
    return {"lab": lab, "product": product, "rate": rate, "why": why, "raw": raw, "outs": outs,
            "ins": {p: (i, s) for p, (i, s) in ins.items()}}


SCI_WHY = ("MEGABASE-PLAN.md: 1000 SPM of each colour, 1000/60 = {sci:.4f}/s (the plan writes "
           "16.7), over {n} {colour} bay(s): "
           "{bay:g}/s a bay, {chain:g}/s on each of its two chain belts (out_a, out_b){extra}")


def sci(colour, n, extra=""):
    b = round(SCI / n, 4)
    return b, SCI_WHY.format(sci=SCI, n=n, colour=colour, bay=b, chain=round(b / 2, 4), extra=extra)


def two(a, b):
    return {"out_a": 0.5, "out_b": 0.5}


SPECS = {}
_r, _w = sci("RED", 1, "; section 3 writes the chain's target as 8.3 (8.3333 rounded)")
SPECS["bay-redbay"] = bay("bay_redbay", "automation-science-pack", _r, _w, (), two(0, 0),
                          _ores([("s0n", "copper-ore", 0), ("s0s", "copper-ore", 0),
                                 ("s1n", "iron-ore", 0), ("s1s", "iron-ore", 0)], 2), {})
_r, _w = sci("GREEN", 1, "; section 3 measured 4.4 then 5.4/s a chain before its fixes, no "
             "target written: the table's rule")
SPECS["bay-grnbay"] = bay("bay_grnbay", "logistic-science-pack", _r, _w, (), two(0, 0),
                          _ores([("s0n", "copper-ore", 0), ("s0s", "copper-ore", 0),
                                 ("s1n", "iron-ore", 0), ("s1s", "iron-ore", 0)], 2), {})
_r, _w = sci("BLUE", 2, "; section 3 writes the chain's target as 4.2 (4.1667 rounded)")
SPECS["bay-blubay"] = bay("bay_blubay", "chemical-science-pack", _r, _w,
                          ("sulfur", "petroleum-gas"), two(0, 0),
                          _ores([("s0n", "coal", 0), ("s0s", "coal", 0), ("s1n", "copper-ore", 0),
                                 ("s1s", "copper-ore", 0), ("s2n", "iron-ore", 0),
                                 ("s2s", "iron-ore", 0)], 2),
                          {"f_gas_in": "petroleum-gas", "h_sulfur": "sulfur"})
_r, _w = sci("PURPLE", 4, "; section 3 has no pack target for a purple chain")
SPECS["bay-purbay"] = bay("bay_purbay", "production-science-pack", _r, _w,
                          ("electric-furnace", "productivity-module"), two(0, 0),
                          _ores([("s0n", "iron-ore", 0), ("s0s", "iron-ore", 0),
                                 ("s1n", "stone", 0), ("s1s", "stone", 0)], 2),
                          {"h_electric_furnace": "electric-furnace",
                           "h_productivity_module": "productivity-module"})
_r, _w = sci("YELLOW", 1, "; section 3 writes the chain's target as 8.3 (8.3333 rounded)")
SPECS["bay-yelbay"] = bay("bay_yelbay", "utility-science-pack", _r, _w,
                          ("low-density-structure", "processing-unit", "flying-robot-frame"),
                          two(0, 0), {},
                          {"h_low_density_structure": "low-density-structure",
                           "h_processing_unit": "processing-unit",
                           "b_rf_in": "flying-robot-frame"})
TABLE = "MEGABASE-PLAN.md section 1's table: {label} {r}/s a bay (to the hub){extra}"
SPECS["bay-pubay"] = bay("bay_pubay", "processing-unit", 4.5,
                         TABLE.format(label="PU", r=4.5, extra="; measured 4.8/s (section 1)"),
                         ("sulfuric-acid", "petroleum-gas"), {"out": 1.0},
                         _split(_ores([("s0n", "coal", 0), ("s0s", "coal", 0),
                                       ("s3n", "iron-ore", 0), ("s3s", "iron-ore", 0)], 2)),
                         {"f_acid_in": "sulfuric-acid", "f_gas_in": "petroleum-gas"})
SPECS["bay-ldsbay"] = bay("bay_ldsbay", "low-density-structure", 3.4,
                          TABLE.format(label="LDS", r=3.4, extra=(
                              "; the built bay measured 3.7/s against the 6.7/s the plan first "
                              "wanted, and the plan was changed to four bays at 3.4/s (section 1)")),
                          ("petroleum-gas",), {"out": 1.0},
                          _split(_ores([("s0n", "coal", 0), ("s0s", "coal", 0),
                                        ("s3n", "iron-ore", 0), ("s3s", "iron-ore", 0)], 2)),
                          {"f_gas_in": "petroleum-gas"})
SPECS["bay-rfbay"] = bay("bay_rfbay", "flying-robot-frame", 4.5,
                         TABLE.format(label="RF", r=4.5, extra=(
                             "; a belt bay since 11-07 (section 2): out_a and out_b, a chain "
                             "each, 2.25/s")),
                         ("sulfuric-acid", "lubricant"), two(0, 0),
                         _ores([("s0n", "copper-ore", 0), ("s0s", "copper-ore", 0),
                                ("s1n", "iron-ore", 0), ("s1s", "iron-ore", 0)], 2),
                         {"f_acid_in": "sulfuric-acid", "f_lube_in": "lubricant"})
SPECS["bay-pmbay"] = bay("bay_pmbay", "productivity-module", 2.2,
                         TABLE.format(label="PM", r=2.2, extra=""), ("petroleum-gas",),
                         {"out": 1.0},
                         _ores([("s0n", "coal", 0), ("s0s", "coal", 0), ("s1n", "copper-ore", 0),
                                ("s1s", "copper-ore", 0), ("s2n", "iron-ore", 0),
                                ("s2s", "iron-ore", 0)], 2),
                         {"f_gas_in": "petroleum-gas"})
SPECS["bay-efbay"] = bay("bay_efbay", "electric-furnace", 2.2,
                         TABLE.format(label="EF", r=2.2, extra=""), ("petroleum-gas",),
                         {"out": 1.0},
                         _ores([("s0n", "coal", 0), ("s0s", "coal", 0), ("s1n", "copper-ore", 0),
                                ("s1s", "copper-ore", 0), ("s2n", "iron-ore", 0),
                                ("s2s", "iron-ore", 0), ("s3n", "stone", 0),
                                ("s3s", "stone", 0)], 2),
                         {"f_gas_in": "petroleum-gas"})

# chains: one half of their bay (every bay above is two chains of one kind)
CH = "half of {bay}'s {r:g}/s: {why}"


def _chain_from(bayname, lab, outs, ins):
    b = SPECS[bayname]
    r = round(b["rate"] / 2, 4)
    return chain(lab, b["product"], r, CH.format(bay=bayname, r=b["rate"], why=b["why"]),
                 b["raw"], outs, ins)


SPECS["chain-redchain"] = _chain_from("bay-redbay", "redchain", {"red": 1.0},
                                      {"fe_in": ("iron-ore", 1.0), "cu_in": ("copper-ore", 1.0)})
SPECS["chain-grnchain"] = _chain_from("bay-grnbay", "grnchain", {"grn": 1.0},
                                      {"fe_in": ("iron-ore", 1.0), "cu_in": ("copper-ore", 1.0)})
SPECS["chain-bluchain"] = _chain_from("bay-blubay", "bluchain", {"blu": 1.0},
                                      {"fe_in": ("iron-ore", 1.0), "cu_in": ("copper-ore", 1.0),
                                       "coal_in": ("coal", 1.0), "gas_in": ("petroleum-gas", 1.0),
                                       "sulfur_in": ("sulfur", 1.0)})
SPECS["chain-purchain"] = _chain_from("bay-purbay", "purchain", {"pur": 1.0},
                                      {"fe_in": ("iron-ore", 1.0), "stone_in": ("stone", 1.0),
                                       "electric_furnace_in": ("electric-furnace", 1.0),
                                       "productivity_module_in": ("productivity-module", 1.0)})
SPECS["chain-yelchain"] = _chain_from("bay-yelbay", "yelchain", {"yel": 1.0},
                                      {"low_density_structure_in": ("low-density-structure", 1.0),
                                       "processing_unit_in": ("processing-unit", 1.0),
                                       "rf_in": ("flying-robot-frame", 1.0)})
SPECS["chain-puchain"] = _chain_from("bay-pubay", "puchain", {"chips": 1.0},
                                     {"fe_in": ("iron-ore", 1.0), "cu_in": ("copper-ore", 1.0),
                                      "coal_in": ("coal", 1.0), "gas_in": ("petroleum-gas", 1.0),
                                      "acid_in": ("sulfuric-acid", 1.0)})
SPECS["chain-rfchain"] = _chain_from("bay-rfbay", "rfchain", {"frames": 1.0},
                                     {"cu_in": ("copper-ore", 1.0), "fe_in": ("iron-ore", 1.0),
                                      "lube_in": ("lubricant", 1.0),
                                      "acid_in": ("sulfuric-acid", 1.0)})
SPECS["chain-pmchain"] = _chain_from("bay-pmbay", "pmchain", {"pm": 1.0},
                                     {"cu_in": ("copper-ore", 1.0), "fe_in": ("iron-ore", 1.0),
                                      "gas_in": ("petroleum-gas", 1.0), "coal_in": ("coal", 1.0)})


def _nominal(flat, chain, port, item):
    """Items/s of ``item`` the machines fed by the chain's ``port`` need at full speed (A2): the
    machines under every consumer of the net the port drives."""
    key = f"{chain}/{port}"
    total = 0.0
    for net in flat.nets.values():
        if not any(k == key for k, _i in net.drivers):
            continue
        for k, _i in net.consumers:
            if not k.startswith(chain + "/"):
                continue
            scope = f"{chain}/{k[len(chain) + 1:].split('/')[0]}/"      # the chain's child
            total += sum(m.needs.get(item, 0.0) for mk, m in flat.machines.items()
                         if mk.startswith(scope))
    if not total:
        raise SystemExit(f"{chain}.{port}: no {item} need found")
    return total


def _blue_row(item):
    """``item``/s one blue chain needs, from the plan's rows for its packs."""
    b = SPECS["chain-bluchain"]
    p = planmod.plan(CAT, b["product"], b["rate"], raw=b["raw"], **PLAN_KW)
    return round(p.row(item).rate, 4)


def plan_raw(product, rate, raw):
    p = planmod.plan(CAT, product, rate, raw=raw, **PLAN_KW)
    return {r.item: r.rate for r in p.rows if r.recipe is None}, p.notes


BLUE_MOD = ("one blue chain's {item} at its {r:g} packs/s (chain-bluchain): fkcore.plan's row "
            "for {item}, {need:g}/s; bluchain.fk: 'Each module output feeds one stack', two "
            "identical pack stacks, so each output port half")
_eng = _blue_row("engine-unit")
SPECS["mod-engmod"] = chain("engmod", "engine-unit", _eng,
                            BLUE_MOD.format(item="engine-unit", r=SPECS["chain-bluchain"]["rate"],
                                            need=_eng), (), {"eng_a": 0.5, "eng_b": 0.5},
                            {"fe_in": ("iron-ore", 1.0)})
_adv = _blue_row("advanced-circuit")
SPECS["mod-redmod"] = chain("redmod", "advanced-circuit", _adv,
                            BLUE_MOD.format(item="advanced-circuit",
                                            r=SPECS["chain-bluchain"]["rate"], need=_adv),
                            ("petroleum-gas",), {"r_a": 0.5, "r_b": 0.5},
                            {"cu_in": ("copper-ore", 1.0), "fe_in": ("iron-ore", 1.0),
                             "gas_in": ("petroleum-gas", 1.0), "coal_in": ("coal", 1.0)})


def closure(folder, first):
    """The .fk files and Literal files ``first`` needs, transitively."""
    seen, todo = [], [first]
    while todo:
        f = todo.pop()
        if f in seen or not os.path.exists(os.path.join(folder, f)):
            continue
        seen.append(f)
        text = open(os.path.join(folder, f), encoding="utf-8").read()
        todo += re.findall(r'from\s+"([^"]+)"', text)
        todo += re.findall(r'file\s*=\s*"?([A-Za-z0-9_.\-]+\.(?:json|txt))', text)
    return seen


def port_lines(folder, files, ports):
    """{port name: its declaration line} from the module that declares the top's ports."""
    out = {}
    for f in files:
        for line in open(os.path.join(folder, f), encoding="utf-8"):
            m = re.match(r"\s*port\s+(\w+)\s*:", line)
            if m and m.group(1) in ports and m.group(1) not in out:
                out[m.group(1)] = line.strip()
    return out


def with_rate(line, rate):
    """``port out_a : out X @(61, 39, s)`` -> ``port out_a : out X @(61, 39, s) rate=8.3333/s`` (SPEC A5: the
    language takes a port's rate after its side, ``fkcore.lang``)."""
    line = re.sub(r"\s+rate=\S+", "", line.rstrip())
    if rate is None:
        return line
    m = re.search(r"(@\S+)", line)
    if not m:
        return f"{line} rate={rate:g}/s"
    return f"{line[:m.end()]} rate={rate:g}/s{line[m.end():]}"


def write_port_rates(d, top, rates):
    """Write ``rate=`` on the top module's port lines (``top``: the module the design
    instantiates), in the entry's copy of its file: the source then carries every figure
    asks.json records (SPEC A5). -> the file changed."""
    for f in sorted(os.listdir(d)):
        if not f.endswith(".fk"):
            continue
        path = os.path.join(d, f)
        text = open(path, encoding="utf-8").read()
        m = re.search(r"^module\s+" + re.escape(top) + r"\b", text, re.M)
        if not m:
            continue
        lines = text.split("\n")
        start = text[:m.start()].count("\n")
        depth, out = 0, list(lines)
        for i in range(start, len(lines)):
            ln = lines[i]
            pm = re.match(r"(\s*)port\s+(\w+)\s*:", ln)
            if pm and depth <= 1 and pm.group(2) in rates:
                out[i] = pm.group(1) + with_rate(ln.strip(), rates[pm.group(2)])
            depth += ln.count("{") - ln.count("}")
            if depth <= 0 and i > start and "}" in ln:
                break
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(out))
        return f
    raise SystemExit(f"{d}: no file declares module {top}")


#: Rory 12-08 ("is it missing upgrades or modules maybe?" ... "otherwise lower the ask is the
#: solution I think"): the design-bound entries ask what their last machines make at full speed
#: (the rate model, modules and beacons as the source writes them; every module and beacon is in
#: the layout and active in the oracle). name -> {rate, outs (shares, or None: as the plan's),
#: beacons in reach of a last machine, last machines, machines prod2b would need for the plan's rate}.
#: mod-redmod: only r_b is short (RedPair's 2 of 5 stacks make 2.1128/s); r_a keeps the plan's 2.52
LOWERED = {
 "chain-yelchain": {
  "rate": 6.439,
  "outs": None,
  "beacons": "2..3 (mean 2.71)",
  "final": 14,
  "prod2b": 11.96
 },
 "chain-rfchain": {
  "rate": 0.96,
  "outs": None,
  "beacons": "2..3 (mean 2.67)",
  "final": 6,
  "prod2b": 9.23,
  "measured": {
   "rate": 0.85,
   "outs": None,
   "note": "frames 0.85/s of 0.96 on round 1 (rounds 1 to 3 the same)"
  }
 },
 "chain-grnchain": {
  "rate": 7.513,
  "outs": None,
  "beacons": "2..3 (mean 2.71)",
  "final": 14,
  "prod2b": 10.25
 },
 "chain-pmchain": {
  "rate": 1.019,
  "outs": None,
  "beacons": "2..3 (mean 2.60)",
  "final": 5,
  "prod2b": 3.72,
  "measured": {
   "rate": 0.75,
   "outs": None,
   "note": "pm 0.75/s of 1.019 on round 2 (rounds 2 to 4 the same)"
  }
 },
 "chain-purchain": {
  "rate": 1.785,
  "outs": None,
  "beacons": "2..3 (mean 2.50)",
  "final": 4,
  "prod2b": 2.99
 },
 "chain-bluchain": {
  "rate": 3.199,
  "outs": None,
  "beacons": "2..3 (mean 2.67)",
  "final": 12,
  "prod2b": 10.25,
  "measured": {
   "rate": 2.99,
   "outs": None,
   "note": "blu 2.99/s of 3.199 on round 3"
  }
 },
 "mod-engmod": {
  "rate": 2.834,
  "outs": {
   "eng_a": 0.5555555555555556,
   "eng_b": 0.4444444444444444
  },
  "beacons": "2..3 (mean 2.56)",
  "final": 9,
  "prod2b": 6.89,
  "measured": {
   "rate": 2.4696,
   "outs": {"eng_a": 0.4899578879170716, "eng_b": 0.5100421120829285},
   "note": "eng_a 1.21/s of 1.5744 on round 2; eng_b met there and keeps 1.2596"
  }
 },
 "mod-redmod": {
  "rate": 4.6328,
  "outs": {
   "r_a": 0.54395,
   "r_b": 0.45605
  },
  "beacons": "2..3 (mean 2.60)",
  "final": 10,
  "prod2b": 6.2
 },
 "bay-yelbay": {
  "rate": 12.879,
  "outs": None,
  "beacons": "2..3 (mean 2.71)",
  "final": 28,
  "prod2b": 23.93
 },
 "bay-rfbay": {
  "rate": 1.919,
  "outs": None,
  "beacons": "2..3 (mean 2.67)",
  "final": 12,
  "prod2b": 18.46,
  "measured": {
   "rate": 1.74,
   "outs": None,
   "note": "out_a and out_b 0.87/s each of 0.9595 on round 1 (every round the same)"
  }
 },
 "bay-grnbay": {
  "rate": 15.025,
  "outs": None,
  "beacons": "2..3 (mean 2.71)",
  "final": 28,
  "prod2b": 20.51
 },
 "bay-pmbay": {
  "rate": 2.037,
  "outs": None,
  "beacons": "2..3 (mean 2.60)",
  "final": 10,
  "prod2b": 7.45,
  "measured": {
   "rate": 1.51,
   "outs": None,
   "note": "out 1.51/s of 2.037 on round 2"
  }
 },
 "bay-purbay": {
  "rate": 3.571,
  "outs": None,
  "beacons": "2..3 (mean 2.50)",
  "final": 8,
  "prod2b": 5.98
 },
 "bay-blubay": {
  "rate": 6.397,
  "outs": None,
  "beacons": "2..3 (mean 2.67)",
  "final": 24,
  "prod2b": 20.51
 },
 "bay-efbay": {
  "rate": 0.95,
  "outs": None,
  "beacons": "1..1 (mean 1.00)",
  "final": 2,
  "prod2b": 2.48,
  "measured": {
   "rate": 0.73,
   "outs": None,
   "note": "out 0.73/s of 0.95 on round 4"
  }
 }
}


#: Rory 12-08 ("lower the asks", the lab tests too strict): the entries whose layout is the
#: toolkit's own build of a round (``corpus.py route NAME --round N --write``, the round the
#: oracle measured best), not the lab's: name -> round. This generator leaves their layout.fkp and
#: layout.meta.json alone; their asks, where still short there, are in LOWERED's ``measured``.
ROUTED = {"bay-blubay": 3, "bay-efbay": 4, "bay-pmbay": 2, "bay-purbay": 4, "bay-rfbay": 1,
          "chain-bluchain": 3, "chain-pmchain": 2, "chain-purchain": 4, "chain-rfchain": 1,
          "mod-engmod": 2}


def make(name, spec):
    lab = os.path.join(LAB, spec["lab"])
    d = os.path.join(CORPUS, name)
    os.makedirs(d, exist_ok=True)
    files = closure(lab, "lab_feed.fk")
    for f in files:
        dst = "design.fk" if f == "lab_feed.fk" else f
        shutil.copy(os.path.join(lab, f), os.path.join(d, dst))
    routed_round = ROUTED.get(name)
    if routed_round is None:
        shutil.copy(os.path.join(lab, "lab_feed.fkp"), os.path.join(d, "layout.fkp"))
    feed = open(os.path.join(lab, "lab_feed.fk"), encoding="utf-8").read()
    m_inst = re.search(r"^(\w+)\s*=\s*(\w+)\s*@", feed, re.M)
    inst, top = m_inst.group(1), m_inst.group(2)
    low = LOWERED.get(name)
    plan_rate = spec["rate"]
    if low:
        spec = dict(spec, rate=low["rate"], outs=low["outs"] or spec["outs"])
    measured = (low or {}).get("measured")
    if measured:                    # Rory 12-08: lowered again, to what the oracle measured
        spec = dict(spec, rate=measured["rate"], outs=measured["outs"] or spec["outs"])
    raws, notes = plan_raw(spec["product"], spec["rate"], spec["raw"])
    ends, rows = {}, []
    for port, share in spec["outs"].items():
        r = round(spec["rate"] * share, 4)
        ends[f"{inst}/{port}"] = {"role": "consumer", "net": "product", "item": spec["product"],
                                  "rate": r}
        rows.append((port, "consumer", spec["product"], r,
                     f"{spec['rate']:g} x {share:g}" if share != 1 else f"{spec['rate']:g}"))
    flat = None
    for port, (item, share) in spec["ins"].items():
        split = None
        if isinstance(share, tuple):
            if flat is None:
                from fkcore.elaborate import elaborate_file
                flat = elaborate_file(os.path.join(d, "design.fk"), CAT)
            _s, c, cp, both = share
            need = {x: _nominal(flat, f"{inst}/{c}", x, item) for x in both}
            split = (cp, need)
            share = 0.5 * need[cp] / sum(need.values())       # half the bay: one chain
        total = raws.get(item)
        if total is None:
            raise SystemExit(f"{name}: the plan has no raw {item} ({sorted(raws)})")
        r = None if share is None else round(total * share, 4)
        ends[f"{inst}/{port}"] = {"role": "driver", "net": item, "item": item, "rate": r,
                                  "stated": False}
        rows.append((port, "driver", item, r,
                     (f"the plan's {total:.4f}/s x 1/2 (one chain) x {split[1][split[0]]:.3f} / "
                      f"{sum(split[1].values()):.3f} (the nominal copper need of the furnaces "
                      f"{split[0]} feeds, of both copper ports': P1, a sole driver supplies its "
                      f"net's need)") if split else
                     (f"the plan's {total:.4f}/s" + ("" if share == 1 else f" x {share:g}"))
                     if share is not None else
                     f"no ask: the plan's {total:.4f}/s of {item} a {'chain' if name.startswith('chain') else 'bay'}"
                     f" is not split between this chain's two {item} ports"))
    total = round(spec["rate"], 4)
    asks = {"design": name, "source": f"lab-session/fk-run/lab/{spec['lab']} (lab_feed.fk, "
            "lab_feed.fkp, and the files they import)",
            "rates_from": f"lab-session/MEGABASE-PLAN.md: {spec['why']}; inputs by fkcore.plan.plan"
            f"({spec['product']!r}, {spec['rate']:g}, asm3, electric furnace, prod2, raw="
            f"{list(spec['raw'])})",
            "nets": {"product": {"item": spec["product"], "reach": "reach", "total": total}},
            "connections": ends}
    with open(os.path.join(d, "asks.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(asks, fh, indent=1)
        fh.write("\n")
    kept = {}
    if os.path.exists(os.path.join(d, "build.json")):          # a warm found for the entry stays
        old = json.load(open(os.path.join(d, "build.json"), encoding="utf-8"))
        kept = {k: old[k] for k in ("warm_s", "warm_note") if k in old}
    with open(os.path.join(d, "build.json"), "w", encoding="utf-8", newline="\n") as fh:
        force = json.load(open(os.path.join(lab, "out", "force.json"), encoding="utf-8"))
        json.dump({"route": {}, "force": {"hand": force["hand"], "bulk_hand": force["bulk_hand"],
                                         "research": "all", "belt_stack": 4},
                   "note": "the lab built it with lab.build.fkb (hands maximize, tier "
                   "maximize, express belts, bulk inserters) on a force with inserter capacity "
                   "researched (force: the lab's out/force.json; the oracle's force needs the "
                   "same hand sizes); the effort is the round's (corpus/ROUNDS.json)", **kept},
                  fh, indent=1)
        fh.write("\n")
    import datetime
    stamp = datetime.date.fromtimestamp(os.path.getmtime(os.path.join(lab, "lab_feed.fkp")))
    with open(os.path.join(d, "layout.meta.json" if routed_round is None else os.devnull), "w",
              encoding="utf-8", newline="\n") as fh:
        json.dump({"laid_by": f"fk lab on lab-session/fk-run (lab/{spec['lab']}/lab_feed.fkp), "
                   "toolkit 3.x of its day, lab.build.fkb", "laid": stamp.isoformat(),
                   "hands": [force["hand"], force["bulk_hand"]], "belt_stack": 4,
                   "research": "all (the lab force had everything researched; out/force.json "
                   "gives the hand sizes; belt stacking on, though no layout here has a stack "
                   "inserter)",
                   "modules": "as the source writes them (prod2 in crafters, speed2 beacons)"},
                  fh, indent=1)
        fh.write("\n")
    port_rates = {port: r for port, _role, _item, r, _w in rows}
    patched = write_port_rates(d, top, port_rates)
    decl = port_lines(d, [patched], set(port_rates))
    readme = [f"# {name}", "",
              f"A megabase {name.split('-')[0]} from lab-session, "
              f"copied as the lab built it: `lab-session/fk-run/lab/{spec['lab']}/`. "
              f"`design.fk` is that folder's `lab_feed.fk` (`{inst}` alone at (4, 4)); the "
              f"other `.fk` and Literal files are the ones it imports, as they were in the lab "
              f"folder (the lab's copy, not `fk-run/game`'s, which may have moved on). "
              f"`layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; "
              f"the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) "
              f"were written into the world by `standin.feed` and are not in it, so the "
              f"oracle's own feed stands on free tiles.", "",
              "## Rates", "",
              f"Product: {spec['product']}, {spec['rate']:g}/s. " + (
                  f"**Lowered from the plan's {plan_rate:g}/s (Rory 12-08).** The plan's figure: "
                  f"{spec['why']}. This design's {low['final']} last machines make "
                  f"{low['rate']:g}/s at full speed: each holds every module the source writes "
                  f"(productivity module 2 in every slot that takes it) and has {low['beacons']} "
                  f"beacons of two speed module 2 in reach, where the plan's setup (mega_calc "
                  f"prod2b) counts 8 beacons a machine; at prod2b the plan's rate would take "
                  f"{low['prod2b']} of these machines. The oracle shows every module and beacon "
                  f"in place. So the ask is what the design makes at full speed, and the inputs "
                  f"follow from it." + (
                      f" **Lowered again (Rory 12-08, the lab tests too strict) to what the oracle "
                      f"measured** on round {routed_round} of `corpus/ROUNDS.json`: "
                      f"{measured['note']}; the ask is {spec['rate']:g}/s." if measured else "")
                  if low else
                  f"{spec['why']}."), "",
              *([f"**Layout:** the toolkit's own build of round {routed_round} "
                 "(`corpus.py route --round N --write`, `layout.meta.json`), the round the "
                 "oracle measured best; the lab's layout is no longer the entry's.", ""]
                if routed_round is not None else []),
              "Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan("
              f"{spec['product']!r}, {spec['rate']:g}/s)` with assembling machine 3, electric "
              "furnaces and productivity module 2 in every crafter that takes it (the kinds in "
              f"`pucells.fk`), raw: {', '.join(spec['raw']) or 'ores only'}. Raw inputs:", ""]
    for item, r in sorted(raws.items()):
        readme.append(f"- {item}: {r:.4f}/s")
    if notes:
        readme += [""] + [f"- plan note: {n}" for n in notes]
    readme += ["", "| End | Role | Item | Ask /s | From |", "|---|---|---|---|---|"]
    for port, role, item, r, why in rows:
        readme.append(f"| {inst}/{port} | {role} | {item} | {'no ask' if r is None else f'{r:g}'}"
                      f" | {why} |")
    readme += ["", f"Every figure is written in the source (SPEC A5, since main `9828793`): "
               f"`rate=` on the port lines of `{top}` in this entry's copy of `{patched}`, so "
               "`steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):", "",
               "```"]
    for port, role, item, r, _w in rows:
        if port in decl:
            readme.append(decl[port])
    readme += ["```", "",
               f"The lab's force had hand size {force['hand']} and bulk hand size "
               f"{force['bulk_hand']} (`out/force.json`, inserter capacity research); "
               "`build.json` records it, the offline judge uses it, and the oracle's force needs "
               "it too.", "",
               "Driver ends are free supply in the oracle (O2); their figures are what the routes "
               "inside must carry, and only the consumer ends are admitted on (C2).", "",
               "## Status", "", "See `docs/notes-corpus.md` (the bay triage): elaboration on main, "
               "the offline judge's figure on this layout, and the route step's figure.", ""]
    tail = ""
    old_readme = os.path.join(d, "README.md")
    if os.path.exists(old_readme):                # sections written later by hand stay
        text = open(old_readme, encoding="utf-8").read()
        if "\n## What the design can make" in text:
            tail = text[text.index("\n## What the design can make"):]
    with open(old_readme, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(readme) + tail)
    print(f"wrote {d} ({len(files)} source files)")


if __name__ == "__main__":
    for name in sys.argv[1:] or SPECS:
        make(name, SPECS[name])
