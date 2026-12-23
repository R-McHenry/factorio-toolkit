"""Every state one move away from a dead state, laid in the game, the fatal train let go first. How many lock up?
  python3.12 t_near.py 4 apart|shared [arm ...] [--sample N]     3 minutes of game for each copy, 96 copies at a time"""
import sys, random, collections, time, json
import rules, game, near, wire
a = sys.argv[1:]; k = None
if '--sample' in a: i = a.index('--sample'); k = int(a[i+1]); del a[i:i+2]
n, apart = int(a[0]), a[1] == 'apart'; arms = a[2:] or ['none', 'guard', 'half', 'late']
R = rules.Rules(n); G, T = rules.G, rules.G.T; K = list(enumerate(near.killers(R))); print(f'{n} trains, stations {"named apart" if apart else "called A and B"}: {len(K)} (state, fatal move) pairs' + (f', {k} drawn at random' if k else ', all of them'))
if k: K = random.Random(12).sample(K, k)
OUT = open(f'/tmp/claude-0/s/776719653131/scratchpad/guard/near{n}{a[1]}.jsonl', 'a')
t0 = time.time(); jobs = [(arm, i, s, f) for i, (s, f) in K for arm in arms]; res = collections.defaultdict(list)
for q in range(0, len(jobs), 96):
    game.clear(); batch = jobs[q:q+96]; orders = {}; asked = {}
    for w in range(0, len(batch), 12):
        with game.batch():
            for arm, i, s, f in batch[w:w+12]: orders[arm, i] = near.put(T, G, f'{arm}#{i}', s, f, arm, i, apart)
    game.play(5)
    with game.batch():
        for arm, i, s, f in batch: near.arm_wire(T, f'{arm}#{i}', arm)
    game.play(5)
    with game.batch() as b:
        for arm, i, s, f in batch: near.release(T, f'{arm}#{i}', orders[arm, i], arm)
    out = [x for x in b.out if x != 'ok']
    for (arm, i, s, f), x in zip(batch, out): asked[arm, i] = x
    game.play('2m'); A = wire.snap(); game.play('1m'); B = wire.snap()
    for arm, i, s, f in batch:
        x, y = A[f'{arm}#{i}'][3], B[f'{arm}#{i}'][3]; assert len(y) == n and not any(z[0] == 'no_path' for z in x + y), (arm, i, y)
        st = [j for j in near.still(x, y) if not (apart and y[j][0] == 'wait_station')]          # home for good is not locked
        lock = bool(st) if apart else len(st) == n
        res[arm].append((i, lock, len(st), asked[arm, i])); OUT.write(json.dumps([arm, i, lock, len(st), asked[arm, i], [z[0] for z in y]]) + '\n')
for arm, r in res.items():
    print(f'  {arm:6} locked up {sum(x[1] for x in r):3} of {len(r)};  every train had the model\'s booking in {sum("0" not in x[3] for x in r)}' + ('' if apart else f';  one train or more, not all, at the same spot a minute later: {sum(0 < x[2] < n for x in r)}'))
print(f'  {time.time()-t0:.0f} s')
