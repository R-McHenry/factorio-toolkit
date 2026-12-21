"""Starter science. Run python -B kw_scholar.py --build in ember with PYTHONPATH=C:/fk."""
from collections import Counter,defaultdict
from math import dist
from pathlib import Path
import json
import re
import sys
from fk.api import Catalog,read_layout,force,judge,elaborate,standing_layout,rate_plan,asks
from fk.planner import plan as parser
from spine_build import Parts
from kw_basin import trunk
from kw_eastmill import STEP


def build():
    # Same western furnace bank. Split the steel line before it reaches
    # storage so the six working starter assemblers can draw directly.
    p=Parts()
    lines=Path('westforgec.fkp').read_text().splitlines()
    for row in lines:
        if row.startswith('e '):
            line=row.split(' ',2)[2]
            if line=='transport-belt -30,45 E':
                line='splitter -30,45 E'
            p.lines.append(line)
    p.save('kw_scholar_steel')

    p=Parts()
    p.col(-29,39,44,'N')
    p.put('underground-belt',-29,38,'N ug=in')
    p.put('underground-belt',-29,33,'N ug=out')
    trunk(p,-29,32,'N',10)
    p.row(-43,-29,22,'W')
    p.col(-44,20,22,'N')
    p.row(-44,-37,19)
    p.save('kw_scholar_lift')

    p=Parts()
    p.row(-43,-37,12)
    p.row(-43,-38,18,'W')
    for x in (-44,-38):
        p.pole(x,13)
        p.pole(x,17)
    for x in (-43,-40,-37,-34):
        p.put('assembling-machine-2',x,15,'recipe=engine-unit')
        p.put('inserter',x,13,'S')
        p.put('inserter',x,17,'S')
        p.put('long-handed-inserter',x+1,17,'S')
    p.save('kw_scholar_motors')

    # The board assembler at (12,31) already has its own copper wire.
    # A one-tile bridge brings iron from the parallel iron belt beneath
    # the gear lane. Keep the old southern arm and source active too.
    p=Parts()
    p.pole(14,31)
    p.put('long-handed-inserter',13,33,'S')
    p.save('kw_scholar_bridge')
    p=Parts()
    p.put('underground-belt',12,35,'E ug=in')
    p.put('transport-belt',13,35,'S')
    p.put('fast-inserter',13,36,'S')
    p.put('underground-belt',14,35,'E ug=out')
    p.save('kw_scholar_iron')

    # After a port reserve, feed the starter laboratories directly.
    p=Parts()
    for x in (39,47):
        p.put('inserter',x,-18,'N use_filters=true filters=\'[{"index":1,"name":"advanced-circuit"}]\'' + " connect_to_logistic_network=true logistic_condition='{\"comparator\":\">\",\"constant\":24,\"first_signal\":{\"name\":\"advanced-circuit\",\"type\":\"item\"}}'")
        p.pole(x+1,-18)
    p.save('kw_scholar_red')


if __name__=='__main__':
    if '--build' in sys.argv:
        build()
