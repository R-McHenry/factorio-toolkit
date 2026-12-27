"""Gun-turret blocks as .fkp, each turret asking for its rounds:  python3.12 turrets.py"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
def items(n):
    return "'[{\"id\":{\"name\":\"firearm-magazine\"},\"items\":{\"in_inventory\":[{\"inventory\":1,\"stack\":0,\"count\":%d}]}}]'" % n
def write(name, cells, mags=10):
    """cells: centre corners (x,y) of 2x2 turrets, world cells (a turret's anchor is its lower right cell)."""
    out = [f"fkp 3 {name}", f"inst {name} literal origin 0,0 rot 0"]
    out += [f"e {name}/e{i} gun-turret {x},{y} items={items(mags)}" for i, (x, y) in enumerate(cells)]
    open(os.path.join(HERE, name + ".fkp"), "w").write("\n".join(out) + "\n")
def block(x0, y0, nx, ny):
    return [(x0 + 2 * i, y0 + 2 * j) for i in range(nx) for j in range(ny)]
if __name__ == "__main__":
    write("t_test", block(462, -45, 2, 5))
