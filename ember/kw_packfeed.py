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
    # Each steel consumer uses its nearest drop. The structure presses
    # return their unused steel straight into the rail column.
    p.col(263,68,114)
    p.col(242,94,99)
    p.under(242,100,103)
    p.row(242,246,104)
    p.col(247,104,104)
    p.under(247,105,108)
    p.save('kw_packsteel')

def violet():
    p=Parts()
    # Stone and brick off the quarry line. Cross the two southern plate drops.
    for y in (106,107):
        p.row(181,231,y)
        p.put('underground-belt',232,y,'E ug=in')
        p.put('underground-belt',235,y,'E ug=out')
    p.row(236,247,106)
    p.col(248,106,108)
    p.row(236,245,107)
    p.put('underground-belt',246,107,'E ug=in')
    p.put('underground-belt',249,107,'E ug=out')
    p.row(250,255,107)
    p.col(256,107,114)
    # The stick machine stands immediately beside the mall iron drop.
    p.put('fast-inserter',235,109,'W')
    p.row(236,236,109)
    p.pole(236,110)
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
    p.col(256,79,91)
    p.under(256,92,94)
    west(p,95,255,256)
    p.col(254,95,104)
    p.under(254,105,108)
    p.col(254,109,118)
    west(p,119,250,254)
    p.under(250,86,91)
    p.col(250,92,92)
    p.row(250,256,93)
    p.col(257,93,114)
    # A local electric furnace shop. The hall's building stock stays intact.
    p.put('assembling-machine-2',260,113,'recipe=electric-furnace')
    p.put('long-handed-inserter',258,112,'W')
    p.put('fast-inserter',258,113,'W')
    p.put('fast-inserter',262,113,'E')
    p.put('inserter',260,115,'N')
    p.pole(258,114)
    p.pole(262,114)
    p.col(260,116,119)
    west(p,120,250,260)
    p.save('kw_violetfeed')

def gold():
    p=Parts()
    # Draw from the real launch bins only above the first-rocket reserve.
    for x,y,d,item in [(244,68,'W','low-density-structure'),(274,96,'N','processing-unit')]:
        p.put('inserter',x,y,d+' connect_to_logistic_network=true logistic_condition=\'{"comparator":">","constant":50,"first_signal":{"type":"item","name":"'+item+'"}}\'')
    # One parallel westbound pair over the two north-south through lanes.
    p.col(245,68,101)
    west(p,102,224,245,[(232,235),(227,231)])
    p.col(223,102,104)
    west(p,97,270,274)
    p.col(269,97,100)
    west(p,101,231,269,[(262,266),(253,258),(243,246),(232,235)])
    p.col(230,101,104)
    for x in (223,230):
        p.under(x,105,108)
        p.col(x,109,121)
    p.row(216,221,122)
    p.save('kw_goldfeed')

if __name__=='__main__':
    steel()
    violet()
    gold()
