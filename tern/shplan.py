import sys
F=open('C:/fk/tern/out/b_ship.floor').read()
open('C:/fk/tern/ship.plan','w').write(f"""from s1
[ at +1s
  game --file givehub.lua
  game --file unpause.lua
  ship: paste out/b_ship.fkp @0,0 ghosts on platform-1
  game --file floor.lua platform-1 {F}
  when built ship or time >= 1h40m
  wire @0,0 space-platform-hub @-1,-5 fast-inserter red on platform-1
  game --file hub.lua
]
end +{sys.argv[1]}
""")
