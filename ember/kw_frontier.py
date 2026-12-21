"""Physical outposts, north attack patterns, silo berths, and science power."""
from spine_build import Parts
from fk.api import read_layout, Catalog
from pathlib import Path
import json

def run():
    p=Parts()
    p.put('roboport',135,129)
    for xy in [(143,105),(143,110),(146,115),(146,111),(141,111),(135,111),(129,111),(123,111),
               (133,116),(133,122),(133,126),(133,132)]:
        p.pole(*xy)
    p.save('kw_academy')
    p=Parts()
    for x in (297,311):
        p.put('rocket-silo',x,76,'use_transitional_requests=true')
    for x in range(297,317,6):p.pole(x,82)
    for x in (294,300,308,314):p.pole(x,81)
    for x,y in [(279,100),(285,100),(291,100),(295,95),(295,89),(295,83),(305,85),(304,90)]:p.pole(x,y)
    p.put('roboport',301,90)
    p.put('cargo-landing-pad',311,91)
    p.save('kw_berth')
    # North of the cliff, then south on the ore side.
    p=Parts()
    for x in range(354,379,6):p.pole(x,125)
    for y in range(119,63,-6):p.pole(378,y)
    for x in range(384,421,6):p.pole(x,65)
    for x,y in [(381,87),(423,78)]:p.put('roboport',x,y)
    for y in range(71,102,6):p.pole(420,y)
    p.pole(420,107)
    p.pole(420,113)
    p.pole(415,97)
    p.pole(411,97)
    for x in (424,428,432,436):
        for y in (100,108,116):p.pole(x,y)
    p.save('kw_ridgeway')
    p=Parts()
    for x in range(422,435,3):
        p.put('electric-mining-drill',x,102,'S')
        p.put('electric-mining-drill',x,106,'N')
        p.put('electric-mining-drill',x,110,'S')
        p.put('electric-mining-drill',x,114,'N')
    p.row(422,440,112)
    p.col(441,105,112,'N')
    p.row(422,440,104)
    p.col(441,66,104,'N')
    for y in (102,106,110,114):
        for x in range(417,421):p.put('pipe',x,y)
    for y in range(103,114):
        if y not in (106,110):p.put('pipe',417,y)
    p.put('assembling-machine-2',413,99,'recipe=empty-sulfuric-acid-barrel')
    p.put('steel-chest',410,99)
    p.put('inserter',411,99,'W')
    p.put('inserter',415,99,'W')
    p.put('storage-chest',416,99)
    for x in range(413,418):p.put('pipe',x,101)
    p.put('pipe',416,104)
    p.put('storage-tank',414,103)
    p.save('kw_pitchblende')
    p=Parts()
    p.row(421,440,65,'W')
    p.row(441,441,65,'W')
    # Six machines serve 300 ore/min. Feed at y65, discharge onto y59.
    for x in (421,425,429,433,437,441):
        p.put('centrifuge',x,62,'recipe=uranium-processing')
        p.put('inserter',x,64,'S')
        p.put('inserter',x,60,'S')
        for y in (60,64):p.pole(x+1,y)
    p.row(421,444,59)
    p.save('kw_isotopes')
    p=Parts()
    p.put('assembling-machine-2',443,56,'recipe=uranium-fuel-cell')
    p.put('inserter',443,58,'S')
    p.put('inserter',445,56,'E')
    p.put('steel-chest',446,56)
    p.put('inserter',443,54,'S')
    p.put('storage-chest',443,53)
    p.put('inserter',445,59,'W filters=\'[{"index":1,"name":"uranium-238"}]\' use_filters=true')
    p.put('storage-chest',446,59)
    p.pole(445,58)
    p.pole(445,54)
    p.save('kw_cells')
    p=Parts()
    for x in range(31,62,6):p.pole(x,-167)
    p.put('roboport',61,-170)
    for y in range(-222,-265,-6):p.pole(27,y)
    p.put('roboport',12,-214)
    p.pole(15,-213)
    for x in range(33,58,6):p.pole(x,-258)
    p.put('roboport',57,-261)
    p.save('kw_northclaim')
    # One stamp per target. Keep mines just outside the spawner footprints.
    for label,cx,cy,targets in [('scout',98,-162,[(98,-162),(93,-161),(95,-150)]),
        ('near',87,-251,[(91,-255),(83,-253),(83,-249),(89,-248)]),
        ('far',90,-297,[(87,-300),(93,-300),(95,-296),(87,-294),(95,-290)])]:
        p=Parts()
        candidates=[(x,y) for x in range(cx-11,cx+12) for y in range(cy-11,cy+12)
            if min(max(abs(x-i),abs(y-j)) for i,j in targets)>=3]
        for x,y in sorted(candidates,key=lambda q:min((q[0]-i)**2+(q[1]-j)**2 for i,j in targets))[:50]:
            p.put('land-mine',x,y)
        p.save('kw_wave_'+label)
if __name__=='__main__':run()
