from base import *
from lines import *
SPOTS = [(204, 241), (212, 262), (216, 283)]          # big poles, from the blue circuits' last one to the port


def edit(d, lay):
    return d, stood(lay, SPOTS)


d, lay = district("corner", box=(200, 238, 222, 287), edit=edit, joins=(196, 234, 206, 243))
