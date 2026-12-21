"""Belt junctions between the quarry, launch spine and both pack modules."""
from spine_build import Parts
from fk.api import force
force(research='none')

def west(p,y,left,right,gaps=()):
    # Each tuple lists the two ends of a westbound underpass, west end first.
    for a,b in gaps:
        assert 2<=b-a<=5
        p.put('underground-belt',b,y,'W ug=in')
        p.put('underground-belt',a,y,'W ug=out')
    for x in range(left,right+1):
        if not any(a<=x<=b for a,b in gaps):p.row(x,x,y,'W')

def steel():
    p=Parts()
    # One steel belt feeds the furnace and both rail presses.
    p.col(263,68,93)
    west(p,94,258,263)
    p.col(257,94,104)
    p.save('kw_packsteel')

def violet():
    p=Parts()
    # Stone and brick off the quarry line. Cross the two southern plate drops.
    for y in (106,107):
        p.row(181,231,y)
        p.put('underground-belt',232,y,'E ug=in')
        p.put('underground-belt',235,y,'E ug=out')
    p.row(236,246,106)
    p.col(247,106,110)
    p.under(247,111,113)
    p.row(247,247,114)
    p.row(236,245,107)
    p.put('underground-belt',246,107,'E ug=in')
    p.put('underground-belt',248,107,'E ug=out')
    p.put('fast-inserter',235,112,'W')
    p.row(236,247,112)
    p.pole(236,113)
    # Extend the two circuit tails. Two additional module assemblers allow
    # the original speed and productivity bins to keep serving construction.
    p.col(249,76,84)
    p.col(250,76,85)
    for y in (79,84):
        p.put('assembling-machine-2',253,y,'recipe=productivity-module')
        p.put('fast-inserter',251,y,'W')
        p.put('long-handed-inserter',251,y-1,'W')
        p.put('inserter',255,y,'W')
        p.pole(255,y+1)
    p.pole(251,80)
    # Carry modules and red circuits straight down the same column.
    p.col(256,79,104)
    p.under(250,86,91)
    p.col(250,92,104)
    p.save('kw_violetfeed')

def gold():
    p=Parts()
    # Draw from the real launch bins only above the first-rocket reserve.
    for x,y,d,item in [(244,68,'W','low-density-structure'),(274,96,'N','processing-unit')]:
        p.put('inserter',x,y,d+' connect_to_logistic_network=true logistic_condition=\'{"comparator":">","constant":50,"first_signal":{"type":"item","name":"'+item+'"}}\'')
    # The returns descend on opposite sides of the structure press axis.
    p.col(245,68,94)
    west(p,95,238,245)
    p.col(237,95,104)
    west(p,97,274,274)
    p.col(273,97,97)
    west(p,98,244,273,[(262,266),(254,258),(249,251)])
    p.col(243,98,104)
    for x in (237,243):
        p.under(x,105,108)
        p.col(x,109,110)
        p.under(x,111,113)
        p.col(x,114,121)
    p.row(216,231,122)
    p.put('underground-belt',232,122,'E ug=in')
    p.put('underground-belt',235,122,'E ug=out')
    p.col(236,122,122)
    p.row(237,237,122,'W')
    p.save('kw_goldfeed')

if __name__=='__main__':
    steel()
    violet()
    gold()
