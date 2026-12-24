import json, re, sys
from book import BOOK
D = {'': (0, -1), 'N': (0, -1), 'E': (1, 0), 'S': (0, 1), 'W': (-1, 0)}
def loose(ents, m):
    """Hands that move things from belt to belt: neither end on a machine."""
    r = BOOK[m['recipe']]; C = set()
    for x, y in re.findall(r'^  m\d+ = K_\w+ @\((-?\d+), (-?\d+)\)', m['text'], re.M): C |= {(int(x) - r.w // 2 + a, int(y) - r.h // 2 + b) for a in range(r.w) for b in range(r.h)}
    out = []
    for l in ents:
        q = re.match(r'(\S*inserter\S*) (-?\d+),(-?\d+) ?([NESW]?)\b', l)
        if q:
            k = 2 if 'long' in q[1] else 1; x, y = int(q[2]), int(q[3]); dx, dy = D[q[4]]
            if not {(x + k * dx, y + k * dy), (x - k * dx, y - k * dy)} & C: out.append(l)
    return out
if __name__ == '__main__':
    for f in sys.argv[1:]:
        for k, m in json.load(open(f)).items():
            if m['recipe']:
                b = loose(open(f'baked/{k}.ent').read().splitlines(), m)
                if b: print(f, k, b)
