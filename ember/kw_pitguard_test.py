"""Run the observed western swarm against the real pit and its FK mine layout."""
from pathlib import Path
import json
from fk.api import Oracle, read_layout


def fixture(guarded):
    site=read_layout('kw_westmill_pit.fkp')
    site=site.with_entities(add=[site.entity(k,e.name,*site.xy(e),site.dir(e),(('resource','iron-ore'),))
                                  for k,e in site.entities.items() if e.name=='electric-mining-drill'])
    if not guarded:return site
    mines=read_layout('kw_pitguard.fkp')
    return site.with_entities(add=[site.entity('screen/'+k,e.name,*mines.xy(e))
                                   for k,e in mines.entities.items()])


# Tiles of the 171 attackers observed at tick 928800 on Nauvis. Keep the
# original enumeration order for the collision search, even off this machine.
APPROACH=(
    (-180,67), (-186,68), (-180,71), (-178,71), (-176,71), (-174,71), (-171,71), (-175,73), (-173,72),
    (-173,73), (-171,73), (-171,73), (-170,73), (-169,72), (-167,73), (-167,72), (-166,73), (-164,73),
    (-163,73), (-182,74), (-179,75), (-177,74), (-176,75), (-175,75), (-174,74), (-173,75), (-173,74),
    (-171,75), (-171,74), (-170,74), (-169,75), (-168,74), (-168,75), (-167,75), (-166,75), (-166,74),
    (-166,74), (-165,74), (-165,74), (-165,75), (-163,74), (-164,75), (-164,74), (-163,75), (-163,75),
    (-161,74), (-162,74), (-162,75), (-162,75), (-161,75), (-162,74), (-161,75), (-161,75), (-161,75),
    (-159,75), (-160,75), (-159,74), (-159,74), (-160,75), (-160,75), (-160,74), (-160,74), (-159,75),
    (-160,75), (-159,74), (-160,75), (-179,76), (-180,76), (-177,76), (-177,77), (-175,77), (-175,76),
    (-173,76), (-173,77), (-172,76), (-172,77), (-172,77), (-170,76), (-170,77), (-170,76), (-167,77),
    (-168,77), (-168,76), (-168,76), (-168,77), (-167,77), (-167,76), (-165,76), (-166,76), (-166,77),
    (-166,77), (-165,77), (-164,76), (-164,77), (-163,77), (-163,77), (-163,76), (-161,77), (-162,77),
    (-162,76), (-162,76), (-162,77), (-161,76), (-161,77), (-161,76), (-161,76), (-161,76), (-161,76),
    (-161,76), (-161,76), (-161,76), (-161,76), (-161,76), (-161,76), (-161,77), (-161,76), (-161,76),
    (-161,77), (-160,77), (-160,77), (-159,77), (-159,77), (-158,76), (-175,79), (-174,78), (-173,79),
    (-172,78), (-171,79), (-170,78), (-169,79), (-168,78), (-168,79), (-167,78), (-165,78), (-166,79),
    (-165,78), (-164,79), (-163,78), (-162,78), (-161,78), (-160,78), (-160,78), (-159,78), (-174,83),
    (-172,82), (-170,82), (-167,82), (-166,83), (-164,83), (-163,83), (-161,83), (-162,83), (-160,83),
    (-160,83), (-172,84), (-170,85), (-169,84), (-168,85), (-167,84), (-165,84), (-164,84), (-162,85),
    (-161,85), (-162,84), (-161,84), (-161,84), (-161,85), (-161,84), (-161,84), (-161,84), (-161,84),
)


def positions():
    path=Path('../.game/ember/plays/kw_westscience300.at-258.enemies.json')
    if path.exists():
        wave=tuple((x,y) for x,y,n in json.loads(path.read_bytes())
                   if -210<x<-110 and 30<y<130 and n=='small-biter')
        assert wave==APPROACH
    assert len(APPROACH)==171
    return [(x-20,y) for x,y in APPROACH]


LUA="""local s=game.get_surface('oracle')
local function read()
  local out={enemies=s.count_entities_filtered{type='unit',force='enemy'}}
  for _,n in pairs({'small-electric-pole','transport-belt','electric-mining-drill','land-mine'}) do
    out[n]=s.count_entities_filtered{name=n,force='oracle'}
  end
  rcon.print(helpers.table_to_json(out))
end
"""


def run(guarded):
    xy=positions()
    with Oracle(name='kw-west-screen',research='none') as lab:
        lab.paste(fixture(guarded))
        lab.advance(6*60)
        # Give the leading units a short run into the armed screen. The survey
        # gives whole tiles, so find an open position near each group member.
        wave=','.join('{%s,%s}'%(x,y) for x,y in xy)
        start=json.loads(lab._send(LUA+"""
        for _,q in ipairs({"""+wave+"""}) do
          local p=s.find_non_colliding_position('small-biter',q,12,0.25)
          local u=s.create_entity{name='small-biter',force='enemy',position=p}
          u.commandable.set_command{type=defines.command.attack_area,destination={-149,77},
            radius=15,distraction=defines.distraction.by_enemy}
        end
        read()"""))
        print('Start',guarded,start,flush=True)
        assert start['electric-mining-drill']==20 and start['enemies']==171
        assert start['land-mine']==(76 if guarded else 0)
        lab.advance(60*60)
        stop=json.loads(lab._send(LUA+'read()'))
        print('One minute',guarded,stop,flush=True)
        return stop


if __name__=='__main__':
    guarded=run(True)
    bare=run(False)
    assert bare['electric-mining-drill']<guarded['electric-mining-drill']
    assert guarded['enemies']==0 and guarded['electric-mining-drill']==20
