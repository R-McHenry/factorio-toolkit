"""Build-script recipes: Python that uses only ``fk.api`` (B18, B22), for a player's build script to
import or copy. Nothing here is part of the toolkit; each module is an ordinary script.

    from scripts.alone import alone
    from scripts.netedit import insert, split_to_chest, net_to_chests, chests_to_net, merge_nets
    from scripts.checks import isotropy, golden_write, golden_compare
    from scripts.hierarchy import route_hierarchy
    from scripts.bill import bill_of, added, raw_cost, item_value, as_filters, payback, tech_total
    from scripts.capital import score
    from scripts.quality import one_craft, recycling_loop

See ``scripts/README.md``.
"""
