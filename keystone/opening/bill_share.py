"""How much of the first district's bill (the power plant and one furnace row with its yellow trunk) stands in the chests,
every five minutes of a play: python3.12 keystone/opening/bill_share.py RECORD.jsonl
The bill is keystone/bench/bill.py over .game/mod/power-4-4.fkp and iron-east-first.fkp (27 December). Items in chests are
unfolded to the bill's materials; requester chests (the benches' and the reactor's) are not counted."""
import os, sys
from collections import Counter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from fk.api import capital_reads, read_record
sys.path.insert(0, os.path.join(ROOT, "keystone", "bench"))
from bill import unfold, _recipes

BILL = {"iron-plate": 21159, "copper-plate": 154, "steel-plate": 1418, "electronic-circuit": 1638, "stone-brick": 1920, "stone": 215}
WORTH = {"iron-plate": 1, "copper-plate": 1, "steel-plate": 5, "electronic-circuit": 2.5, "stone-brick": 2, "stone": 1}

rec, total = _recipes(), sum(BILL[k] * WORTH[k] for k in BILL)
print("min  share | " + " | ".join(k.replace("electronic-circuit", "circuit") for k in BILL))
last = 0
for r in capital_reads(read_record(sys.argv[1])):
    m = r["tick"] // 3600
    if m < last + 5:
        continue
    last = m - m % 5
    have = Counter()
    for kind, items in r["items"].get("chests", {}).items():
        if kind != "requester-chest":
            for item, n in items.items():
                unfold(item, n, have, rec)
    share = sum(min(have[k], BILL[k]) * WORTH[k] for k in BILL) / total
    print(f"{m:3d}  {share:5.0%} | " + " | ".join(f"{have[k]:,.0f}/{BILL[k]:,}" for k in BILL))
