"""rockets off the silos: a bill packed into loads, and the plan lines that fill and send each when its silo has made it. Each silo counts its
own (`finished` on a silo is the rockets it has made)"""
from land import loads,W
SILOS=[(105,78),(116,78)]; N=[0,0]
def at_(s): x,y=SILOS[s]; return f'@{x},{y} --name rocket-silo --inventory rocket_silo_attached_cargo_unit'
def ready(s):
    # (and somebody to carry the load: an order for the silo queues behind every ghost, and with fifteen hundred of them out the pack was not aboard in four minutes, 2h54)
    N[s]+=1; x,y=SILOS[s]; return f'finished @{x},{y} >= {N[s]} and robots construction idle >= 10'
def send(load,to,also='',s=0):
    """the next rocket off a pad: `load` is [(item, count)], `also` more to wait for"""
    need=' and '.join(f'have {i} >= {n}' for i,n in load); x,y=SILOS[s]
    return [f'  when {ready(s)} and {need}{also}','  at +25s']+[f'  carry {i} {n} in {at_(s)}' for i,n in load]+['  at +110s',f'  game --file spider.lua launch x={x} y={y} platform={to}']
def hub(name,also='',s=0):
    """a rocket that opens a platform"""
    x,y=SILOS[s]
    return [f'  when {ready(s)} and have space-platform-starter-pack >= 1{also}','  at +25s',f'  carry space-platform-starter-pack 1 in {at_(s)}',f'  game --file platform.lua create name={name}']+[q for t in (45,45,60,60) for q in (f'  at +{t}s',f'  game --file platform.lua launch name={name} x={x} y={y}')]   # (tried four times: with every builder out nobody brought the pack in forty-five seconds, 2h50)
def ship(bill,to,s=0): return [q for l in loads(bill) for q in send(l,to,s=s)]
