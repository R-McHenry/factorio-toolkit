# Reuse the fuel requester. The first ten long arms are already underway.
[
  at 93m30s
  recipe @-4,2 assembling-machine-1 iron-chest
  carry iron-plate 8 in @-4,2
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
# Three frame machines and a finisher share the same requester.
[
  at 99m20s
  decon -30,-5,-26,-5
  decon -30,1,-26,1
  decon -28,-3,-28,-3
  decon -28,-1,-28,-1
  turn @-25,1 transport-belt W
  turn @-25,0 transport-belt S
  turn @-25,-1 transport-belt S
  turn @-25,-2 transport-belt S
  turn @-25,-3 transport-belt S
  turn @-25,-4 transport-belt S
  turn @-25,-5 transport-belt S
  recipe @-22,1 assembling-machine-2 construction-robot
  turn @-24,1 inserter W
  swarmWing: paste kw_foundryarms_belt.fkp @0,0 ghosts strict
  request @-19,1 requester-chest battery=14 steel-plate=7 electric-engine-unit=6 electronic-circuit=24
  # The quarry and turret shops get their output chests first.
  at 111m
  swarmMotor: paste kw_longs.fkp @-14,-27 ghosts strict
]
