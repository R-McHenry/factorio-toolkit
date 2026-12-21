"""An independent starter iron branch and a post-science inserter overflow."""
from fk.api import force
from spine_build import Parts


def study():
    p = Parts()
    # Draw from the split iron lane upstream of the belt shop. The long
    # arm reaches over y35 gears. A short arm loads the circuit assembler.
    p.put('inserter',9,56,'S')
    p.col(9,39,55,'N')
    p.row(9,10,38)
    p.put('transport-belt',11,38,'N')
    p.put('long-handed-inserter',11,36,'S')
    p.put('transport-belt',11,34,'N')
    p.put('inserter',11,33,'S')
    # Only the inserters that pass all four green machines go to storage.
    p.put('inserter',20,59,'W use_filters=true filters=\'[{"index":1,"name":"inserter"}]\' '
          'connect_to_logistic_network=true logistic_condition=\'{"comparator":"<","constant":100,'
          '"first_signal":{"name":"inserter","type":"item"}}\'')
    p.put('storage-chest',21,59)
    p.save('kw_study')


if __name__ == '__main__':
    force(research='none')
    study()
