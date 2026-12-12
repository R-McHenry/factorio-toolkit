"""The build of games/nauvis (written from its .fkb when the .fkb format went).

It reads source and writes layouts; fk diff and fk apply hold what it wrote against a
game."""
import sys

from fkcore.build import *  # noqa: F403 - the steps


def build(game, fresh=False):
    d = read_surface(game, 'nauvis', fresh=fresh, unread={'hand': 'fast-inserter',
                     'pole': 'medium-electric-pole'})
    d = stop_on(d, 'invariant')
    d = read_terrain(d, 'none')
    d = run_models(d)
    d = elaborate(d)
    d = size(d)
    d = report_rates(d)
    d = place(d)
    d = route(d, only='stale', effort='normal', group_budget=10, ug='yellow')
    d = cover_power(d, pole='medium-electric-pole')
    d = cover_robots(d, 'logistic')
    d = floorplan(d, bridge_power=True)
    d = checks(d)
    d = report_bom(d)
    d = write_layout(d)
    return d


if __name__ == "__main__":
    build(sys.argv[1], fresh="--fresh" in sys.argv[2:])
