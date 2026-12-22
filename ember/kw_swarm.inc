# Nine iron chests. Three for reactor and copper, four for coal, two for flight.
[
  recipe @-4,2 assembling-machine-1 iron-chest
  carry iron-plate 72 in @-4,2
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
  at 92m30s
  hatchery: paste kw_hatchery_boards.fkp @0,0 ghosts strict
  # Lift boards over copper until both underground ends arrive.
  wingBridge: paste kw_wingdrive.fkp @0,0 ghosts strict
  wire @-53,8 small-electric-pole @-49,5 small-electric-pole copper
  wire @-58,11 small-electric-pole @-53,8 small-electric-pole copper
  wire @-21,6 small-electric-pole @-19,10 small-electric-pole copper
]
[
  at 93m05s
  hatchJoin: paste kw_hatchery_join.fkp @0,0 ghosts strict
]
# The starter requester supplies both finishers until a west circuit batch
# is on the belt. The steel lift frees the requester needed by explosives.
[
  at 99m
  when (built hatchery and finished @-51,10 >= 48) or research logistic-robotics or (time >= 115m and research explosives and ghosts requester-chest >= 1 and have requester-chest < 1)
  request @-28,-2 requester-chest electronic-circuit=0
  at +10s
  hatchDesk: decon -28,-2,-28,-2
]
[
  when built hatchDesk
  hatchTip: paste kw_hatchery_tip.fkp @0,0 ghosts strict
]
[
  # Sixteen drills need 48 boards. Issue one batch before the frame buffer refills.
  at 95m30s
  carry electronic-circuit 48 in @28,32 --slot 2
  at 99m20s
  request @-19,1 requester-chest battery=14 steel-plate=7 electric-engine-unit=6 electronic-circuit=12
  # The quarry and turret shops get their output chests first.
  at 111m
  swarmMotor: paste kw_longs.fkp @-14,-27 ghosts strict
]
