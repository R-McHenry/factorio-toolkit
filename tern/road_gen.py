"""the depot road: from the mall's outlets round the south of the science rows and up between the eastern roads to a row of
chests beside the port at (125,20). ents/road.ent all but the mall's end, ents/roadin.ent what stands where two chests were"""
from roads import *
r=path([(21,35),(70,35),(70,83),(128,83),(128,73),(138,73),(138,66),(144,66),(144,31),(143,31),(143,30),(151,30),(151,22)],
  tunnels=[((66,35),(68,35)),((70,59),(70,61)),((70,67),(70,71)),((123,83),(125,83)),((135,73),(137,73)),((138,71),(138,69)),((144,63),(144,61)),((144,30),(148,30))])
# the southern chests, a hand each, up through the mall between two machines
r=[l for l in r if l.split()[1]!='70,38']+['splitter 70,38 S']+path([(71,39),(71,43)])
# (the southern chest nearest the mall's end is a belt too)
s=path([(25,51),(27,51),(27,35)],skip_last=True,tunnels=[((27,50),(27,48)),((27,47),(27,45)),((27,44),(27,41))])+path([(33,51),(28,51)])+['hs1: inserter 25,50 N']
d=[]
for y in (29,27): d+=[f'fast-inserter 150,{y} E',f'passive-provider-chest 149,{y}']
write('road',r+s)
# (power from the port's own pole; two of the poles are the later rib's)
write('depot',d+[f'small-electric-pole {x},{y}' for x,y in ((127,24),(133,24),(137,24),(144,24),(148,27))])
# half of it stops by the port at (75,29): blue science, the yard and the refineries are thirty tiles from there
write('mid',['fast-inserter 72,41 W','passive-provider-chest 73,41','small-electric-pole 74,33','small-electric-pole 74,40'])
write('roadin',['transport-belt 21,36 N','transport-belt 25,36 N','transport-belt 33,36 N','transport-belt 33,49 S','transport-belt 33,50 S'])
write('port9',['roboport 156,20','small-electric-pole 153,23'])
write('milfeed',['rq: requester-chest 76,-10','fast: inserter 77,-10 W']+path([(78,-10),(78,-5)],last='W')+['transport-belt 77,-5 W'])
print(len(r),len(s))
