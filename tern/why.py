"""why.py OLD.plan MIN: which statement, begun by minute MIN in the record, reads differently in tern.plan"""
import sys
a=open(sys.argv[1]).read().split('\n'); b=open('tern.plan').read().split('\n')
import difflib
for l in difflib.unified_diff(a,b,lineterm='',n=1): print(l[:150])
