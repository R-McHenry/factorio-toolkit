"""Prioritize the reactor's pipe deliveries without waiting on the shared output bin.

Run from ember with PYTHONPATH=C:/fk. This checks both schedules in memory.
The existing kw_turbinepair checker owns the physical fluid and power graph.
"""
from collections import Counter
from pathlib import Path

from fk.api import Catalog, read_layout
from fk.planner import plan as parser
from fk.planner.conditions import Look, holds, parse_cond

ENDS = ('done turbines and finished @-10,12 >= 1 and '
        'ghosts pipe-to-ground >= 1 and have pipe-to-ground < 10')
HEADER = ('done turbines and finished @-10,16 >= 1 and '
          'ghosts pipe >= 1 and have pipe < 40')
ORDERS = f"""# Three pairs of underground ends connect the two exchangers and the six turbines.
# Collect finished parts at the presses even when the shared output bin is still a ghost.
[
  when done pipeShop
  # Send the six ends' ingredients straight to the machine. The arm
  # from the pipe maker can still be a ghost at this point.
  at 97m30s
  carry iron-plate 15 in @-10,12
  carry pipe 30 in @-10,12
]
on wetEnds repeat 30s when {ENDS} do carry pipe-to-ground 20 out @-10,12
on wetHeader repeat 25s when {HEADER} do carry pipe 50 out @-10,16
"""


def integrated(text):
    if 'on wetEnds ' in text:
        assert ORDERS in text
        return text
    marker='  wire @-24,-7 small-electric-pole @-30,-7 small-electric-pole copper\n]\n'
    assert text.count(marker)==1
    return text.replace(marker,marker+ORDERS)


def check():
    for path in ('kilnway-open.plan','kilnway.plan'):
        text=integrated(Path(path).read_text())
        assert text.count(ORDERS)==1 and integrated(text)==text
        parsed=parser.parse(text)
        parser.check(parsed)
        parser.check_names(parsed)
        assert 'when built turbines and built grid and have pipe >= 4' in text
        assert 'turbines: paste kw_turbinepair.fkp' in text
        assert 'pipeShop: paste kw_stores_pipes.fkp' in text
    items=Counter(e.name for e in read_layout('kw_turbinepair.fkp').entities.values())
    assert (items['pipe-to-ground'],items['pipe'],items['steam-turbine'])==(6,33,6)
    recipe=Catalog.load().recipe('pipe-to-ground')
    assert {r['name']:r['amount'] for r in recipe['ingredients']}=={'pipe':10,'iron-plate':5}
    assert recipe['products'][0]['amount']==2
    l=read_layout('kw_stores_pipes.fkp')
    assert any(l.xy(e)==(-10,12) and dict(e.attrs).get('recipe')=='pipe-to-ground'
               for e in l.entities.values())
    for cond,pos,item,high in [(ENDS,(-10,12),'pipe-to-ground',10),(HEADER,(-10,16),'pipe',40)]:
        test=parse_cond(cond.split())[0]
        def ready(start=True,crafts=1,stock=0,ghost=1):
            view=Look(done=frozenset({'turbines'} if start else ()),finished={pos:crafts},
                      ghosts={item:ghost},stock={item:stock})
            return holds(test,view)[0]
        assert ready() and ready(stock=high-1)
        assert not ready(False) and not ready(crafts=0)
        assert not ready(stock=high) and not ready(ghost=0)
    print('Both campaigns and the direct output collection conditions passed.')


if __name__=='__main__':
    check()
