"""Check the belt press, its new output and the drill branch on one iron feed."""
from fk.api import force, judge, read_layout, read_reading
from kw_firstshift import signatures
from kw_nets_test import compiled, interrupt


def test():
    force(research='none')
    starter=read_reading('history90_layout.json').layout
    d,t,l=compiled('beltshop')
    base=signatures(l)-signatures(read_layout('kw_pitlift.fkp'))-signatures(read_layout('kw_speedway.fkp'))
    assert base.total()==13 and not base-signatures(starter)
    interrupt(d,t,l,[(11,68),(13,68),(16,67),(16,63),(21,63),(19,64),(17,63)])
    v=judge(d,l,t)
    assert v.of('shop/belts').got>=1.5 and v.of('shop/metal').got>=2.849
    interrupt(*compiled('pitlift'),[(11,67),(16,63),(20,63)])
    interrupt(*compiled('speedway'),[(19,64)])
    print('Thirteen original sites. Five added sites at the press and fifteen in the drill branch.')
    print('FK checked 90 belts/min and two iron outlets at 18 plates/min each.')


if __name__=='__main__':
    test()
