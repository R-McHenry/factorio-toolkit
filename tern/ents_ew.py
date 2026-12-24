"""the east works: copper, iron and coal of the far field (x 370..560, y -180..-45), smelted there in eight
columns of 24, four full belts of plates home along y=-66..-63"""
from roads import *
NAME=[]
def w(n,l): write('ew_'+n,l)
def smelters(tag,F,yb,rows,A,busx,tr,ore0):
    """columns F (west to east), base yb: ore rows come in on yb+5.. the eastmost column's first; coal along
    yb+10 from busx; plates out at the top onto two trunks, a pair of columns each"""
    n=len(F); T=yb-24
    # ore: row k (north to south) -> column n-1-k; its belt leaves the field at (ore0,rows[k]) and turns at A+k
    ore=[]
    for k,y in enumerate(rows):
        f=F[n-1-k]; a=yb+5+k
        ore+=path([(ore0[k],y),(A+k,y),(A+k,a),(f+2,a),(f+2,yb+2),(f+1,yb+2)])+[f'transport-belt {f},{yb+2} N',f'transport-belt {f},{yb+1} N']
    w(tag+'_ore',ore)
    co=[]; b=yb+11
    bus=path([(busx,b),(F[-1]-7,b)])
    skip={f'{f-7},{b}' for f in F[:-1]}
    co+=[l for l in bus if l.split()[1] not in skip]+[f'splitter {f-7},{b} E' for f in F[:-1]]+[f'transport-belt {F[-1]-6},{b} N']
    for f in F: co+=[f'transport-belt {f-6},{yb+10} N',f'underground-belt {f-6},{yb+9} N ug=in',f'underground-belt {f-6},{yb+4} N ug=out',f'transport-belt {f-6},{yb+3} N']+path([(f-6,yb+2),(f-1,yb+2)])
    w(tag+'_coal',co)
    # plates: an even pair's east column side-loads the trunk from the south, the west one goes under it and
    # comes back from the north, so each fills a lane
    out=[]
    for p,(fw,fe) in enumerate(((F[0],F[1]),(F[2],F[3]))):
        t=T-3; x1,y1=tr[p]
        for x in (fe-5,fe+5): out+=path([(x,T),(x,t+1)])
        for x in (fw-5,fw+5): out+=path([(x,T),(x,t-2),(x+1,t-2),(x+1,t-1)],tunnels=[((x,t+1),(x,t-1))])
        out+=path([(fe+6,t),(fw-6,t)]+([(fw-6,t-4*p)] if p else [])+[(x1,t-4*p),(x1,y1)])[:-1]
    w(tag+'_out',out)
FC=(452,465,478,491); FI=FC
smelters('cu',FC,-148,(-157,-150,-143,-136),520,436,((434,-65),(433,-66)),(528,525,525,525))
smelters('fe',FI,-60,(-80,-73,-66,-59),520,429,((437,-63),(436,-64)),(526,)*4)
# coal: one row east out of its field; a splitter sends half on to the copper's bus, half down to the iron's
w('coal',[l for l in path([(410,-145),(428,-145),(428,-139)])+['splitter 428,-138 S']
  +path([(429,-137),(435,-137)],tunnels=[((432,-137),(435,-137))])
  +path([(428,-137),(428,-49)],tunnels=[((428,-89),(428,-84)),((428,-67),(428,-62))],last='E') if l.split()[1]!='428,-71'])

# the way home: four belts, the first two copper, west over both cliff lines, and a line of poles beside them
H=[(434,-65),(433,-66),(436,-64),(437,-63)]; WEND=322
road=[]
for x,y in H: road+=path([(x,y),(WEND,y)],tunnels=[((407,y),(404,y)),((335,y),(332,y))])
# (coal for the second district: half of the iron's line, west beside the plates)
road+=['splitter 427,-71 S']+path([(427,-70),(427,-67),(WEND,-67)],tunnels=[((407,-67),(404,-67)),((335,-67),(332,-67))])
w('road',road+[f'medium-electric-pole {x},-68' for x in range(430,282,-9)])
