"""speed modules for makers that stand: a paste of the same machines with two modules each asks robots to put them in"""
from tern import *; import re
IT=""" items='[{"id":{"name":"speed-module"},"items":{"in_inventory":[{"inventory":4,"stack":0},{"inventory":4,"stack":1}]}}]'"""
IT3=IT.replace('{"inventory":4,"stack":1}','{"inventory":4,"stack":1},{"inventory":4,"stack":2}')
def mods(tag,parts,recipe,kind='assembling-machine-2',IT=IT):
    o=[]
    for p in parts:
        for l in open(f'out/{p}.fkp',encoding='utf-8'):
            if l.startswith('e ') and kind in l and f'recipe={recipe}' in l and 'items=' not in l: o.append(re.sub(r'^e \S+',f'e m{len(o)}',l.rstrip())+IT)
    open(f'out/{tag}.fkp','w',encoding='utf-8',newline='\n').write(f'fkp 3 {tag}\n'+'\n'.join(o)+'\n'); read_layout(f'out/{tag}.fkp'); print(tag,len(o))
mods('m_adv',['b_blue2'],'advanced-circuit'); mods('m_eng',['b_blue2'],'engine-unit'); mods('m_blue',['b_packs2'],'chemical-science-pack'); mods('m_lds',['b_pu'],'low-density-structure')
mods('m_plast',['b_oil','b_ref'],'plastic-bar','chemical-plant',IT3)
mods('m_found',['b_heavy'],'space-platform-foundation'); mods('m_pu',['b_pu'],'processing-unit'); mods('m_plast2',['b_rparts'],'plastic-bar','chemical-plant',IT3); mods('m_red2',['b_red2'],'advanced-circuit'); mods('m_fuel',['b_adv','b_rf2'],'rocket-fuel'); mods('m_fuel2',['b_rfuel'],'rocket-fuel'); mods('m_lds2',['b_rparts'],'low-density-structure'); mods('m_eeu',['b_pu'],'electric-engine-unit'); mods('m_pu',['b_pu'],'processing-unit')
# the silo's four: a sixth more parts from the same circuits
P4=IT.replace('speed-module','productivity-module').replace('{"inventory":4,"stack":1}',','.join('{"inventory":4,"stack":%d}'%i for i in (1,2,3)))
mods('m_silo',['b_silo'],'rocket-part','rocket-silo',P4); mods('m_silo2',['b_silo2'],'rocket-part','rocket-silo',P4); mods('m_pu2',['b_pu2'],'processing-unit')
# the rocket maker's two: its layout still says mines
l=[x for x in open('out/yardm.fkp',encoding='utf-8') if x.startswith('e ') and '112,45' in x and 'assembling' in x][0]
open('out/m_rock.fkp','w',encoding='utf-8',newline='\n').write('fkp 3 m_rock\n'+re.sub(r'^e \S+','e m0',l.rstrip()).replace('recipe=land-mine','recipe=rocket')+IT+'\n'); read_layout('out/m_rock.fkp'); print(open('out/m_rock.fkp').read())
