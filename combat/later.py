"""What is left open by the first round: later.py research | turrets | robots"""
import sys
from bench import *
from designs import design
from siege import siege
f, g, l = (lambda p: ("flame", p)), (lambda p: ("gun", p)), (lambda p: ("laser", p))
FIRE, MINED = design("solid:1", 6, (f(8), g(4)), name="FireWall"), design("solid:1", 6, (f(8), g(4)), mines=4, name="MinedWall")

def behind():
    """The two walls with the research of a stage against the biters of a later one."""
    for st, evos in (("green", (0.45, 0.7)), ("black", (0.7, 0.95)), ("blue", (0.95,))):
        for evo in evos:
            rows = ladder([FIRE, MINED], st, sizes=(100, 200, 400, 800), evo=evo, name="behind")
            print(f"research {st}, evolution {evo}"); show(rows); sys.stdout.flush()

def turrets():
    """Rocket and tesla turrets and uranium rounds, at the last stage, beside the same wall with guns."""
    st = STAGES["yellow"]
    st["research"] = st["research"] + ["rocket-turret", "tesla-weapons", "uranium-ammo"]
    r, t = (lambda p: ("rocket", p)), (lambda p: ("tesla", p))
    D = [design("solid:1", 6, (r(8),)), design("solid:1", 6, (t(8),)), design("solid:1", 6, (f(8), r(16))), design("solid:1", 6, (f(8), t(16))), design("solid:1", 6, (f(8), t(8))), design("solid:1", 6, (f(8), l(4)))]
    print("yellow"); show(ladder(D, "yellow", sizes=(100, 200, 400, 800), name="turrets"))
    D = [(n + " uranium", e) for n, e in (design("solid:1", 6, (g(4),)), design("solid:1", 2, (g(2), g(2))), design("solid:1", 6, (f(8), g(4))))]
    show(ladder(D, "yellow", sizes=(100, 200, 400, 800), ammo={"gun-turret": "uranium-rounds-magazine"}, name="turrets"))

def calm():
    """The same sieges with the robots kept at home until a wave is dead and the fire on the ground is out: 0, 15 and 30 seconds."""
    jobs = [(d, st, 200, 10, 60, s, 60, wait) for d, st in ((MINED, "yellow"), (MINED, "blue"), (FIRE, "yellow")) for wait in (15, 30) for s in (1, 2)]
    with ProcessPoolExecutor(4) as ex:
        for q in ex.map(siege, jobs):
            save([q], "robots"); w = q["waves"][-1]
            print(f"{q['stage']:7}{q['name']:10} wait {q['calm']:2} s, {q['robots']:3} robots seed {q['seed']}: stood {q['stood']}/10 gone {w['gone']} used {({k: v for k, v in dict(w['used'] or {}).items() if v})} robots left {w['robots']}", flush=True)

def robots():
    jobs = [(d, st, 200, 10, n, s, 45) for st, ns in (("yellow", (24, 60, 120)), ("blue", (12, 24, 60))) for d in (FIRE, MINED) for n in ns for s in (1, 2)]
    with ProcessPoolExecutor(4) as ex:
        for q in ex.map(siege, jobs):
            save([q], "robots"); w = q["waves"][-1]
            print(f"{q['stage']:7}{q['name']:10} {q['robots']:3} robots seed {q['seed']}: stood {q['stood']}/10 gone {w['gone']} used {({k: v for k, v in dict(w['used'] or {}).items() if v})} robots left {w['robots']}", flush=True)

if __name__ == "__main__":
    for w in sys.argv[1:]: {"research": behind, "turrets": turrets, "robots": robots, "calm": calm}[w]()
