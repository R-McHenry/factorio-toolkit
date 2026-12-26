"""A belt's way over ground that is mostly built: search(start cell, first directions, goal cell and direction, blocked cells, undergrounds standing, reach). A list of (cell, direction, kind), kind b for a belt, uK for an underground K cells long that comes up there. Blocked: what stands (read from a game) and what later stages lay down (their layouts in out/)."""
import heapq, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
D = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
def standing(f): return {(int(a), int(b)): c for a, b, c in (l.strip().split(",") for l in open(f))}
def later(prefixes, but=()): return set().union(*(cells(read_layout(os.path.join(OUT, f))) for f in sorted(os.listdir(OUT)) if f.endswith(".fkp") and f.startswith(prefixes) and f not in but))
def search(start, firsts, goal, blocked, ug, reach=5, box=(-60, -240, 640, 260), dear=6):
    (gx, gy), gd = goal; free = lambda c: c not in blocked and box[0] <= c[0] <= box[2] and box[1] <= c[1] <= box[3]
    dist, par, q, n = {}, {}, [], 0
    for d in firsts: s = (*start, d); dist[s] = 0; par[s] = None; heapq.heappush(q, (0, 0, n, s)); n += 1
    while q:
        _, c, _, s = heapq.heappop(q)
        if c > dist[s]: continue
        x, y, d = s; dx, dy = D[d]
        if (x, y) == (gx, gy) and d == gd: break
        nx, ny = x + dx, y + dy
        if not free((nx, ny)): continue
        new = [((nx, ny, e), c + 1 + .3 * (e != d), "b") for e in D if D[e] != (-dx, -dy)]
        axis = ("0", "8") if dx == 0 else ("4", "12")
        for k in range(2, reach + 1):
            o = (nx + k * dx, ny + k * dy)
            if free(o) and not any(ug.get((nx + j * dx, ny + j * dy), "").startswith("u") and ug[nx + j * dx, ny + j * dy][1:] in axis for j in range(1, k)): new.append(((*o, d), c + k + 1 + dear, f"u{k}"))
        for t, v, how in new:
            if v < dist.get(t, 1e9): dist[t] = v; par[t] = (s, how); n += 1; heapq.heappush(q, (v + abs(t[0] - gx) + abs(t[1] - gy), v, n, t))
    else: return None
    out = []
    while s: p = par[s]; out.append(((s[0], s[1]), s[2], p[1] if p else "b")); s = p[0] if p else None
    return out[::-1]
def pieces(tag, path, kind=""):
    E = []
    for i, ((x, y), d, how) in enumerate(path):
        if how == "b": E.append(f"{tag}{i} {kind}transport-belt {x},{y} {d}")
        else: k = int(how[1:]); dx, dy = D[d]; E += [f"{tag}{i}i {kind}underground-belt {x - k * dx},{y - k * dy} {d} ug=in", f"{tag}{i}o {kind}underground-belt {x},{y} {d} ug=out"]
    return E
def took(path):
    s = set()
    for (x, y), d, how in path:
        s.add((x, y))
        if how != "b": k = int(how[1:]); dx, dy = D[d]; s.add((x - k * dx, y - k * dy))
    return s
