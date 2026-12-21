"""Keep the launch line's iron pickup independent of the main bus during startup."""
from pathlib import Path
import re

from fk.api import Catalog,read_layout
from fk.planner import plan as parser


def integrated(text):
    fragment=Path('kw_hivefeed_dispatch.plan').read_text()
    if 'on hivePressIron ' in text:
        assert fragment in text
        return text
    end=re.search(r'^\)\nend ',text,re.M)
    assert end and 'hatchery: paste kw_hatchery_boards.fkp' in text
    return text[:end.start()]+fragment+text[end.start():]


def check():
    cell=read_layout('kw_hatchery_boards.fkp')
    at={cell.xy(e):e for e in cell.entities.values()}
    assert dict(at[-51,10].attrs)['recipe']=='electronic-circuit'
    assert dict(at[-52,14].attrs)['recipe']=='copper-cable'
    cat=Catalog.load()
    items=cat.recipe('electronic-circuit')['ingredients']
    assert [(x['name'],x['amount']) for x in items]==[('iron-plate',1),('copper-cable',3)]
    assert cell.dir(at[-51,8])==8 and at[-51,8].name=='long-handed-inserter'
    assert at[-51,6].name=='transport-belt'
    for file in ('kilnway.plan','kilnway-open.plan'):
        text=integrated(Path(file).read_text())
        assert integrated(text)==text
        p=parser.parse(text)
        parser.check(p)
        parser.check_names(p)
        print(file,'west board prime and recovery orders verified')


if __name__=='__main__':
    check()
