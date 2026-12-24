"""rockets off one silo in turn: a bill packed into loads, and the plan lines that fill and send each when the silo has made its parts"""
from land import loads,W
SILO=(105,78); AT=f'@{SILO[0]},{SILO[1]} --name rocket-silo --inventory rocket_silo_attached_cargo_unit'
N=[0]
def send(load,to,also=''):
    """the next rocket off the pad: `load` is [(item, count)], `also` more to wait for"""
    N[0]+=1; k=N[0]*50
    need=' and '.join(f'have {i} >= {n}' for i,n in load)
    return [f'  when made rocket-part >= {k} and {need}{also}','  at +25s']+[f'  carry {i} {n} in {AT}' for i,n in load]+['  at +45s',f'  game --file spider.lua launch x={SILO[0]} y={SILO[1]} platform={to}']
def hub(name,also=''):
    """a rocket that opens a platform"""
    N[0]+=1; k=N[0]*50
    return [f'  when made rocket-part >= {k} and have space-platform-starter-pack >= 1{also}','  at +25s',f'  carry space-platform-starter-pack 1 in {AT}',f'  game --file platform.lua create name={name}','  at +45s',f'  game --file platform.lua launch name={name} x={SILO[0]} y={SILO[1]}']
def ship(bill,to): return [q for l in loads(bill) for q in send(l,to)]
