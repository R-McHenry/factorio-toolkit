"""Land mines and nothing else: how many rows, how close. mines.py wave STAGE ... | siege STAGE ..."""
import sys
from bench import *
from designs import design, row
from siege import siege

def field(rows, pitch=2, deep=2, w=64):
    """``rows`` of mines ``deep`` tiles apart, one every ``pitch`` tiles, each row shifted half a pitch."""
    return f"{rows} rows, 1 in {pitch}, {deep} apart", [e for r in range(rows) for e in row("land-mine", -1 - deep * r, w, pitch, (r % 2) * (pitch // 2))]

D = [field(r) for r in (2, 4, 8, 12, 16, 24)] + [field(4, 1), field(8, 1), field(8, 4), field(16, 4), field(8, 2, 4), field(12, 3, 3), field(6, 4, 6), field(12, 4, 4)]

def price(d): return len(d[1]) * 1.5 / 64

if __name__ == "__main__":
    for st in sys.argv[2:]:
        t = time.time()
        if sys.argv[1] == "wave":
            rows = ladder(D, st, sizes=(20, 50, 100, 200, 400, 800), name="mines")
            print(st, f"{time.time() - t:.0f} s"); sizes = sorted({r["n"] for r in rows})
            print(f"{'':28}raw a tile" + "".join(f"{n:>12}" for n in sizes))
            for d in D:
                line = f"{d[0]:28}{price(d):10.1f}"
                for n in sizes:
                    g = [r for r in rows if r["name"] == d[0] and r["n"] == n]
                    h = [r for r in g if r["held"]]
                    line += f"{'-' if not g else f'{len(h)}/{len(g)}' + (f' {sum(r['lost'].get('land-mine', 0) for r in h) / len(h):.0f}m' if h else ''):>12}"
                print(line, flush=True)
        else:
            size = {"black": 200, "blue": 200, "yellow": 100}[st]
            J = [(d, st, size, 10, 60, s, 60, *wait) for d in (field(8), field(16), field(24)) for wait in ((), (0,)) for s in (1, 2)]
            with ProcessPoolExecutor(4) as ex:
                for q in ex.map(siege, J):
                    save([q], "mines_siege"); w = q["waves"][-1]
                    print(f"{st:7}{q['name']:26}{size} {'home till dead' if q['calm'] is not None else 'fly at once':15} seed {q['seed']}: stood {q['stood']}/10 mines short {w['gone'].get('land-mine', 0)} used {dict(w['used'] or {}).get('land-mine')} robots left {w['robots']}", flush=True)
