"""Waits that can never come true: `when have ITEM >= N` where every hand that lays ITEM into the robots' stock stops below N. The limits are read off a game (hands with a logistic condition ITEM < K), and off the layouts a plan
pastes before. python3.12 keystone/lab/limits.py PLAN BENCH"""
import glob, json, os, re, subprocess, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(H); plan, bench = sys.argv[1], sys.argv[2]
LUA = """local t={} for _,e in pairs(game.surfaces.nauvis.find_entities_filtered{type='inserter',force='player'}) do local c=e.get_control_behavior() local l=c and c.connect_to_logistic_network and c.logistic_condition if l and l.first_signal and l.comparator=='<' then t[#t+1]=l.first_signal.name..'='..l.constant end end rcon.print(table.concat(t,' '))"""
out = subprocess.run([sys.executable, "-m", "fk", "game", LUA, "--sim", "--folder", f".game/{bench}"], cwd=ROOT, capture_output=True, text=True).stdout; K = {}
for a in out.split():
    m = re.fullmatch(r"([\w-]+)=(\d+)", a)
    if m: K[m[1]] = max(K.get(m[1], 0), int(m[2]))
for f in glob.glob(os.path.join(H, "out", "*.fkp")):
    for l in open(f):
        for c in re.findall(r"logistic_condition='(\{.*?\})'", l):
            try: c = json.loads(c)
            except ValueError: continue
            if c.get("comparator") == "<": n = c["first_signal"]["name"]; K[n] = max(K.get(n, 0), int(c["constant"]))
bad = {}
for i, l in enumerate(open(os.path.join(H, plan)), 1):
    for n, k in re.findall(r"have ([\w-]+) >= (\d+)", l):
        if n in K and int(k) > K[n] + 4: bad.setdefault((n, int(k), K[n]), []).append(i)
for (n, k, m), ls in sorted(bad.items()): print(f"{n}: waits for {k}, hands stop at {m}: lines {ls[:8]}")
print(len(K), "limited items;", len(bad), "waits past their limit")
