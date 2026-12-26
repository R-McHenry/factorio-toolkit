"""m11_bench.plan: plastic from coal, purple and yellow science on the base of the save m10y (the launch yard standing), foreign parts lent, no power lent. python3.12 keystone/lab/m11bench.py"""
import os
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = """# bench: M11's works, from m10y, what the planets give lent (written by lab/m11bench.py)
from m10y
game --file lua/peace.lua 130,-300,460,-60 20,-160,190,-60
game --file lua/jolt.lua nauvis off
game --file lua/know.lua fast-inserter logistics-2 productivity-module electric-energy-accumulators advanced-material-processing-2 railway robotics low-density-structure production-science-pack utility-science-pack
game --file lua/lend.lua 283,190 foundry=9 calcite=1000 electromagnetic-plant=8 fast-transport-belt=360 fast-underground-belt=8 fast-splitter=3 oil-refinery=6 storage-tank=2
game --file lua/lend.lua 283,194 boiler=2 heavy-oil-barrel=12 chemical-plant=16 requester-chest=12 passive-provider-chest=14 roboport=8 electric-furnace=3 pipe=200 pipe-to-ground=150 medium-electric-pole=100 offshore-pump=1 assembling-machine-2=21 electric-mining-drill=40
decon 338,-121,338,-121      # the yard's own unbarrelling asks no more
[ # plastic
  p: paste out/m11a_ports.fkp @0,0 ghosts
  f: paste out/m11a_frame.fkp @0,0 ghosts
  when built p and built f
  w: paste out/m11a_water.fkp @0,0 ghosts
  g: paste out/m11a_gp.fkp @0,0 ghosts
  l: paste out/m11a.fkp @0,0 ghosts
  m: paste out/m11a_mine.fkp @0,0 ghosts
  when built w and built g and built l and built m
  save m11a
]
[ # purple
  q: paste out/m11b_ports.fkp @0,0 ghosts
  r: paste out/m11b_frame.fkp @0,0 ghosts
  when built q and built r
  b: paste out/m11b.fkp @0,0 ghosts
  when built b
  paste out/m11b_ore.fkp @0,0 ghosts force
  save m11b
]
[ # yellow
  y: paste out/m11c_frame.fkp @0,0 ghosts
  z: paste out/m11c.fkp @0,0 ghosts
  when built z
  save m11c
]
end +300m
"""
open(H + "/m11_bench.plan", "w").write(P)
