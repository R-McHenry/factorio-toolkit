import sys, math
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from fields import load, best, PACKS
# per minute, "build" (2 x known): SUPPLIES.md on-blue-belts line, steel smelted apart
P = {2: dict(fe=9450, steel=2377, cu=13986), 3: dict(fe=23928-5*2921, steel=2921, cu=17090)}
MELT_M, CAST_P, CAST_S = 93.75*60, 14.0625*60*1, 4.6875*60   # molten/min per melter
for ph, d in P.items():
    for half in (1.0, 0.5):
        fe, st, cu = d['fe']*half, d['steel']*half, d['cu']*half
        fem = fe*20/3 + st*20; cum = cu*20/3
        mf, mc = fem/5625, cum/5625
        cp, cs, cc = fe/225, st/112.5, cu/225
        ore_f, ore_c = fem/15/60, cum/15/60
        drills_f, drills_c = ore_f/2.5, ore_c/2.5
        cal = (mf+mc)*7.5
        mw = (mf+mc+cp+cs+cc)*2.5833 + (drills_f+drills_c)*0.3
        print(f"ph{ph} x{half}: plate fe {fe:.0f} st {st:.0f} cu {cu:.0f}/min | melters {mf:.1f}+{mc:.1f} casters {cp:.1f} fe, {cs:.1f} st, {cc:.1f} cu = foundries {mf+mc+cp+cs+cc:.0f} | ore {ore_f:.0f} fe {ore_c:.0f} cu /s | drills {drills_f:.0f}+{drills_c:.0f} | calcite {cal:.0f}/min {cal*60:.0f}/h | {mw:.0f} MW")
# fields under a demand
def run(names, demand, pre=0):
    fs=[]
    for name,tiles,bad,foreign in load():
        if name not in names: continue
        e,_=best(tiles,bad,foreign,"big")
        fs.append((name,[float(a) for a in tiles.values()],[g for _,g in e[5]]))
    t=0; step=0.25; given=0
    while t<400:
        rates=[]
        for name,rem,ds in fs:
            have=[sum(rem[k] for k in g) for g in ds]
            rates.append(have)
        cap=sum(2.5 for h in rates for x in h if x>1e-6)
        if cap<demand-1e-9: return t, cap, given/1e6
        f=demand/cap
        for (name,rem,ds) in fs:
            for g in ds:
                have=sum(rem[k] for k in g)
                if have<=1e-6: continue
                take=min(2.5*f*.5*3600*step, have); q=1-take/have
                for k in g: rem[k]*=q
                given+=take*2
        t+=step
    return t,cap,given/1e6
fe=["iron 542,-68"]; 
for label,names,D in [("fe 542 alone, ph2", fe, 123), ("fe 542+484, ph2", fe+["iron 484,-205"],123), ("fe all three, ph2", fe+["iron 484,-205","iron 290,-55"],123),
                      ("fe 542 alone, known", fe, 62), ("fe all three, ph3", fe+["iron 484,-205","iron 290,-55"],129),
                      ("cu west alone, ph2", ["copper -405,217"],104), ("cu both, ph2", ["copper -405,217","copper 541,-143"],104), ("cu both, ph3", ["copper -405,217","copper 541,-143"],127),("cu west alone, known",["copper -405,217"],52)]:
    t,cap,g=run(names,D)
    print(f"{label}: {D}/s holds {t:.1f} h (then drills with ore give {cap:.0f}/s), {g:.2f}M ore given by then")
