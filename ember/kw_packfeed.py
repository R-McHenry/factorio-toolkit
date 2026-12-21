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
    # Continue south at the last steel splitter. First split to furnaces,
    # then put the low-volume frame branch on the second westbound lane.
    p.col(263,68,102)
    p.put('splitter',262,103,'S')
    p.col(263,104,114)
    west(p,104,242,262,[(254,259)])
    p.put('splitter',241,103,'W')
    west(p,104,239,240)
    p.col(238,104,115)
    west(p,103,231,240,[(232,235)])
    p.col(230,103,104)
    p.under(230,105,108)
    p.col(230,109,114)
    west(p,115,208,230)
    p.col(207,115,121)
    p.save('kw_packsteel')

def violet():
    p=Parts()
    # Stone and brick off the quarry line. Cross the two southern plate drops.
    for y in (106,107):
        p.row(181,231,y)
        p.put('underground-belt',232,y,'E ug=in')
        p.put('underground-belt',235,y,'E ug=out')
    p.row(236,236,106)
    p.col(237,106,115)
    p.put('underground-belt',236,107,'E ug=in')
    p.put('underground-belt',239,107,'E ug=out')
    p.row(240,255,107)
    p.col(256,107,114)
    # The stick machine needs less than one plate a second.
    p.put('fast-inserter',235,112,'W')
    p.put('underground-belt',236,112,'E ug=in')
    p.put('underground-belt',240,112,'E ug=out')
    p.row(241,250,112)
    p.col(251,112,115)
    p.pole(236,111)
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
    west(p,95,253,256)
    p.col(252,95,99)
    p.under(252,100,102)
    p.under(252,103,108)
    p.col(252,109,125)
    west(p,126,252,252)
    p.under(250,86,91)
    p.col(250,92,92)
    p.row(250,256,93)
    p.col(257,93,99)
    p.under(257,100,102)
    p.col(257,103,114)
    # A local electric furnace shop. The hall's building stock stays intact.
    p.put('assembling-machine-2',260,113,'recipe=electric-furnace')
    p.put('long-handed-inserter',258,112,'W')
    p.put('fast-inserter',258,113,'W')
    p.put('fast-inserter',262,113,'E')
    p.put('inserter',260,115,'N')
    p.pole(258,114)
    p.pole(262,114)
    p.col(260,116,127)
    west(p,128,252,260)
    p.save('kw_violetfeed')

def gold():
    p=Parts()
    # Draw from the real launch bins only above the first-rocket reserve.
    for x,y,d,item in [(244,68,'W','low-density-structure'),(274,96,'N','processing-unit')]:
        p.put('inserter',x,y,d+' connect_to_logistic_network=true logistic_condition=\'{"comparator":">","constant":50,"first_signal":{"type":"item","name":"'+item+'"}}\'')
    p.col(245,68,101)
    west(p,102,220,245,[(232,235),(224,228)])
    p.col(219,102,103)
    p.under(219,104,108)
    west(p,97,270,274)
    p.col(269,97,100)
    west(p,101,227,269,[(262,266),(243,247),(232,235)])
    p.col(226,101,102)
    p.under(226,103,108)
    for x in (219,226):
        p.col(x,109,113)
        p.under(x,114,116)
        p.col(x,117,131)
    p.row(216,217,132)
    p.save('kw_goldfeed')

if __name__=='__main__':
    steel()
    violet()
    gold()
