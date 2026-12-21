# Reserve four replacement bins before switching to long inserters.
[
  recipe @-4,2 assembling-machine-1 iron-chest
  carry iron-plate 32 in @-4,2
  at 92m
  when have iron-chest >= 1 and built motors
  # Prime one burn before replacing the box. Keep the thermostat and loader.
  carry uranium-fuel-cell 1 in @-12,-11 --inventory fuel
  at +35s
  decon -16,-11,-16,-11
  at +25s
  swarmFuel: paste braidbin.fkp @0,0 ghosts strict
  when built swarmFuel
  carry uranium-fuel-cell 72 in @-16,-11
]
# Preserve the four frame presses. Feed the two original finishers from the west.
[
  at 93m05s
  hatchery: paste kw_hatchery_boards.fkp @0,0 ghosts strict
  hatchJoin: paste kw_hatchery_join.fkp @0,0 ghosts strict
  wire @-58,11 small-electric-pole @-53,8 small-electric-pole copper
  wire @-21,6 small-electric-pole @-19,10 small-electric-pole copper
]
[
  when built hatchDesk
  hatchTip: paste kw_hatchery_tip.fkp @0,0 ghosts strict
]
[
  at 99m20s
  request @-19,1 requester-chest battery=14 steel-plate=7 electric-engine-unit=6 electronic-circuit=36
  # The quarry and turret shops get their output chests first.
  at 111m
  swarmMotor: paste kw_longs.fkp @-14,-27 ghosts strict
]
