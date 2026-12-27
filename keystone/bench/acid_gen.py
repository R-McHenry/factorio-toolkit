import os
# Writes the hand-placed pieces of the acid, lubricant, battery and robot blocks (blocks/ents/): python3.12 keystone/bench/acid_gen.py
E=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'blocks','ents','')
class Art:
    def __init__(s): s.c={}; s.l=[]
    def put(s,x,y,t):
        assert (x,y) not in s.c,(x,y,t,s.c[(x,y)]); s.c[(x,y)]=t; s.l.append(t)
    def pipe(s,*cells):
        for x,y in cells: s.put(x,y,f"pipe {x},{y}")
    def ptg(s,x,y,d): s.put(x,y,f"pipe-to-ground {x},{y} {d}")
    def belt(s,x,y,d): s.put(x,y,f"fast-transport-belt {x},{y} {d}")
    def ug(s,x,y,d,end): s.put(x,y,f"fast-underground-belt {x},{y} {d} ug={end}")
    def run(s,x0,x1,y,d): 
        for x in range(x0,x1+1): s.belt(x,y,d)
    def hand(s,x,y,d,k="fast-inserter",name=""): s.put(x,y,f"{name}{k} {x},{y} {d}")
    def long(s,x,y,d): s.hand(x,y,d,"long-handed-inserter")
    def pole(s,x,y): s.put(x,y,f"medium-electric-pole {x},{y}")
    def split(s,x,y,d,other): s.put(x,y,f"fast-splitter {x},{y} {d}"); s.c[other]='split'
    def write(s,name,head):
        open(E+name+".ent","w").write("# "+head+"\n"+"\n".join(s.l)+"\n")
# acid segment 6 x 11
a=Art()
a.pipe(*[(x,0) for x in range(6)]); a.run(0,5,2,"E"); a.run(0,5,8,"E")
for x in (1,2,3): a.hand(x,3,"N")
a.hand(2,7,"S")
a.ptg(4,1,"N"); a.ptg(4,3,"S"); a.pipe((4,4),(4,5),(4,6))
a.pipe((0,4),(0,5),(0,6)); a.ptg(0,7,"N"); a.ptg(0,9,"S"); a.pipe(*[(x,10) for x in range(6)])
a.pole(0,3); a.pole(4,7)
a.write("acid_seg","one acid segment (6 x 11): water row 0, sulfur row 2, iron row 8, acid out west row 10; the plant stands at 1..3, 4..6")
# lube segment 6 x 7
a=Art()
a.pipe(*[(x,0) for x in range(6)]); a.pipe((4,1),(4,2),(4,3),(4,4)); a.pipe((0,2),(0,3),(0,4),(0,5)); a.pipe(*[(x,6) for x in range(6)]); a.pole(5,3)
a.write("acid_lube","one lubricant segment (6 x 7): heavy oil row 0, lubricant out west row 6; the plant stands at 1..3, 2..4")
# battery segment 4 x 16
a=Art()
a.pipe(*[(x,0) for x in range(4)]); a.run(0,3,2,"W"); a.run(0,2,8,"E"); a.run(0,2,9,"E"); a.run(0,3,15,"W")
a.hand(1,3,"S"); a.hand(0,7,"S"); a.long(1,7,"S"); a.hand(0,10,"N"); a.long(1,10,"N"); a.hand(1,14,"N")
a.ptg(3,1,"N"); a.ptg(3,3,"S"); a.pipe((3,4),(3,5),(3,6)); a.ptg(3,7,"N"); a.ptg(3,10,"S"); a.pipe((3,11),(3,12),(3,13))
a.run(3,3,8,"E"); a.run(3,3,9,"E")
a.pole(2,3); a.pole(2,7); a.pole(2,14)
a.write("battery_seg","one battery segment (4 x 16): acid row 0, copper row 8, iron row 9, batteries out west on rows 2 (upper plant) and 15 (lower)")
a=Art()
a.pipe((0,0),(1,0)); a.run(0,1,2,"W"); a.run(0,1,8,"E"); a.run(0,1,9,"E")
a.belt(1,15,"N")
for y in (14,13,12,11): a.belt(1,y,"N")
a.ug(1,10,"N","in"); a.ug(1,7,"N","out")
for y in (6,5,4,3): a.belt(1,y,"N")
a.write("battery_head","the west head of the battery supply (2 x 16): the lower plants' belt comes up and joins the upper's from the south, one lane each")
# robots segment 11 x 14
a=Art()
a.run(0,10,0,"E"); a.run(0,10,1,"E"); a.hand(4,2,"N"); a.long(5,2,"N")
a.run(0,2,5,"W"); a.ug(3,5,"W","out"); a.ug(7,5,"W","in"); a.run(8,10,5,"W")
a.pipe(*[(x,6) for x in range(11)]); a.pipe((5,7)); a.long(4,7,"N")
a.long(1,7,"S"); a.long(9,7,"S")
a.hand(3,9,"E"); a.hand(7,9,"W")
for x in (0,8): a.hand(x,11,"S"); a.long(x+1,11,"S")
a.hand(5,11,"S")
a.run(0,10,12,"E"); a.run(0,10,13,"E")
for p in ((3,2),(3,7),(7,7),(3,11),(7,11)): a.pole(*p)
a.write("robots_seg","one robot segment (11 x 14): engines at 4..6,3..5 hand to the electric engines at 4..6,8..10, which hand to a flying frame maker on each side; rows: 0 steel, 1 gears|pipes, 5 frames out west, 6 lubricant, 12 green, 13 steel|batteries")
# robots head 24 x 17
a=Art()
a.belt(0,0,"E"); a.split(1,1,"E",(1,0)); a.c[(1,1)]=a.c[(1,1)]
a.run(2,23,0,"E")
# steel branch down column 2 to the battery belt
a.belt(2,1,"S"); a.belt(2,2,"S"); a.belt(2,3,"S"); a.ug(2,4,"S","in"); a.ug(2,8,"S","out"); a.ug(2,9,"S","in"); a.ug(2,13,"S","out"); a.belt(2,14,"S")
# battery from the west, and the two onto row 15, then up to row 13
a.run(0,1,16,"E"); a.belt(2,16,"N"); a.belt(1,15,"E"); a.run(2,21,15,"E"); a.belt(22,15,"N"); a.belt(22,14,"N"); a.belt(22,13,"E"); a.belt(23,13,"E")
a.run(0,23,12,"E")
# lubricant
for x in range(0,24):
    if x not in (7,8,9,19,20,21): a.pipe((x,6))
a.ptg(7,6,"W"); a.ptg(9,6,"E"); a.pipe((8,7)) if False else None
a.ptg(19,6,"W"); a.ptg(21,6,"E")
# iron, up column 8 between the gear and pipe makers
a.run(0,7,7,"E"); a.belt(8,7,"N"); a.belt(8,6,"N"); a.belt(8,5,"N"); a.belt(8,4,"N")
a.hand(7,4,"E"); a.hand(9,4,"W")
a.hand(5,2,"S"); a.run(5,23,1,"E")
a.hand(13,4,"W"); a.belt(14,4,"N"); a.belt(14,3,"N"); a.belt(14,2,"W"); a.belt(13,2,"N")
# frames from the east, down column 20, shared two to one
a.run(21,23,5,"W"); a.belt(20,5,"S"); a.belt(20,6,"S"); a.belt(20,7,"S")
a.split(20,8,"S",(21,8)); a.belt(20,9,"W"); a.run(18,19,9,"W"); a.belt(21,9,"S")
a.split(21,10,"S",(22,10))
a.belt(21,11,"W"); a.run(17,20,11,"W"); a.ug(16,11,"W","in"); a.ug(14,11,"W","out"); a.run(12,13,11,"W"); a.belt(11,11,"N"); a.belt(11,10,"N"); a.belt(11,9,"N")
a.belt(22,11,"E"); a.belt(23,11,"N"); a.belt(23,10,"N"); a.belt(23,9,"N"); a.belt(23,8,"N"); a.belt(23,7,"W"); a.belt(22,7,"W"); a.belt(21,7,"S")
# red circuits from the west to the logistic robot maker
a.run(0,3,10,"E"); a.belt(4,10,"N"); a.belt(4,9,"N"); a.belt(4,8,"E"); a.belt(5,8,"E")
a.hand(6,8,"W"); a.hand(10,9,"E"); a.hand(17,9,"E"); a.hand(15,11,"S")
a.hand(6,10,"E",name="l: "); a.put(5,10,"passive-provider-chest 5,10")
a.hand(13,9,"E",name="c: "); a.put(12,9,"passive-provider-chest 12,9")
for p in ((7,2),(12,2),(6,9),(10,8),(18,10),(21,2)): a.pole(*p)
a.write("robots_head","the west head of the robot supply (24 x 17): makes gears and pipes, shares the frames two to one between construction and logistic robots, and puts steel beside the batteries")
