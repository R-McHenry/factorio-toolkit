import re
from base import *
from make_lantern import ent


def ring(name, x0, x1, t, b, read):
    """ents/NAME.ent: a loop's belt, clockwise round x0..x1, t..b, without the tile that counts it"""
    loop = [(x, t, "E") for x in range(x0, x1)] + [(x1, y, "S") for y in range(t, b)] + [(x, b, "W") for x in range(x1, x0, -1)] + [(x0, y, "N") for y in range(b, t, -1)]
    ent(name, [f"$belt {x},{y} {d}" for x, y, d in loop if (x, y) != read])


if __name__ == "__main__":
    ring("mallring", 46, 86, 147, 153, (86, 149))
    ring("ring38", 0, 38, 0, 6, (38, 2))                           # the second mall's and the third's
    for name, n in (("shelf", 40), ("shelf38", 38)):
        ent(name, [f"$belt {x},0 E" for x in range(n)])
    late = ("outs", "stores", "shelfs", "st", "br", "so", "rc", "i9")
    under = Scoped((), nets=tuple((n, ("shelfs",)) for n in ("copper", "steel", "stone", "brick")))        # these pass under the south shelf
    d, lay = district("mall", pole=WOOD, box=(44, 140, 93, 163), options=dict(cross=under))
    first = [p for p in d.instances if "/" not in p and p not in late and not re.fullmatch("s[0-9]+", p)]
    part("mall1", d, lay, first, nets=["iron", "circuit", "copper"])
    # two makers whose work is done once the labs and the refineries stand change trade: turrets and magazines for the pickets
    # ports by the dozen, made while the red circuits run: the far copper's lines want seven, and without copper there are no circuits to make them of;
    # and drills and machines are kept in the numbers that a field or a rib takes at once: with twenty in the chest the far copper waited an hour for its other fifty
    arms = select(lay, d, ["n10", "s7", "n8", "s1", "n13", "s10"])
    new = {"n10": ("lab", "gun-turret", 60), "s7": ("oil-refinery", "firearm-magazine", 200), "n8": ("electric-mining-drill",) * 2 + (80,), "s1": ("assembling-machine-2",) * 2 + (50,),
           "n13": ("stone-furnace",) * 2 + (150,), "s10": ("roboport",) * 2 + (12,)}
    for k, e in list(arms.entities.items()):
        old, item, n = new[k.split("/")[0]]
        attrs = tuple((a, item if a == "recipe" else re.sub('"constant":[0-9]+', f'"constant":{n}', v).replace(old, item) if a == "logistic_condition" else v) for a, v in e.attrs)
        arms = arms.with_entities(remove=[k], add=[dataclasses.replace(e, attrs=attrs)])
    write_layout(arms, os.path.join(OUT, "mall_arms.fkp"))
