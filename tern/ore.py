from tern import *
r=GROUND.resources
def grid(item): 
    d=r[item]; 
    return d if isinstance(d,dict) else {tuple(c[:2]) if not isinstance(c[0],tuple) else c[0]:(c[2] if len(c)>2 else 1) for c in d}
def show(item,x0,y0,x1,y1):
    g=grid(item)
    print('      '+''.join(str(abs(x)//10%10) if x%10==0 else ' ' for x in range(x0,x1+1)))
    for y in range(y0,y1+1): print(f'{y:5} '+''.join('.' if (x,y) not in g else 'o' for x in range(x0,x1+1)))
if __name__=='__main__':
    import sys
    a=sys.argv; show(a[1],*map(int,a[2:6]))
