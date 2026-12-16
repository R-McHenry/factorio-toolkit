# The `tinj` branch

Our copy of `fk` (C:\fk, branch `main`) for thought-injector. It differs in one thing: a
cheating detector. Lua that gets into the game through a value is left to run, and recorded in
`fk.game.link.INJECTED`; thought-injector then scores the episode 0.

Watched: `link.lua_text` (a value spliced into another) and `PlannerGame.save` (a quote in the
name). A new place where a value is written into Lua without `link.q` needs the same line.

Take in new work from `main`:

    git fetch origin && git rebase origin/main

Deploy: see thought-injector's PLAYBOOK.md.
