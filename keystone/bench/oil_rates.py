"""The bench only: rates between successive lines of the same block in oil_count.lua output (stdin)."""
import sys
last = {}
for line in sys.stdin:
    w = line.split()
    if len(w) < 2 or not w[1].startswith("tick="): 
        print(line.rstrip()); continue
    d = dict(p.split("=") for p in w[1:]); name = w[0]; label = ""
    if name in last:
        a = last[name]; dt = (int(d["tick"]) - int(a["tick"])) / 60
        r = lambda k: (int(d.get("made." + k, 0)) - int(a.get("made." + k, 0))) / dt
        h = lambda k: (int(d.get("held." + k, 0)) - int(a.get("held." + k, 0))) / dt
        ref, hc, lc, pl = r("advanced-oil-processing"), r("heavy-oil-cracking"), r("light-oil-cracking"), r("plastic-bar")
        if ref or hc or lc or any(k.startswith("held.heavy") for k in d):
            print(f"{name} {dt:.0f}s crude {100*ref:.1f}/s | out: gas {55*ref+20*lc-h('petroleum-gas')-20*pl:.1f} light {45*ref+30*hc-30*lc-h('light-oil'):.1f} heavy {25*ref-40*hc-h('heavy-oil'):.1f}"
                  f" | crack heavy {40*hc:.1f} light {30*lc:.1f}", end="")
        if pl: print(f"{' | ' if ref else name + f' {dt:.0f}s '}plastic {120*pl:.0f}/min", end="")
        print(" | held " + " ".join(f"{k[5:].split('-')[0]}={v}" for k, v in d.items() if k.startswith("held.")) + f" | kW {d.get('kW')}")
        print("     " + " ".join(f"{k[3:]}={v}" for k, v in sorted(d.items()) if k.startswith("st.")))
    last[name] = d
