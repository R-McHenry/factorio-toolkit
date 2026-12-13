# cases: supply, asks, game, hand from-belt rate
L=1.2972972972972974
cases = {
 'e2': (3.2, [1.15]*3, [1.0,1.05,1.15]),
 'e3': (2.9, [1.15]*3, [1.0,1.0,0.9]),
 'e4': (2.4, [1.15]*3, [1.0,1.0,0.4]),
 'e5': (1.8, [1.15]*2, [1.0,0.8]),
 'e6': (4.0, [1.15]*4, [1.0,1.15,1.15,0.7]),
 'e7': (4.4, [1.15]*4, [1.133,1.15,1.133,0.983]),
 'e8': (1.0, [0.6]*3, [0.6,0.4,0.0]),
 'e9': (1.5, [0.6]*3, [0.6,0.6,0.3]),
 'hu': (9.0, [1.15]*8, [1.15]*6+[1.0,1.1]),
}
import math, sys
def model(S, asks, alpha, R=L):
    out=[]; left=S
    for k,a in enumerate(asks):
        last = k==len(asks)-1
        g = min(a, left)
        if not last and alpha is not None and left>0:
            g = min(g, 1/(1/R + alpha/left))
        out.append(g); left -= g
    return out
for alpha in (None, 0.25, 0.4, 0.5, 0.6, 0.75):
    errs=[]; worst=0
    for n,(S,asks,game) in cases.items():
        p=model(S,asks,alpha)
        for x,y in zip(p,game):
            if y>0.05: errs.append((x-y)/y)
    rms=math.sqrt(sum(e*e for e in errs)/len(errs)); bad=sum(abs(e)>0.05 for e in errs)
    print(alpha, 'rms %.3f'%rms, 'over5%%: %d of %d'%(bad,len(errs)), 'max %.2f'%max(abs(e) for e in errs))
for n,(S,asks,game) in cases.items(): print(n, [round(x,3) for x in model(S,asks,0.5)], game)
