from kit import *
def refused(what,f):
    try: f()
    except KitError as e: print('refused  ',what,'->',str(e)[:150]); return
    print('ALLOWED  ',what)
refused('pair of tracks against one track',lambda:Net().add('a',straight2()).mate('a.E','b',stub('A'),'P'))
refused('port that is not there',lambda:Net().add('a',straight2()).mate('a.E','b',straight2(),'Q'))
refused('two modules on one spot',lambda:Net().add('a',tee1()).mate('a.W','b',straight1(),'W').add('c',straight1(),0,-24,0).finish())
refused('crossing track',lambda:Net().add('a',straight1(20)).add('b',straight1(20),1,20,-20).finish())
refused('shifted by one rail pair',lambda:Net().add('a',straight2()).add('b',straight2(),0,28,4).finish())
N=Net().add('a',straight2()).add('b',straight2(),0,28,0); T=N.finish(); print('joined unasked, ports facing:',N.kisses)
