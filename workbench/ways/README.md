# Ways: machines, modules, beacons and quality in Space Age (2.1.28)

What a planner needs to choose a machine, its quality, its modules and its beacons, and what each choice costs.
Marks: **G** measured in the game, **D** read from the game's prototypes, **C** computed from those, **A** assumed.

## Rules

- A bonus is: built-in + modules + profile(n) x sum over beacons of (1.5 + 0.2 x level) x its modules. Level is 0, 1, 2, 3, 5. Speed = base x (1, 1.3, 1.6, 1.9, 2.5) x (1 + speed bonus). 300 random machine, module and beacon combinations differ from the game by at most 0.0008 (**G**, `combos.py`).
- profile(n) is about 1/sqrt(n) and counts every beacon in reach, whatever its quality, and even one with no modules in it (**G**). An unpowered beacon still counted for nothing in the one case tried (**G**).
- Beacons do pass on the quality penalty of speed modules, though the beacon's list of allowed effects does not name quality (**G**).
- A better machine draws no more power, so power a product falls with its speed. A better beacon draws less: 480 kW normal, 80 kW legendary (**D**; power of 6 set-ups **G**).
- Module effects are not rounded to whole percent. A better module has a bigger benefit and the same penalty (**D**, **G**).
- Quality: the machine's chance is for one step up, then a tenth for each further step, stopping at the best quality unlocked. Without the technology nothing rolls. Checked on 147,000 gears, 330,000 circuits and 440,000 recycled plates; chi-squared 3.5, 2.3, 2.6 on 4 degrees (**G**, `roll.py`).
- Productivity stops at +300% (**G**). The built-in +50% of an EM plant also applies to recipes that take no productivity modules, such as modules and EM plants (**G**, `extra.py`).
- Quality modules work in mining drills. A better drill is no faster but uses up less ore (**G**).
- The rocket silo's `energy_usage` says 250 kW; working, it is listed at 3.99 MW (**D**, not metered).
- One beacon reaches 12 assemblers, 8 EM plants or 8 foundries. Rows with beacons on both sides give 8, 8 and 8.67 a machine; a lone machine takes 12, 12 and 16 (**G**, `layouts.py`).

## Prices

`cost.py` is a linear program over every recipe, input quality, machine and module fill, with recycling. The price of an item is raw items, plus machines and modules written off over 10 hours, plus energy at the price of coal. `dice.py` rolls the plain craft-and-recycle loop separately: it costs 3 to 17% more than the program's plan, never less.

Stages: *early* quality-1 modules, up to rare; *middle* normal quality-3, up to epic; *unlock* legendary just learned, still normal quality-3; *late* legendary quality-3 modules and machines.

![Price by quality](cost.png)

## Which quality of machine

![Best quality by energy price and hours](best.png)

`study.py` holds the full answer in `study.json`. "Hours" means hours of running over which everything is written off.

## Files

| File | What |
|---|---|
| `ways.py` | `ways(recipe, stage('late'))`: the ways no other beats. `column(w)`: flows, watts, stock held, tiles. `cheapest(...)`: the best way at given prices, for a planner that asks for new columns. `supported(W)`: those a linear program with fixed prices could choose |
| `demo.py` | the above in a small program with a fixed stock; 13 rounds of new columns until none helps |
| `rules.py`, `static.json`, `recipes.json` | the formula and the game's figures |
| `cost.py`, `prices.py`, `sun.py` | prices at each stage |
| `table.py` | the frontiers: `table-middle.out`, `table-late.out`, `frontier-*.json` |
| `save.py`, `study.py`, `regret.py` | payback study; what the coarse frontier loses (at most 0.42%) |
| `front.c` | the filter; build with `gcc -O3 -march=native -shared -fPIC front.c -o front.so` |

## Limits

- Prices ignore shipping between planets, spoilage, belts, inserters, research bonuses and mining productivity. Lava and water are free, so things cast from lava look very cheap in raw items.
- Energy at the price of coal is 0.25 raw items a MJ. Sun is a panel with 0.84 of an accumulator giving 42 kW on Nauvis (**A**, not measured here).
- A machine is held to two belts (four when ringed) and one inserter a tile on two sides. Inserter rates with all research are **G**; how much of that each stage has, and the belt rates (30, 120, 240 items a second), are **A**.
- A biochamber's nutrients are priced as if they were electric energy.
- A module fill holds at most one sort and quality each of speed, productivity and efficiency modules, and all beacons round a machine are alike.
