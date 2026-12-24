"""mk2.py RECORD T0 T1 [items]: what was made by the minute, for the things that gate the middle of the run"""
import json,sys
K=sys.argv[4].split(',') if len(sys.argv)>4 else 'iron-plate,copper-plate,steel-plate,electronic-circuit,transport-belt,inserter,electric-mining-drill,stone-furnace,automation-science-pack,logistic-science-pack,military-science-pack,land-mine,pipe,pipe-to-ground,pumpjack,chemical-plant,oil-refinery,assembling-machine-2,sulfur,plastic-bar,advanced-circuit,engine-unit,chemical-science-pack,construction-robot,explosives'.split(',')
S={'iron-plate':'Fe','copper-plate':'Cu','steel-plate':'st','electronic-circuit':'ec','transport-belt':'blt','inserter':'ins','electric-mining-drill':'drl','stone-furnace':'fur','automation-science-pack':'red','logistic-science-pack':'grn','military-science-pack':'mil','land-mine':'mine','pipe-to-ground':'ptg','pumpjack':'pj','chemical-plant':'chm','oil-refinery':'ref','assembling-machine-2':'am2','sulfur':'S','plastic-bar':'pl','advanced-circuit':'ac','engine-unit':'eng','chemical-science-pack':'blu','construction-robot':'cr','explosives':'exp'}
print('  t '+' '.join(f'{S.get(k,k)[:6]:>6}' for k in K)+'  ghosts')
last={}
for l in open(sys.argv[1]):
    r=json.loads(l)
    if r.get('row')!='interval': continue
    t=int(r['tick'])/3600
    if abs(t-round(t))>.02 : continue
    t=round(t); m=r['made']
    if int(sys.argv[2])<=t<=int(sys.argv[3]): print(f'{t:3d} '+' '.join(f'{m.get(k,0):6.0f}' for k in K)+f"  {sum(r['ghosts'].values())}")
