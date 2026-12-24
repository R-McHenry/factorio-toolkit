# The ship on the bench (platform-1, 12 guns, 134 t, two thrusters)
- no damage upgrades, 420 magazines aboard: 74% of the way to Vulcanus, all guns lost
- physical damage 4 + shooting speed 3, about 285 aboard (120 in guns, 140 on the belts, 25 in the hub): 80%, first loss after the last round
- so: damage 4 and 500 aboard for one trip; the two wing belts swallow 140 before the hub keeps any
- the location must be unlocked (planet-discovery) or it says state 5, no_path
- station b_orbit (2 collectors, 3 crushers, 3 assemblers): 405 space packs in 12 min, 34/min; 88 chunks (3.7 a minute each collector)
# Second ship (b_ship.fk, nets and modules)
- fuel plants fed by the crushers, a tank of each fluid that fills in orbit (12k in 25 min), furnace and one assembler making its rounds
- two engines: 190 km/s, Vulcanus in 80 s, all 16 guns lost at damage 2 after 300 magazines (at d 0.7); one engine: 130 km/s, 105 s, the same
- so about 460 magazines at damage 2, 260 at damage 4 (1.44 against 2.56 times the plain round)
- floor in the holes by tile ghosts (`floor.lua` with out/b_ship.floor), not by belts
- wire: hub to @-1,-5 fast-inserter (the bow collector's hand)
# Stations
- oxide over Nauvis: about 1.6 chunks a minute for one platform, however many collectors: 38 to 40 packs a minute. Two stations for more
- b_sta.fk (4 collectors, 4 presses with modules) makes no more than b_orbit (2 collectors, 3 plain assemblers): fly b_orbit twice
