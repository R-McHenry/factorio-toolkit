from base import *
d, lay = district("mall3", box=(45, 284, 93, 319), joins=(45, 280, 93, 319), loose=["packs"],
                  later={"mall3_ask": [f"{k}/c" for k in ("tb", "ub", "sp", "fi", "co", "hp", "sf", "rf")]})      # on the second mall, which its own branch builds first
# what robots bring it waits for the research that makes asking chests: ten came with the kit, and all of them have work
