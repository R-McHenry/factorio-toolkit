# Goal

**50 flying robot frames made, as early in game time as you can.**

The score is the game time of the first minute line of a fresh play of `game\plan\plan.sim` from
`start` by which the force has made 50 flying robot frames in all (the production statistics'
count, which `fk sim game stats` reads). Lower is better.

## What the goal is for

- **The plan goes on to the full base.** This plan and its base are the opening of a longer
  one: the same files are extended afterwards, stage by stage, to a whole base. The 50 frames
  are a waypoint on that road, a target early enough to measure and far enough to need a
  working base.
- **A clean, extendable base and plan are a large part of the work.** That means modules with
  clear ports and rates, room left where the next stage goes, a plan whose stages read as
  what they are (`[ ]` for what waits on what, `( )` for what runs together), and nothing
  that has to be torn out to grow. Clean bases have also been the fast ones in planned runs:
  a tidy plan is changed and measured quickly, and a tangled one is not.
- **A play stays under 1 h 30 min of game time from `start`.** A plan that has not reached
  the 50 frames by then is stopped there (`end 1h30m`) and changed; longer plays cost time
  and say little that a shorter one does not.
