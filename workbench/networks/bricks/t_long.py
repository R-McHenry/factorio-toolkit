"""Does any train stand still for good? Long runs: python3.12 t_long.py minutes design:trains[:seed] ... Rows go to long.jsonl."""
import sys, json, bench, designs
from rings import rings
if __name__ == '__main__':
    mins = float(sys.argv[1]); rows = []; tick = 1 if '--each' in sys.argv else 2      # --each: sampled every second, so a run begins just as in final.py
    for a in [a for a in sys.argv[2:] if a[0] != '-']: n, t, *s = a.split(':'); S, T, _ = designs.get(n); rows.append((n, (S, T, int(t), int(s[0]) if s else 21)))
    R = bench.run([r for _, r in rows], minutes=mins, every=tick, quiet=True)
    for (n, _), r in zip(rows, R):
        print(f"{n:16} {r['trains']} trains, {mins:g} min: {r['trips']} a minute, longest trip {r['longest']} s, stuck {r['stuck']}", flush=True); open('long.jsonl', 'a').write(json.dumps(dict(design=n, minutes=mins, every=tick, **r)) + '\n')
