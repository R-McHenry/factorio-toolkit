"""A look ahead on the bench: a save of the run, with all that spine.plan pastes from its ribs' block to the silo built at once and free, and then the plan's own
lines from the silo on. It shows what the late districts lack while the run itself is still hours before them. Nothing of it goes back into the run but what was learnt.
python lab/ahead.py SAVE END      SAVE: a zip in the run's saves; END: +4h; the bench is the game folder spine-survey"""
import os, re, shutil, subprocess, sys
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN, BENCH = r"C:\fk\.game\spine", r"C:\fk\.game\spine-survey"
FIRST, SILO, SHIPS = "( [ # the second half of the red circuits", "[ # the silo sends up", "# vulcanus {"
LEFT = ("guard", "pickets", "lasers", "mods_", "beacons")
fk = lambda *a: subprocess.run([sys.executable, "-m", "fk", *a], cwd=os.path.join(here, "lab"))
text = open(os.path.join(here, "spine.plan"), encoding="utf8").read()
i, j, k = text.index(FIRST), text.index(SILO), text.index(SHIPS)
now, later = [], []
for l in text[i:j].splitlines():
    s = re.sub(r"^[\s\[\](]*(\w+: )?", "", l.split("#")[0]).strip()
    if s.startswith("decon"):
        now.append(s.replace("decon", "remove", 1))
    elif s.startswith("paste") and not any(w in s for w in LEFT):
        now.append(s.replace(" ghosts", ""))
    elif s.startswith(("turn", "carry")):
        now.append(s)
for l in text[j:k].splitlines()[1:]:
    if "when built heavy" not in l:
        later.append(l)
    if "when built orbit" in l:
        later.append("      research space-platform-thruster")
plan = "from ahead\n[\n" + "\n".join("  " + s for s in now) + "\n  game --file ahead2.lua\n" + "\n".join(later) + "\n]\nend +" + sys.argv[2].lstrip("+") + "\n"
plan = plan.replace(" out/", " ../out/").replace(" lua/", " ../lua/")
open(os.path.join(here, "lab", ".ahead.plan"), "w", encoding="utf8", newline="\n").write(plan)
if __name__ == "__main__":
    B = ("--sim", "--folder", BENCH)
    fk("sim", "stop", "--folder", BENCH); fk("sim", "stop", "--folder", BENCH)
    save = sys.argv[1] if os.path.exists(sys.argv[1]) else os.path.join(RUN, "planner", "write", "saves", sys.argv[1])
    shutil.copy(save, os.path.join(BENCH, "planner", "write", "saves", "m_ahead.zip"))
    fk("sim", "start", "--folder", BENCH); fk("sim", "load", "m_ahead", "--folder", BENCH)
    fk("game", "--file", "ahead1.lua", *B)
    open(os.path.join(here, "lab", ".save.plan"), "w").write("[ save ahead ]\n")
    fk("sim", "play", ".save.plan", "--folder", BENCH)
    fk("sim", "play", ".ahead.plan", "--folder", BENCH)
