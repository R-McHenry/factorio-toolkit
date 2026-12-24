"""cmp2.py OLD A B STEP ITEM...: what was made by then in an older play's record against the last one's"""
import json,sys
old,a,b,st=sys.argv[1],*map(int,sys.argv[2:5]); I=sys.argv[5:]
def rd(n):
    d={}
    for l in open(f'C:/fk/.game/tern/plays/{n}.jsonl'):
        r=json.loads(l)
        if r.get('row')=='interval' and int(r['tick'])%3600==0: d[int(r['tick'])//3600]=r['made']
    return d
x,y=rd(old),rd('ts'); print('min '+''.join(f'{i[-15:]:>18}' for i in I))
for m in range(a,b+1,st):
    if m in x and m in y: print(f'{m:4d}'+''.join(f'{x[m].get(i,0):>9}/{y[m].get(i,0):<8}' for i in I))
