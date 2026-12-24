"""The building blocks, each stretch between signals in a colour of its own -> parts.html, parts.png"""
import subprocess, os, collections, html
import t_taps, model, geometry, draw, parts, autosignal, tree, evens
from draw import HUES
from tree import Tree
def panel(T, box, title, text, s=6.2):
    x0, y0, x1, y1 = box; G = model.Graph(T); L = {k: geometry.line(p) for k, p in T.pieces.items()}; inside = lambda x, y: x0 <= x <= x1 and y0 <= y <= y1
    see = {k for k, l in L.items() if any(inside(*q) for q in l)}; size = collections.Counter(G.block[k] for k in see); wait = {G.block[k] for k in see if T.owner[k] == 'zone'}
    hue = {b: HUES[i % len(HUES)] for i, b in enumerate(sorted((b for b in size if b not in wait), key=lambda b: (-size[b], b)))}; f = lambda x, y: f'{(x - x0) * s:.1f},{(y - y0) * s:.1f}'
    o = [f'<div class="p"><h2>{title}</h2><p>{text}</p><svg xmlns="http://www.w3.org/2000/svg" width="{(x1 - x0) * s:.0f}" height="{(y1 - y0) * s:.0f}">']
    for k in sorted(see, key=lambda k: G.block[k] not in wait): b = G.block[k]; o.append(f'<polyline points="{" ".join(f(*q) for q in L[k])}" fill="none" stroke="{"#e8c987" if b in wait else hue[b]}" stroke-width="{7 if b in wait else 4.5}"/>')
    for j, k in T.signals.items():
        x, y, _ = T.stand(j)
        if inside(x, y): c = f(x, y).split(','); o.append(f'<circle cx="{c[0]}" cy="{c[1]}" r="4.2" fill="{"#17924f" if k == "rail" else "#1b1f24"}" stroke="#fff" stroke-width="1"/>')
    for n, st in T.stops:
        if inside(*st.pos): c = f(*st.pos).split(','); o.append(f'<rect x="{float(c[0]) - 6}" y="{float(c[1]) - 6}" width="12" height="12" fill="#c0392b"/>')
    return ''.join(o) + '</svg></div>'
def fat():
    m = Tree(); e = parts.fat_tee(m); a = parts.road4(m, e['E'], 14); a = parts.change(m, a); a = parts.road4(m, a, 14); q = Tree(); e2 = parts.fat_tee(q); f = m.hang(q, e2['E'], a)
    for g in (e['N'], e['S'], f(e2['N']), f(e2['S'])): evens.arms12(m, g, 14, (13,))
    for i, j in enumerate(m.open): m.bay(j, 12, 'AB'[i % 2] + str(i))
    return autosignal.compile(m)
def cluster():
    m = Tree(); g = (0, 5, 4); evens.arms12(m, g, 14, (13, 39)); evens.arms12(m, (0, 1, 12), 14, (13, 39))
    for i, j in enumerate(m.open): m.bay(j, 12, 'AABABBAB'[i] + str(i))
    return autosignal.compile(m)
if __name__ == '__main__':
    C = cluster(); one = t_taps.place(0, 'AA', 2); six = t_taps.place(6, 'AA', 2); ab = t_taps.place(0, 'AB', 2); F = fat()
    rows = [[panel(C, (-34, -42, 112, 46), 'A cluster on one track and its waiting zone', 'Two tracks where trains wait (left), one track with four stations. Opposite A and B need the way straight across, two As do not.')],
            [panel(ab, (46, -30, 116, 36), 'A opposite B on two tracks', f'One block: {len(t_taps.apart(ab))} pairs of ways at once', 5.2), panel(one, (46, -30, 116, 36), 'Two of one kind on one spot', f'{len(t_taps.apart(one))} pairs; the two directions tie each other up', 5.2), panel(six, (46, -30, 116, 36), 'The same 6 tiles apart', f'{len(t_taps.apart(six))} pairs; the two directions run side by side', 5.2)],
            [panel(F, (-10, -26, 120, 30), 'The middle of a large tree: four tracks', 'A T whose right turns have the outer tracks to themselves, and a place to change track', 7)]]
    css = 'body{margin:0;padding:20px;background:#fff;color:#1b1f24;font:15px/1.4 sans-serif;width:max-content}.r{display:flex;gap:22px;align-items:flex-start;margin-bottom:22px}h2{font-size:17px;margin:0}p{margin:2px 0 6px}'
    open('parts.html', 'w').write(f'<meta charset="utf-8"><style>{css}</style><p>Every stretch between signals has a colour of its own; pale wide track is where a train may wait. Black dot: chain signal. Green dot: rail signal. Red: train stop.</p>' + ''.join('<div class="r">' + ''.join(r) + '</div>' for r in rows))
    import pic; pic.shoot('parts')
