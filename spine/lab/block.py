"""A stretch of spine.plan on the bench: python lab/block.py NAME[,NAME] writes lab/.NAME.plan from the lines between `# NAME {` and `# NAME }`.
Lines that end in `# not on the bench` are left out."""
import sys, os, re
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALL = ["vulcanus", "fulgora", "gleba", "aquilo"]
names, out, tracks, on = sys.argv[1].split(","), [], [], False
for l in open(os.path.join(here, "spine.plan"), encoding="utf8"):
    if l.strip() in [f"# {n} {{" for n in names]:
        on = True
    elif l.strip() in [f"# {n} }}" for n in names]:
        on = False
    elif on and "# not on the bench" not in l:
        l = l.replace(" out/", " ../out/").replace(" lua/", " ../lua/")
        l = re.sub(r"platform-(\d)", lambda m: f"platform-{int(m[1]) - 1}", l)       # the bench has no lantern
        l = re.sub(r"stands radar < (\d)", lambda m: f"stands radar < {names.index(ALL[int(m[1]) - 2]) + 1}", l)         # nor a radar
        if "out/mark" in l:
            l = l.replace(" ghosts", "")                 # and nobody to build one
        (tracks if l.startswith("on ") else out).append(l)
open(os.path.join(here, "lab", f".{names[0]}.plan"), "w", newline="\n").write("from dock\n[\n" + "".join(out) + "]\n" + "".join(tracks) + "end +" + (sys.argv[2] if len(sys.argv) > 2 else "4h") + "\n")
print(len(out), "lines")
