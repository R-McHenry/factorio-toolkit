"""The provider chests the ribs left out (`hold=` in their scripts), pasted once the second mall makes them."""
from base import *
from make_lantern import ent
if __name__ == "__main__":
    ent("stores", [f"{n} {x},{y}" for ps in json.load(open(os.path.join(HERE, "ents", "held.json"))).values() for n, x, y in ps])
    district("stores", pole=None, box=(45, 98, 214, 283))
