"""M2: the works for the raid. Compiled on M1's base; M4 keeps off it."""
from base import *
ent("m2_ports", ["a: roboport 146,118", "b: roboport 146,164"])
ent("m2_tap", ["splitter 106,127 S", "splitter 158,88 S"])      # the second lends the works' iron belt what its full neighbour cannot get rid of
if __name__ == "__main__":
    district("m2", box=(104, 74, 172, 196), stands=Stands("m1.json"), keep=reserved("m3_long", "m4", "m4_coal_tap", "l1_labs", "l1_labs_frame"), research=["logistics", "automation-2"], parts={"m2_ports": ["ports"], "m2": []})
    # plates for the turrets, before R1's copper line stands: a hand on the bus's copper at 60,95
    open(os.path.join(OUT, "m2_copper.fkp"), "w").write('fkp 3 m2_copper\ne h inserter 60,94 S connect_to_logistic_network=true logistic_condition=\'{"comparator":"<","constant":400,"first_signal":{"name":"copper-plate","type":"item"}}\'\ne c passive-provider-chest 60,93\n')
