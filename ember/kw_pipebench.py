"""Take pipes directly from the engine shop. Keep its own belt working."""
from fk.api import force
from spine_build import Parts


def pipebench():
    p = Parts()
    p.put('assembling-machine-1', -10,12,'recipe=pipe-to-ground')
    p.put('inserter',-8,12,'E')
    p.put('inserter',-10,14,'S')
    for y, item, limit in [(12,'pipe-to-ground',50),(15,'pipe',80)]:
        p.put('inserter',-12,y,'E connect_to_logistic_network=true '
              'logistic_condition=\'{"comparator":"<","constant":%d,'
              '"first_signal":{"name":"%s","type":"item"}}\'' % (limit,item))
        p.put('storage-chest',-13,y)
    p.pole(-12,14)
    p.pole(-9,14)
    p.save('kw_pipebench')


if __name__ == '__main__':
    force(research='none')
    pipebench()
