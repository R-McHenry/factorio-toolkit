"""subset.py LAYOUT OUT KIND X0,Y0,X1,Y1: the entities of one kind in a box of a layout, as a layout of their own"""
import sys
from tern import *
def subset(name,out,kind,box):
    l=read_layout(f'out/{name}.fkp'); x0,y0,x1,y1=box
    own={k:e for k,e in l.entities.items() if e.name==kind and x0<=l.xy(e)[0]<=x1 and y0<=l.xy(e)[1]<=y1}
    m=l._replace(entities=own,wires=()); write_layout(m,f'out/{out}.fkp'); return len(own)
if __name__=='__main__': print(subset(sys.argv[1],sys.argv[2],sys.argv[3],tuple(map(int,sys.argv[4].split(',')))))
