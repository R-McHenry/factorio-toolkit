"""Check release decisions against the observed supply backlog at 3h."""
from pathlib import Path
from fk.planner.conditions import Look,parse_cond,holds
from kw_window import window


def check(path):
    text=window(240,path)
    assert Path('kw_swarmdrive.plan').read_text().strip() in text
    def condition(label):
        line=next(l for l in text.splitlines() if l.startswith('on '+label+' '))
        tokens=line.split(' when ')[1].split(' do ')[0].replace('(', ' ( ').replace(')', ' ) ').split()
        cond,n=parse_cond(tokens)
        assert n==len(tokens)
        return cond
    def ready(label,stock=322,owed=1239,ports=30,battery=0,am1=20,am2=77,steel=108,rate=0):
        # The minute sample contains all claims, including other workshops.
        snapshot=Look(tick=180*3600,earlier=((179*3600,{'battery':715}),),
            made={'battery':715+rate},stock={'iron-plate':stock,'battery':battery,
            'assembling-machine-1':am1,'steel-plate':steel},
            owed={'iron-plate':owed,'steel-plate':27},stands={'roboport':ports},
            ghosts={'assembling-machine-2':am2},done=frozenset({'driveCell','linePress'}))
        return holds(condition(label),snapshot)[0]
    for k in ('starterCellIron','secondCellIron'):
        assert ready(k) and not ready(k,stock=149) and not ready(k,ports=15)
        assert not ready(k,battery=60) and not ready(k,rate=30)
        assert ready(k,ports=10,stock=90,owed=30) and not ready(k,ports=10,stock=90,owed=31)
    assert ready('lineSteel') and not ready('lineSteel',am1=4)
    assert not ready('lineSteel',am2=17) and not ready('lineSteel',steel=66)
    print(path,'battery and AM2 deliveries verified against 3h stock, claims and cutoffs')


if __name__=='__main__':
    for path in ('kilnway.plan','kilnway-open.plan'):check(path)
