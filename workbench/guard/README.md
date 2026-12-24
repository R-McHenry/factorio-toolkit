# guard: does a small rail network need a deadlock guard?

A copy of `railkit`, with one network under test: `nets.hybrid(3)`, two one-track trees of three stations (A, B) joined
by a two-track link on which trains may wait. Factorio 2.1.28.

**The guard, in one sentence: a station takes a booking only while its bay is empty.** Then every train on the link has an
empty bay kept for it, so the link always clears. It is one wire at each station: the rail signal at the mouth of the bay is
read, and its `green = 1` sets the train limit of the stop. No combinator, no power. See `guard.png`.

**The game already keeps this rule by itself.** A stop goes on counting a train until the train has left the bay, not
only until it is cleared to go. The dead states listed in `railkit` need a second train booked to a bay that is still
occupied, so ordinary running does not reach them. The count is lost only when a train is switched to manual and back, its
stop is rebuilt, or a script places it. The wire covers those cases.

## Measured in the game

| Test | No guard | Guard |
|---|---|---|
| One move from dead, stations called A and B, 5 trains, all 504 | 374 locked | 0 |
| The same, 4 trains, all 144 | 0 locked | 0 |
| The same with every station named apart, 4 trains, all 144 | 144 locked | 0 |
| Named apart, 5 trains, all 504 | 504 locked | 72 |
| Ordinary running, 4 trains, 10 copies of 20 min: trips a copy | 370.9 (sd 19.6) | 371.0 (sd 19.5) |
| Ordinary running, 5 trains, the same | 317.4 (sd 3.0) | 316.6 (sd 3.2) |

- No waiting on the link (`hold=False`): 219.3 trips with 4 trains (41% fewer), 223.5 with 5 (30% fewer).
- No lock-up in ordinary running in any arm, nor when trains in their bays were switched to manual and back every 2 or 10 s.
- With stations called A and B, a train held at a signal can pick another one. That is why 4 trains free themselves.
- The 72 are states with four trains already booked to occupied bays, where each can want only one station.
- Wired after such bookings are made, the guard does not help (144 of 144 locked, named apart, 4 trains).
- Wiring only the B stations is not enough from these states (72 of 144 locked, named apart, 4 trains).
- Race: the limit follows the signal one tick later. Two trains ready 0 to 4 ticks apart for one bay: one booking each time.

## From the model

`t_truth.py` has the game's own booking rule: 0 locked states with 3, 4 or 5 trains. If trains in bays may lose their slot, 4
and 5 trains can lock; with every station wired they cannot. `t_rules.py` takes the old premise and compares rules: closing
bay exits by what circuits can see works for 4 trains, but holds everybody for ever in some states with 5, because no
circuit tells where a train is bound.

## Limits

- A train that loses its booking while on the link can still cause a lock-up; the wire does not see it.
- With the guard, a train switched to manual and back at its own station is refused that station, since it fills the bay itself.
  It goes to another of the same name, or stands until one is empty.
- One network, one train length, limit 1, no stackers. The slot was also seen to stay at a drive-through stop.
- The gate at the signals was only modelled, not built.

## Scripts

`. ./env.sh`, then `python3.12 -m fk sim start --kickoff --folder /home/user/work/guard/gamefolder` (and `sim stop` after).

| Script | What it answers |
|---|---|
| `t_slot.py`, `t_through.py` | when a station frees a slot |
| `t_facts.py`, `t_side.py` | what signals and stops report; the guard's side effect |
| `t_rules.py`, `t_truth.py` (no game) | the rules against every state |
| `t_near.py 5 shared` | the states one move from dead; `--sample 24` for a quick look |
| `t_dead.py`, `t_why.py` | the dead states themselves; the 72 explained |
| `t_ordinary.py`, `t_hands.py`, `t_race.py` | traffic; interference; late circuits |
| `draw.py guard`, `shot.js guard` | the picture |

`wire.py` lays the guard and the meters, `near.py` places states, `results/` holds the logs.
