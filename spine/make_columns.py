"""The smelter columns, west to east: python make_columns.py [NAME ...]"""
import sys
from base import *

COLUMNS = {                      # name: (metal, west edge, ore's trunk row, coal past it)
    "fe3": ("iron", 70, 38, 7), "fe2": ("iron", 82, 37, 6), "fe1": ("iron", 100, 36, 5),
    "cu1": ("copper", 112, 35, 4), "cu2": ("copper", 124, 34, 3)}

for name in [a for a in sys.argv[1:] if a in COLUMNS] or COLUMNS:
    metal, x, row, on = COLUMNS[name]
    district(name, src="column.fk", pole=WOOD, box=(51, row, x + 11, 96), keep=rect(51, row + 1, x - 1, 40) | rect(51, 42, x - 1, 96),
             params={"plate": metal + "-plate", "ore": metal + "-ore", "x": x, "row": row, "on": on, "coal": on + 1.2})
