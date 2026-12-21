"""Start both belt mills and supply the circuit smelters as a single order."""
from pathlib import Path
from fk.planner import plan as parser


def integrated(text):
    block=Path('kw_ironfire.plan').read_text()
    if block in text:
        return text
    gate='on tunnelPickup repeat 20s when time < 118m and done tunnelRecipe'
    assert text.count(gate)==1 and 'on millPickup ' not in text
    return text.replace(gate,block+'on tunnelPickup repeat 20s when done tunnelRecipe')


if __name__=='__main__':
    from fk.api import read_reading, read_layout
    from collections import Counter
    import re
    for filename in ('kilnway.plan','kilnway-open.plan'):
        body=integrated(Path(filename).read_text())
        assert integrated(body)==body
        node=parser.parse(body)
        parser.check(node)
        parser.check_names(node)
        cells=Counter()
        for stem,i,j in [('base',0,0)]+re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',body):
            l=read_reading('history90_layout.json').layout if stem=='base' else read_layout(stem+'.fkp')
            for e in l.entities.values():
                x,y=l.xy(e)
                cells[x+int(i),y+int(j),e.name]+=1
        for x in (-58,-56,-54,-52):
            assert cells[x,53,'stone-furnace']
        for x,y in ((-72,75),(-71,65),(-70,71),(22,56),(17,65)):
            assert any(cells[x,y,'assembling-machine-'+str(n)] for n in (1,2)),(x,y)
        assert cells[10,-32,'storage-chest']
        print(filename,'four circuit furnaces, two tunnel presses and three belt presses')
