"""Another road to the same figure: the plain loop (craft EM plants with quality modules, recycle all that are not good enough), rolled by dice, against the LP."""
import random, json, sys
QS = ('normal', 'uncommon', 'rare', 'epic', 'legendary')
def roll(r, i, p, top):
    if i < top and r.random() < p:
        i += 1
        while i < top and r.random() < .1: i += 1
    return i
def loop(craftq, recq, goal, top, sets, seed=1):
    """sets: normal ingredient sets fed in. A plant gives back a quarter of a set in 4 kinds of ingredient, each rolled on its own; a craft needs one quality, so the kinds are kept apart and matched."""
    r = random.Random(seed); need = {'holmium': 150, 'steel': 50, 'cpu': 50, 'concrete': 50}; got = 0; stock = {k: [n * sets, 0, 0, 0, 0] for k, n in need.items()}; plants = [0.] * 5; crafts = 0; bar = [0.] * 5
    while True:
        go = False
        for q in range(top + 1):
            n = min(stock[k][q] // need[k] for k in need)
            if n and q < goal or n and q >= goal:
                for k in need: stock[k][q] -= n * need[k]
                bar[q] += .5 * n; extra = int(bar[q]); bar[q] -= extra; crafts += n
                for _ in range(int(n + extra)): plants[roll(r, q, craftq, top)] += 1
                go = True
        got += sum(plants[goal:]); plants[goal:] = [0] * (5 - goal)
        for q in range(goal):
            while plants[q]:
                plants[q] -= 1; go = True
                for k, n in need.items():
                    for _ in range(n // 4 + (r.random() < n / 4 % 1)): stock[k][roll(r, q, recq, top)] += 1
        if not go: return got, crafts
for st, c, rq, goal, top, sets, H in (('early', .05, .04, 2, 2, 30000, 10), ('unlock', .125, .1, 2, 4, 4000, 10), ('unlock', .125, .1, 4, 4, 40000, 10), ('late', .3125, .25, 4, 4, 4000, 10)):
    d = json.load(open(f'cost-{st}-{H}.json'))['cost']; got, crafts = loop(c, rq, goal, top, sets); print(st, QS[goal], 'dice:', sets, 'sets in,', got, 'out =', round(sets / got, 1), 'normal plants\' worth of ingredients (x1.5) each; LP pays', round(d[f'electromagnetic-plant|{QS[goal]}'][0] / d['electromagnetic-plant|normal'][0] , 1), 'normal plants; the plain loop costs', round(sets / got * 1.5, 1), 'normal plants')
