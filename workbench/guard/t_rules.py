"""Every rule against every reachable state, for 4 and 5 trains. No game needed."""
import sys, time, collections
from multiprocessing import Pool
NAMES = ['none', 'ideal', 'exact', 'gate2', 'gate1', 'gateL', 'gate0', 'book1', 'book2', 'through']
def job(n):
    import rules; R = rules.Rules(n); out = [f'\n{n} trains: {len(R.S)} states, {len(R.dead)} dead, {len(R.doomed)} doomed, {len(rules.starved(R.S))} with a train that can never move']
    kinds = collections.Counter(k for s, ev in R.S.items() if s not in R.dead for t, k, m in ev if m in R.dead)
    form = all(len(rules.wanted(rules.see(s))) >= 2 and rules.see(s)[3] == (1, 1) for s in R.dead)
    out.append(f'  last move into a dead state: {dict(kinds)}; every dead state has both link tracks held: {form}')
    out.append(f'  {"rule":6} {"states":>6} {"dead":>5} {"starved":>7} | {"events held, all its states":>27} | {"from any live state: dead entered, new starved":>46} | random play 20 x 3000: trips  steps with a hold  events held  died')
    for nm in NAMES:
        S, held, tot = R.under(nm); d = sum(s in R.dead for s in S); st = len(rules.starved(S))
        E = R.everywhere(nm); into = sum(m in R.dead for s, ev in E.items() if s not in R.dead for _, _, m in ev); new = len(rules.starved(E) - R.dead)
        P = [rules.play(R, nm, k, 3000) for k in range(20)]; steps = sum(p[4] or 3000 for p in P)
        out.append(f'  {nm:6} {len(S):6} {d:5} {st:7} | {held:7} of {tot:6} {100*held/tot:6.2f}% | {into:22} {new:23} | {sum(p[0] for p in P)/20:8.0f} {100*sum(p[1] for p in P)/steps:14.2f}% {100*sum(p[2] for p in P)/sum(p[3] for p in P):11.2f}% {sum(p[4] is not None for p in P):5}/20')
    return '\n'.join(out)
if __name__ == '__main__':
    t = time.time()
    with Pool(2) as p: print('\n'.join(p.map(job, (4, 5))))
    print(f'{time.time()-t:.0f} s')
