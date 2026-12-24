"""Walls as data: a design is (name, [[entity, x, y, direction], ...]) over a front of ``w`` tiles, y down and away from the enemy.

The names say what stands there, from the enemy inwards: ``mines2`` two rows of mines, ``w2`` a wall two thick, ``gap3`` three free
tiles, ``gun/4`` a gun turret every 4 tiles.
"""
SIZE = {"gun-turret": (2, 2), "laser-turret": (2, 2), "flamethrower-turret": (2, 3), "rocket-turret": (3, 3), "tesla-turret": (4, 4),
        "railgun-turret": (3, 5), "stone-wall": (1, 1), "land-mine": (1, 1), "medium-electric-pole": (1, 1), "substation": (2, 2)}
SHORT = {"gun": "gun-turret", "laser": "laser-turret", "flame": "flamethrower-turret", "rocket": "rocket-turret", "tesla": "tesla-turret"}


def row(name, y, w, pitch, off=0.0):
    """One row of an entity across the front, its top edge at ``y``, one every ``pitch`` tiles, the row centred."""
    a, b = SIZE[name]
    n = int((w - a - abs(off)) // pitch) + 1
    x0 = -((n - 1) * pitch + a) / 2 + off
    x0 = round(x0)
    return [[name, x0 + i * pitch + a / 2, y + b / 2, 0] for i in range(n) if -w / 2 <= x0 + i * pitch and x0 + i * pitch + a <= w / 2]


def wall(kind, w, y=0):
    """A stone wall and how deep it is. ``solid:T``; ``broken:T,L,G`` pieces L long with gaps of G; ``stagger:T,L,G`` two such, one behind
    the gaps of the other with a free tile between; ``teeth:P`` single blocks every P tiles in four staggered rows."""
    k, _, a = kind.partition(":")
    a = [int(v) for v in a.split(",")] if a else []
    out = []
    h = w // 2
    def put(x, yy): out.append(["stone-wall", x + 0.5, yy + 0.5, 0])
    if k == "none": return [], 0
    if k == "solid":
        for x in range(-h, h):
            for t in range(a[0]): put(x, y + t)
        return out, a[0]
    if k in ("broken", "stagger"):
        T, L, G = a
        for x in range(-h, h):
            if (x + h) % (L + G) < L:
                for t in range(T): put(x, y + t)
            if k == "stagger" and (x + h + (L + G) // 2) % (L + G) < L:
                for t in range(T): put(x, y + T + 1 + t)
        return out, T if k == "broken" else 2 * T + 1
    if k == "teeth":
        P = a[0]
        for r in range(4):
            for x in range(-h, h):
                if (x + h + r * (P // 2)) % P == 0: put(x, y + 2 * r)
        return out, 7
    raise ValueError(kind)


def design(wall_="solid:1", gap=2, turrets=(("gun", 4),), mines=0, minegap=3, w=64, name=None):
    """``turrets``: rows from the front, each (short name, pitch) or (short name, pitch, offset). ``mines``: rows in front, two tiles apart."""
    out = []
    ws, deep = wall(wall_, w)
    out += ws
    for r in range(mines):
        out += row("land-mine", -minegap - 1 - 2 * r, w, 2, (r % 2))
    y = deep + (gap if deep else 0)
    for t in turrets:
        nm = SHORT[t[0]]
        out += row(nm, y, w, t[1], *(t[2:3]))
        y += SIZE[nm][1]
    label = name or "+".join(([f"mines{mines}"] if mines else []) + ([wall_] if wall_ != "none" else []) + ([f"gap{gap}"] if deep else [])
                             + ["/".join(str(q) for q in t) for t in turrets])
    return label, out


def turned(ents, q):
    """A design's entities turned ``q`` quarters clockwise about the point 0,0."""
    out = []
    for n, x, y, d in ents:
        for _ in range(q): x, y, d = -y, x, (d + 4) % 16
        out.append([n, x, y, d])
    return out


def ring(side=64, flame=8, gun=4, thick=1, corner="", name=None):
    """A closed square, flamethrowers in front of the guns on every side as in ``flame/8+gun/4``. The rows end where the next side's
    begin, so the corner is thinner than a side. ``corner``: ``flame`` puts two flamethrowers in each corner, one for each side;
    ``laser`` / ``guns`` four of those."""
    h, out = side // 2, []
    deep = thick + 2 + 3 + 2
    for q in range(4):
        part = []
        for x in range(-h, h - thick):
            for t in range(thick): part.append(["stone-wall", x + 0.5, -h + t + 0.5, 0])
        part += [[n, x, y - h, d] for n, x, y, d in row("flamethrower-turret", thick + 2, side - 2 * deep, flame) + row("gun-turret", thick + 5, side - 2 * deep, gun)]
        c = -h + thick + 2                          # the free corner behind the wall, 5 by 5
        if corner == "flame": part.append(["flamethrower-turret", c + 1, c + 1.5, 0])
        out += turned(part, q)
        if corner == "flame2": out += turned([["flamethrower-turret", c + 1, c + 1.5, 0]], q) + turned([["flamethrower-turret", -c - 3, c + 1.5, 0]], q)
        if corner in ("laser", "guns"):
            nm = {"laser": "laser-turret", "guns": "gun-turret"}[corner]
            out += turned([[nm, c + 1 + 2 * i, c + 1 + 2 * j, 0] for i in range(2) for j in range(2)], q)
    seen, kept = set(), []
    for e in out:
        k = (e[1], e[2])
        if k not in seen: seen.add(k); kept.append(e)
    return name or f"ring{side}+{corner or 'bare'}", kept
