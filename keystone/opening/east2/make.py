"""make_plan.py's `east` mode run over this folder instead of east/:  python3.12 keystone/opening/east2/make.py 110m
Writes east2/works.plan and leaves east/ alone."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OP = os.path.dirname(HERE)
path = os.path.join(OP, "make_plan.py")
src = open(path).read().replace('os.path.join(HERE, "east")', 'os.path.join(HERE, "east2")').replace('"east/east.plan"', '"east2/works.plan"')
sys.argv = [path, sys.argv[1] if len(sys.argv) > 1 else "110m", "east"]
sys.path.insert(0, HERE)
exec(compile(src, path, "exec"), {"__file__": path, "__name__": "__main__"})
