import sys; sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from foundry_bench import *
fk("sim", "start", "--kickoff", "--folder", B); print("started", flush=True)
print(lua("setup", "975,-10,1070,175"), flush=True)
for k in BLOCKS: paste(k, BLOCKS[k][2])
for k in BLOCKS: feed(k)
s = stat(); run(5); 
print(fk("game","--sim","--folder",B,"local s=game.forces.player.get_item_production_statistics('nauvis') rcon.print(serpent.line(s.input_counts))"))
b = stat(); show("first 5 min", s, b, full=True)
