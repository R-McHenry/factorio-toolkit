# What Ram carries and knows; sourced by whatever flies it. A bench's stand-ins S1 and S3.
# Of the railgun rounds some 700 lie on the belts and in the guns, 300 uranium magazines and 500 rockets likewise: only the rest can be shot.
LOAD="railgun-ammo=4000 uranium-rounds-magazine=4000 rocket=12000 repair-pack=400 space-platform-foundation=1000 railgun-turret=8 gun-turret=15 rocket-turret=10 fast-transport-belt=100 inserter=50 bulk-inserter=20 cargo-bay=4 fast-underground-belt=8 fast-splitter=4"
KNOW="uranium-ammo railgun-shooting-speed-1=3 physical-projectile-damage-4 physical-projectile-damage-3 physical-projectile-damage-2 physical-projectile-damage-1 weapon-shooting-speed-1 weapon-shooting-speed-2 weapon-shooting-speed-3 weapon-shooting-speed-4 stronger-explosives-3 stronger-explosives-4 construction-robotics bulk-inserter inserter-capacity-bonus-1 inserter-capacity-bonus-2"
# The ship without launchers (ramg, ramh): uranium rounds instead of rockets; guns to damage 6 and speed 6, no railgun speed, no explosives past the way to the edge.
GLOAD="railgun-ammo=3500 uranium-rounds-magazine=9000 repair-pack=400 space-platform-foundation=1500 railgun-turret=8 gun-turret=30 fast-transport-belt=200 inserter=50 bulk-inserter=20 cargo-bay=6 fast-underground-belt=8 fast-splitter=4"
GKNOW="uranium-ammo physical-projectile-damage-6 physical-projectile-damage-5 physical-projectile-damage-4 physical-projectile-damage-3 physical-projectile-damage-2 physical-projectile-damage-1 weapon-shooting-speed-1 weapon-shooting-speed-2 weapon-shooting-speed-3 weapon-shooting-speed-4 weapon-shooting-speed-5 weapon-shooting-speed-6 construction-robotics bulk-inserter inserter-capacity-bonus-1 inserter-capacity-bonus-2"
# raml: the new bow with ram's launchers behind it
LLOAD="railgun-ammo=4000 uranium-rounds-magazine=4500 rocket=12500 repair-pack=600 space-platform-foundation=3500 railgun-turret=14 gun-turret=60 rocket-turret=30 stone-wall=1000 fast-transport-belt=400 inserter=100 bulk-inserter=30 cargo-bay=9 fast-underground-belt=30 fast-splitter=12"
LKNOW="$GKNOW stronger-explosives-3 stronger-explosives-4"
# ramlwp: ramlw with piercing rounds, which weigh 6 kg as plates and steel against 40 for a finished uranium magazine; and fewer spares
PLOAD="railgun-ammo=3500 piercing-rounds-magazine=6000 rocket=12000 repair-pack=300 space-platform-foundation=2500 railgun-turret=14 gun-turret=50 rocket-turret=20 stone-wall=800 fast-transport-belt=300 inserter=50 bulk-inserter=20 cargo-bay=7 thruster=4 fast-underground-belt=20 fast-splitter=8"
PKNOW="${LKNOW/uranium-ammo/military-2}"
