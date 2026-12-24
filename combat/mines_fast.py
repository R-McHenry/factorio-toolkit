"""Bare mines when the waves come on each other's heels: ten waves, 5 or 60 seconds apart, 60 robots. -> results/mines_siege.jsonl"""
from mines import *
if __name__ == "__main__":
    J = [(field(r), st, n, 10, 60, s, rest) for st, n, rows, rests in (("blue", 200, (8, 16), (5,)), ("yellow", 100, (16, 24), (5,)), ("yellow", 200, (16, 24), (5, 60))) for r in rows for rest in rests for s in (1, 2)]
    with ProcessPoolExecutor(4) as ex:
        for q in ex.map(siege, J):
            save([q], "mines_siege"); w = q["waves"][-1]
            print(f"{q['stage']:7}{q['name']:26}{q['size']} rest {q['rest']:2} seed {q['seed']}: stood {q['stood']}/10 short {w['gone'].get('land-mine', 0)} robots left {w['robots']}", flush=True)
