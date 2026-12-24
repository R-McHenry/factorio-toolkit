"""watch.py HOURS_MAIN : ends when the main play passes that hour, or loses 80 pieces in an hour, mines and robots not counted, or power falls under (float(sys.argv[2]) if len(sys.argv)>2 else 0.93), or either play stops; prints a line for each"""
import json,sys,time,os,subprocess
goal=float(sys.argv[1]); M="C:/fk/.game/spine/plays/spine.jsonl"; B="C:/fk/.game/spine-survey/plays/.ahead.jsonl"
def last(f,n=400000):
    with open(f,"rb") as h:
        h.seek(0,2); s=h.tell(); h.seek(max(0,s-n)); rows=h.read().decode("utf8","ignore").splitlines()
    out=[]
    for l in rows[1:]:
        try: r=json.loads(l)
        except Exception: continue
        if r.get("power") is not None and "tick" in r: out.append(r)
    return out
def lost(r): return sum(v for k,v in (r.get("alerts") or {}).get("lost",{}).items() if k not in ("land-mine","construction-robot"))
r=last(M); base=lost(r[-1]) if r else 0; t0={M:(0,time.time()),B:(0,time.time())}; why=""
ref0=(subprocess.run([sys.executable,"C:/fk/spine/lab/refused.py"],capture_output=True,text=True).stdout.strip().splitlines() or [""])[-1]
start=time.time(); base_h=None; idle=None; spid=((r[-1].get('alerts') or {}).get('lost',{}).get('spidertron',0)) if r else 0
while not why and time.time()-start<3300:
    time.sleep(25)
    try:
        out=subprocess.run([sys.executable,"C:/fk/spine/lab/refused.py"],capture_output=True,text=True).stdout.strip().splitlines()
        if out and not out[-1].startswith("0 ") and out[-1]!=ref0: why="refused: "+" ".join(out[-3:])[:300]
    except Exception: pass
    for f in (M,B):
        try: r=last(f)
        except Exception: continue
        if not r: continue
        t=r[-1]["tick"]
        if t!=t0[f][0]: t0[f]=(t,time.time())
        elif time.time()-t0[f][1]>420: why=f"{f[-14:]} stands still at {t/216000:.2f} h"
        if f==M:
            h=t/216000; met=(r[-1]["power"].get("0") or {}).get("met",1)
            if h>=goal: why=f"main at {h:.2f} h"
            if base_h is None or h-base_h>1: base,base_h=lost(r[-1]),h      # by the hour
            if lost(r[-1])-base>80: why=f"main lost {lost(r[-1])-base} pieces by {h:.2f} h: "+json.dumps(r[-1]["alerts"]["lost"])[:300]
            al=r[-1].get("alerts") or {}
            if al.get("lost",{}).get("spidertron",0)>spid: why=f"main lost its spider by {h:.2f} h"
            idle=(idle or h) if "no-research" in al and not (r[-1].get("research") or [None])[0] else None
            if idle and h-idle>0.7: why=f"main has researched nothing since {idle:.2f} h"
            if met<(float(sys.argv[2]) if len(sys.argv)>2 else 0.93) and h>1: why=f"main's power met {met:.2f} at {h:.2f} h"
print(why or "an hour gone")
for f in (M,B):
    r=last(f)
    if r: print(f[-14:], round(r[-1]["tick"]/216000,2), "h, lost", lost(r[-1]), "research", json.dumps(r[-1].get("research"))[:120])
