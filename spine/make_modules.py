"""Modules for machines that stand: out/mods_RIB.fkp is the rib's machines alone, where they stand, with modules in them. Pasted over the rib,
the game asks robots for the modules and leaves the rest. Productivity where the thing made is dear, and in the labs."""
from base import *
P = "productivity-module"
WANT = {  # rib: {recipe or machine: modules}
    "labs": {"lab": [P] * 2},
    "blue": {"chemical-science-pack": [P] * 2},
    "blues": {"processing-unit": [P] * 2},
    "purple": {"production-science-pack": [P] * 2},
    "yellow": {"low-density-structure": [P] * 2, "utility-science-pack": [P] * 2},
    "oil": {"explosives": ["speed-module"] * 3, "plastic-bar": [P] * 3},      # one plant for all the far ship's rockets
    "synth": {"coal-liquefaction": [P] * 3, "plastic-bar": [P] * 3},
    "pipes": {"pumpjack": ["speed-module"] * 2},
    "wells": {"pumpjack": ["speed-module"] * 2},              # a well sinks to a fifth of what it gave and stays there: at seventy hours crude was what held the rockets up
    "red": {"advanced-circuit": [P] * 2},
    "red2": {"advanced-circuit": [P] * 2},
    "gleba": {"yumako-processing": [P] * 4, "jellynut-processing": [P] * 4},      # fifty fruit give one seed back on the average: without them a field never grows
    "silo": {"rocket-silo": [P] * 4, "rocket-fuel": [P] * 2},
}
# a rib whose machines all work and still hold up the rest: the same machines, a grade faster. out/fast_RIB.fkp
FAST = {"yellow": {"low-density-structure": [P] * 4},
        "oil": {"land-mine": ["speed-module"] * 4, "sulfur": ["speed-module"] * 3}}      # one maker for every mine there is: the sown grounds take four thousand an hour; and the one plant their sulfur comes from
# and two plants that give way (one alone leaves its share to the others): petroleum went into plastic, sulfur had none, and the mines stood at nothing. Mines take a sixteenth of what a plastic plant does
YIELD = {"oil": {p + "/m/m": {"connect_to_logistic_network": "true", "logistic_condition": json.dumps({"comparator": ">", "constant": 100, "first_signal": {"name": "land-mine", "type": "item"}}, separators=(",", ":"))} for p in ("pl1", "pl2")}}
for head, rib, want in [("mods_", *t) for t in WANT.items()] + [("fast_", *t) for t in FAST.items()]:
    lay, n = read_layout(os.path.join(OUT, rib + ".fkp")), 0
    keep = {}
    for k, e in lay.entities.items():
        a = dict(e.attrs)
        mods = want.get(e.name) or want.get(a.get("recipe"))
        if head == "fast_" and k in YIELD.get(rib, {}):
            mods = WANT[rib][a["recipe"]]
        if mods and not k.startswith("+stands"):
            keep[k] = mods
    lay = lay.with_entities(remove=[k for k in lay.entities if k not in keep])
    out = []
    for k, e in lay.entities.items():
        if head == "fast_" and e.name.startswith("assembling"):
            e = dataclasses.replace(e, name="assembling-machine-3")
        a = dict(e.attrs) | {"items": json.dumps(CAT.module_requests(e.name, keep[k]), separators=(",", ":"))} | (YIELD.get(rib, {}).get(k, {}) if head == "fast_" else {})
        out.append(dataclasses.replace(e, attrs=a if isinstance(e.attrs, dict) else type(e.attrs)(a.items())))
        n += len(keep[k])
    lay = dataclasses.replace(lay.with_entities(remove=list(keep), add=out), wires=())
    write_layout(lay, os.path.join(OUT, head + rib + ".fkp"))
    print(head + rib, len(keep), "machines", n, "modules")
