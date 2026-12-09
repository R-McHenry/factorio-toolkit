"""exp10's plan, dreamt, and the variants the advice compares.

    python games/dream-exp10/variants.py                 # the ladder and the side steps
    python games/dream-exp10/variants.py base --seeds 30 --why

exp10.template holds the plan with {knobs}; BASE is exp10 as it stood on 2026-12-09 (stages.py
22:03, SIZING.md's "20 labs + 2 blue units"). It writes exp10.dream (the base) beside it.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from fkcore.dream import Script, report, clock   # noqa: E402

RESEARCH = ("automation electric-mining-drill logistics fast-inserter steel-processing "
            "logistic-science-pack electric-energy-distribution-1")
REST = ("automation-2 engine fluid-handling oil-gathering plastics advanced-circuit "
        "sulfur-processing chemical-science-pack battery advanced-oil-processing lubricant "
        "electric-engine robotics")
ROBOT, BELT = "  # coal by robot, from storage", "  belt coal from coal"

EARLY = "paste stone_m\npaste coal_e\npaste fe1\npaste red\npaste cu1"
RED_FIRST = "paste red\npaste fe1\npaste coal_e\npaste stone_m\npaste cu1"
EED_FIRST = ("automation steel-processing logistic-science-pack electric-energy-distribution-1 "
             "electric-mining-drill logistics fast-inserter")

RETIRE = ("when built fe1 and built mall\ntakeup sm\ntakeup boot2\ntakeup boot_asm")

BASE = dict(early_pastes=EARLY, free_poles=16, burn_coal=ROBOT,
            coal_b_out="  # its coal goes by robot", circ_n=1, cable_n=1, red_n=10, green_n=12,
            labs_n=20, blue_n=8, asm_cap=6, research_rest=RESEARCH + " " + REST, retire=RETIRE,
            fe1_coal="  belt coal from coal", fe2_coal="  belt coal")

ON_PATH = ("steel-processing logistic-science-pack electric-energy-distribution-1 "
           "electric-mining-drill oil-gathering plastics advanced-circuit sulfur-processing "
           "engine automation-2 chemical-science-pack battery advanced-oil-processing lubricant "
           "electric-engine robotics")

# the ladder: each step keeps the ones before it
FE1_FIRST = "paste fe1\npaste red\npaste coal_e\npaste stone_m\npaste cu1"
BURNERS_OUT = RETIRE + "\nwhen built cu1\ntakeup fe_burn\ntakeup cu_burn\ntakeup coal_b"

# the ladder: each step keeps the ones before it
LADDER = [
    ("base", {}),
    ("poles-40", dict(free_poles=40)),
    ("eed1-first", dict(research_rest=EED_FIRST + " " + REST)),
    ("fe1-first", dict(early_pastes=FE1_FIRST)),
    ("retire-burners", dict(retire=BURNERS_OUT)),
    ("circuits-x3", dict(circ_n=2, cable_n=3)),
    ("lean-research", dict(research_rest="automation " + ON_PATH)),
]

# one change at a time, from the top of the ladder
SIDE = {
    "red-first": dict(early_pastes=RED_FIRST),
    "exp10-order": dict(early_pastes=EARLY),
    "poles-16": dict(free_poles=16),
    "poles-30": dict(free_poles=30),
    "poles-60": dict(free_poles=60),
    "labs-11": dict(labs_n=11),
    "labs-30": dict(labs_n=30),
    "blue-x2": dict(blue_n=16),
    "packs-x1.5": dict(red_n=15, green_n=18, labs_n=30),
    "asm-cap-12": dict(asm_cap=12),
    "coal-belted-early": dict(burn_coal=BELT, coal_b_out="  belt coal"),
    "fe1-coal-robot": dict(fe1_coal="  # coal by robot until fe2 lays the trunk",
                           fe2_coal="  belt coal from coal"),
}


def ladder():
    kw, out = {}, []
    for name, step in LADDER:
        kw = {**kw, **step}
        out.append((name, dict(kw)))
    top = dict(kw)
    out += [(name, {**top, **ch}) for name, ch in SIDE.items()]
    return out


def render(**kw):
    with open(os.path.join(HERE, "exp10.template"), encoding="utf-8") as fh:
        return fh.read().format(**{**BASE, **kw})


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--realism", type=float, default=1.0)
    ap.add_argument("--until", type=float, default=3.0, help="hours")
    ap.add_argument("--why", action="store_true", help="why the seeds that missed missed")
    a = ap.parse_args(argv)
    with open(os.path.join(HERE, "exp10.dream"), "w", encoding="utf-8") as fh:
        fh.write("# written by variants.py from exp10.template with BASE: edit those\n"
                 + render())
    rows = [(n, kw) for n, kw in ladder() if not a.names or n in a.names]
    print(f"{'variant':16} {'dream':>8} {'p10':>8} {'p50':>8} {'p90':>8} {'missed':>6}  "
          "logistic  EED1    chem    robotics")
    for name, kw in rows:
        sc = Script(render(**kw), base_dir=HERE)
        r = report(sc, realism=a.realism, seeds=a.seeds, until=a.until * 3600)
        at = {v: t for t, k, v in r["events"] if k == "researched"}
        rz = r["realized"]

        def c(x):
            return clock(x) if x is not None else "-"
        print(f"{name:16} {c(r['dream_time'] if r['goal_met'] else None):>8} {c(rz['p10']):>8} "
              f"{c(rz['p50']):>8} {c(rz['p90']):>8} {rz['missed_goal']:>6}  "
              + "  ".join(f"{c(at.get(t)):>7}" for t in (
                  "logistic-science-pack", "electric-energy-distribution-1",
                  "chemical-science-pack", "robotics")))
        if a.why and rz["why_missed"]:
            print("    missed:", "; ".join(f"{k} ({n})" for k, n in
                                          list(rz["why_missed"].items())[:4]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
