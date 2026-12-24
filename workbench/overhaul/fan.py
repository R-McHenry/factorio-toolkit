import json, sys
from emit import *
lib = json.load(open('green.json')); src, n, sinks = sys.argv[1], int(sys.argv[2]), sys.argv[3].split(',')
use = [src] + sinks; L = [HEAD] + texts(lib, set(use)) + ['box (0, 0) (69, 69)', f's = {src} @(4, 30)']; to = []; P = []
sm = lib[src]
for k, q in enumerate(sm['inputs']): P.append(f'port a{k}: in {q} @(0, {30 + sm["ports"][f"i{k}"][1]}, w)'); P.append(f'net a{k}n: a{k} -> s.i{k}.a')
for a in range(n):
    m = lib[sinks[a % len(sinks)]]; y = 2 + a * 13; L.append(f'c{a} = {m["name"]} @(40, {y})')
    for k, q in enumerate(m['inputs']):
        if q == sm['outputs'][0]: to.append(f'c{a}.i{k}.a')
        else: P.append(f'port x{a}_{k}: in {q} @(69, {y + 9 + k}, e)'); P.append(f'net xn{a}_{k}: x{a}_{k} -> c{a}.i{k}.a')
    for k, q in enumerate(m['outputs']): P.append(f'port y{a}_{k}: out {q} @(69, {y + k}, e)'); P.append(f'net yn{a}_{k}: c{a}.o{k}.a -> y{a}_{k}')
L += P + [f'net fan: s.o0.a -> {", ".join(to)}']; open('t/fan.fk', 'w').write('\n'.join(L) + '\n'); ok, bad = judge_file('t/fan.fk', 't/fan.fkp', 70, 70); print(src, n, 'ok' if ok else bad[:2])
