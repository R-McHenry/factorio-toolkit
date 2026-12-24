"""What a watt costs from the sun at each stage: a panel (42 kW day and night) with 0.84 of an accumulator."""
import json; from cost import *
o = {}
for n in ('early', 'middle', 'unlock', 'late'):
    s = Stage(n, *STAGES[n]); p = json.load(open(f'prices-{n}.json')); s.price = {**{(m, s.mq): p.get(f'{m}|{s.mq}', 50.) for m in s.machines}, **{x: p.get('|'.join(x), 200.) for x in (s.Q, s.P)}}; s.reprice(); o[n] = [s.one('solar-panel', 'normal')[0], s.one('accumulator', 'normal')[0]]; o[n].append((o[n][0] + .84 * o[n][1]) / 42e3); print(n, o[n], 'raw a watt; over 10 h', o[n][2] / 36000 * 1e6, 'raw a MJ')
json.dump(o, open('sun.json', 'w'))
