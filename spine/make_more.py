"""out/more.fkp: a hand that lets things into store, where it stands, with a higher limit: ships are sent things by the half rocket, and a base that only builds itself keeps
fewer. Pasted over the hand when the silo stands, it changes that number and nothing else. lab/lifts.py says what is short."""
from base import *
FILE, HAND, WAS, COUNT = "robots", "rob/h/out", 20, 120
lay = read_layout(os.path.join(OUT, FILE + ".fkp"))
hand = lay.entities[HAND]
a = dict(hand.attrs)
assert f'"constant":{WAS}' in a["logistic_condition"]
a["logistic_condition"] = a["logistic_condition"].replace(f'"constant":{WAS}', f'"constant":{COUNT}')
lay = lay.with_entities(remove=list(lay.entities), add=[dataclasses.replace(hand, attrs=tuple(a.items()))])
write_layout(dataclasses.replace(lay, wires=(), covers=()), os.path.join(OUT, "more.fkp"))
print(f"more: {FILE} {HAND} lets in {COUNT}")
