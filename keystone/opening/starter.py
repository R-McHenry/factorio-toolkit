"""Writes the Starter works (ents/s_*.ent): belt-fed benches that each keep one recipe for good.

A strip: iron plate belt at Y, copper plate belt at Y+1, hands Y+2, assemblers Y+3..Y+5 four apart, out-hands Y+6,
chests (or the pack belt) Y+7. Gears, cable and circuits are handed from bench to bench. Both strips are fed from one
requester chest at HEAD by four filtered hands.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
HEAD = (-26, 44)          # the requester; the works strip is its row, the red strip starts at RED
WORKS, RED = 44, 24
FIRST, LAST = -22, 34     # works strip: first assembler column, last belt cell
UNITS = {"asm": (-22, "assembling-machine-1", 10), "drl": (-6, "electric-mining-drill", 40), "ins": (10, "inserter", 90)}
BELT = (26, 300)


def filt(item):
    return f"use_filters=true filters='[{{\"index\":1,\"name\":\"{item}\",\"quality\":\"normal\",\"comparator\":\"=\"}}]'"


def limit(item, n):
    cond = f'{{"first_signal":{{"type":"item","name":"{item}"}},"comparator":"<","constant":{n}}}'
    return f"connect_to_logistic_network=true logistic_condition='{cond}'"


def asm(k, x, y, recipe):
    return [f"{k}: assembling-machine-1 {x},{y+4} recipe={recipe}"]


def iron(k, x, y):
    return [f"{k}: long-handed-inserter {x},{y+2} N"]


def copper(k, x, y):
    return [f"{k}: inserter {x},{y+2} N"]


def to_chest(k, x, y, item, n):
    return [f"{k}h: inserter {x},{y+6} N {limit(item, n)}", f"{k}c: passive-provider-chest {x},{y+7}"]


def unit(x, recipe, n):
    """gear -> product <- circuit <- cable"""
    y = WORKS
    return (asm("g", x, y, "iron-gear-wheel") + iron("gi", x, y) + asm("a", x + 4, y, recipe) + iron("ai", x + 4, y)
            + asm("e", x + 8, y, "electronic-circuit") + iron("ei", x + 8, y) + asm("c", x + 12, y, "copper-cable") + copper("ci", x + 12, y)
            + [f"ga: inserter {x+2},{y+4} W", f"ea: inserter {x+6},{y+4} E", f"ce: inserter {x+10},{y+4} E"]
            + to_chest("o", x + 4, y, recipe, n))


def belts(x, n):
    y = WORKS
    return (asm("g", x, y, "iron-gear-wheel") + iron("gi", x, y) + asm("a", x + 4, y, "transport-belt") + iron("ai", x + 4, y)
            + [f"ga: inserter {x+2},{y+4} W"] + to_chest("o", x + 4, y, "transport-belt", n))


def head():
    hx, hy = HEAD
    req = ",".join(f'{{"comparator":"=","count":200,"index":{i},"name":"{it}","quality":"normal"}}'
                   for i, it in ((1, "iron-plate"), (2, "copper-plate")))
    out = [f"req: requester-chest {hx},{hy} request_filters='{{\"sections\":[{{\"filters\":[{req}],\"index\":1}}]}}'",
           f"e: fast-inserter {hx+1},{hy} W {filt('iron-plate')}",
           f"s: fast-inserter {hx},{hy+1} N {filt('copper-plate')}",
           f"w: fast-inserter {hx-1},{hy} E {filt('iron-plate')}",
           f"n: fast-inserter {hx},{hy-1} S {filt('copper-plate')}",
           # copper onto the works strip: east under the head, up, then along row WORKS+1
           f"c0: transport-belt {hx},{WORKS+2} E", f"c1: transport-belt {hx+1},{WORKS+2} N"]
    out += [f"wi{x-hx}: transport-belt {x},{WORKS} E" for x in range(hx + 2, LAST + 1)]
    out += [f"wc{x-hx}: transport-belt {x},{WORKS+1} E" for x in range(hx + 1, LAST - 3)]
    return out


def red_feed():
    """The two belts north to the red strip: iron up the west column, copper up the head's column."""
    hx, hy = HEAD
    out = [f"ri{y}: transport-belt {hx-2},{y} N" for y in range(RED + 1, hy + 1)]
    out += [f"ric{x-hx}: transport-belt {x},{RED} E" for x in range(hx - 2, 20)]
    out += [f"rc{y}: transport-belt {hx},{y} N" for y in range(RED + 2, hy - 1)]
    out += [f"rcc{x-hx}: transport-belt {x},{RED+1} E" for x in range(hx, 20)]
    return out


def red():
    """Four triples red <- gear -> red, the packs south onto one belt."""
    y = RED
    out = []
    for i, x in enumerate((-24, -12, 0, 12)):
        out += (asm(f"g{i}", x + 4, y, "iron-gear-wheel") + iron(f"gi{i}", x + 4, y)
                + asm(f"l{i}", x, y, "automation-science-pack") + copper(f"lc{i}", x, y)
                + asm(f"r{i}", x + 8, y, "automation-science-pack") + copper(f"rc{i}", x + 8, y)
                + [f"gl{i}: inserter {x+2},{y+4} E", f"gr{i}: inserter {x+6},{y+4} W",
                   f"lo{i}: inserter {x},{y+6} N", f"ro{i}: inserter {x+8},{y+6} N"])
    out += [f"p{x+40}: transport-belt {x},{y+7} E" for x in range(-24, 21)]
    return out


def labs():
    y = RED + 7
    out = []
    for i, x in enumerate(range(-22, -1, 4)):
        out += [f"h{i}: inserter {x},{y+1} N", f"l{i}: lab {x},{y+3}"]
    return out


def write():
    parts = {"s_head": head(), "s_belt": belts(*BELT), "s_redfeed": red_feed(), "s_red": red(), "s_labs": labs()}
    for name, (x, recipe, n) in UNITS.items():
        parts["s_" + name] = unit(x, recipe, n)
    for name, lines in parts.items():
        with open(os.path.join(HERE, "ents", name + ".ent"), "w") as f:
            f.write("# written by starter.py\n" + "\n".join(lines) + "\n")
    return list(parts)
