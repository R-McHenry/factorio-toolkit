"""A stretch of spine.plan on the bench: python lab/block.py NAME writes lab/.NAME.plan from the lines between `# NAME {` and `# NAME }`.
Lines that end in `# not on the bench` are left out, and a flight is a jump."""
import re, sys, os
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name, out, on = sys.argv[1], [], False
for l in open(os.path.join(here, "spine.plan"), encoding="utf8"):
    if l.strip() == f"# {name} {{":
        on = True
    elif l.strip() == f"# {name} }}":
        break
    elif on and "# not on the bench" not in l:
        l = re.sub(r"platform\.lua go name=(\S+) to=(\S+)", r"../lab/jump.lua name=\1 to=\2", l)
        l = l.replace(" out/", " ../out/").replace(" lua/", " ../lua/").replace("--file ../lab", "--file ../lab")
        out.append(l)
open(os.path.join(here, "lab", f".{name}.plan"), "w", newline="\n").write("[\n" + "".join(out) + "]\nend +" + (sys.argv[2] if len(sys.argv) > 2 else "4h") + "\n")
print(len(out), "lines")
