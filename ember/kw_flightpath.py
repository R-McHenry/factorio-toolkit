"""Release launch and isotope construction directly from the live plan.
Call integrate(text) in the plan builder. Run the separate checker for the
research queue, ground geometry and transport verification.
"""
from pathlib import Path

PROGRAM = '''# The queue is empty after bulk inserters. Keep purple and yellow consumers
# behind the first silo. Do not let a purple-only unlock stall a trigger.
[
  when research bulk-inserter
  research research-speed-1 research-speed-2 research-speed-3 production-science-pack utility-science-pack flammables
  when research research-speed-2
  research rocket-fuel rocket-silo
  when research production-science-pack
  research solar-energy repair-pack
]
[
  when research rocket-silo and research uranium-processing
  research nuclear-power
]
[
  when research space-science-pack
  research space-platform-thruster logistic-system planet-discovery-vulcanus
]
[
  when research planet-discovery-vulcanus and made production-science-pack >= 850
  research logistics-3 automation-3
]
[
  when research nuclear-power and made production-science-pack >= 50
  research nuclear-fuel-reprocessing
]
[
  when research rocket-silo and made utility-science-pack >= 150
  research worker-robots-speed-3
]
'''

GROUND = '''# Launch services. Existing rows and relays provide power and construction.
[
  when done midHall and done eastClaim
  dockBins: paste kw_flightpath_docks.fkp @0,0 ghosts strict
  wire @360,125 small-electric-pole @360,119 small-electric-pole copper
]
[
  when done plateFeeds
  dockWire: paste kw_flightpath_wire.fkp @0,0 ghosts strict
  wire @295,191 small-electric-pole @298,193 small-electric-pole copper
]
[
  when done school and done extraRed and done secondOre
  dockOre: paste kw_flightpath_stock.fkp @0,0 ghosts strict
  wire @249,0 small-electric-pole @246,0 small-electric-pole copper
  wire @228,105 small-electric-pole @226,108 small-electric-pole copper
]
[
  when done midHall and research concrete
  dockPaving: paste kw_flightpath_paving.fkp @0,0 ghosts strict
  wire @273,108 small-electric-pole @276,108 small-electric-pole copper
]
[
  when done plateFeeds
  dockRamp: paste kw_flightpath_ramp.fkp @0,0 ghosts strict
]
[
  when done header and done shore and research advanced-oil-processing
  dockRefining: paste kw_flightpath_refine.fkp @0,0 ghosts strict
  wire @171,146 small-electric-pole @169,145 small-electric-pole copper
  wire @171,152 small-electric-pole @174,151 small-electric-pole copper
]
[
  when done sulfurDrop and done shore and done midHall
  dockHoses: paste kw_flightpath_hoses.fkp @0,0 ghosts strict
]
# The four feed bins are ordinary steel chests. Construction robots can make
# these finite deliveries before requester chests become craftable.
[
  when built dockBins and done processors
  carry processing-unit 200 in @359,103
  carry electric-engine-unit 200 in @359,105
  carry pipe 100 in @359,108
]
[
  when built dockBins and done structures
  carry low-density-structure 240 in @359,111
]
[
  # First access to the mixed belt goes to the silo. Reserve smaller bills
  # separately so that a second silo cannot take the last boards.
  when built midRocketSilo
  carry processing-unit 20 in @310,108
  carry processing-unit 10 in @316,108
  when made space-platform-foundation >= 40
  carry space-platform-foundation 40 in @310,108
  when made space-platform-starter-pack >= 1
  decon 308,108,308,108
]
[
  when built midSpacePlatform
  carry processing-unit 15 in @328,108
  carry electric-engine-unit 24 in @328,108
  carry electric-engine-unit 30 in @334,108
]
[
  when built midSpacePlatformThruster
  carry processing-unit 10 in @340,108
  carry electric-engine-unit 5 in @340,108
]
[
  when built dockBins and made rocket-silo >= 1
  carry electric-engine-unit 200 in @359,105
  carry processing-unit 200 in @359,103
  carry pipe 100 in @359,108
]
'''

def integrate(text):
    if 'dockBins: paste kw_flightpath_docks.fkp' in text:
        return text
    def change(old,new):
        nonlocal text
        if text.count(old)!=1:
            raise ValueError((old,text.count(old)))
        text=text.replace(old,new)
    for old,new in [('kw_metalway','metal'),('kw_sour','sour'),('kw_crude','crude')]:
        change('paste '+old+'.fkp ','paste kw_flightpath_'+new+'.fkp ')
    change('[\n  when research production-science-pack and research lubricant\n  research logistics-3\n]\n','')
    start=text.index('# Beyond the starter.')
    end=text.index('\n]',text.index('  research space-platform-thruster ',start))+3
    text=text[:start]+PROGRAM+text[end:]
    # The additional requester chests cannot be made until space research.
    # The original steel requester has already been assigned to the new labs.
    text=text.replace('when built facultyDesk or research logistic-system','when research logistic-system and free requester-chest >= 1')
    change('when done blueBay and done bluePort\n  at 124m01s','when done blueBay and done bluePort')
    change('when done midHall\n  at 124m01s\n  eastClaim:', 'when done midHall\n  eastClaim:')
    change('when done eastClaim and done batteryLine and done processors and research fluid-handling','when done eastClaim and done batteryLine and done chipAcid and research fluid-handling')
    change('when built midFluidHandling and have engine-unit >= 1 and have steel-plate >= 1 and have pipe >= 1','when built midFluidHandling')
    change('when done launchPads and done processors and done propellant and done alloy and stands rocket-silo','when done launchPads and done processors and done propellant and done alloy')
    change('when research rocket-silo and stands rocket-silo and have space-platform-starter-pack >= 1','when research rocket-silo')
    change('when research planet-discovery-vulcanus and built orbitScience and (research logistic-system or have space-science-pack >= 500)','when research planet-discovery-vulcanus and built orbitScience')
    change('# Keep the white line until the last queued white technology has its packs.', '# Refit as soon as Vulcanus is discovered. Logistics is already funded.')
    change('when research space-platform-thruster\n  hull:', 'when research space-science-pack\n  hull:')
    change('# Automatic silo resupply',GROUND+'# Automatic silo resupply')
    return text

if __name__=='__main__':
    print(integrate(Path('kilnway.plan').read_text()),end='')
