"""Disassemble a PDB function with call targets and RIP-relative operands named.

    python -m fkrender.disasm Game::postUpdate [--around 0xdc5fd] [--max 400]
"""
import re
import sys

import capstone
import pefile

from .pdb import EXE, Pdb


def disasm(p, pe, rva, size, around=None, window=40):
    data = pe.get_data(rva, size)
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    lines = []
    for ins in md.disasm(data, rva):
        note = ""
        m = re.search(r"\[rip ([+-]) (0x[0-9a-f]+)\]", ins.op_str)
        tgt = None
        if m:
            tgt = ins.address + ins.size + (int(m.group(2), 16) * (1 if m.group(1) == "+" else -1))
        elif ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
            tgt = int(ins.op_str, 16)
            if rva <= tgt < rva + size:
                tgt = None
        if tgt is not None:
            s = p.at(tgt)
            if s:
                note = f"  ; {s[0]}" + (f"+{s[1]:#x}" if s[1] else "")
        lines.append((ins.address, f"{ins.address:8x}: {ins.mnemonic:6} {ins.op_str}{note}"))
    if around is not None:
        lines = [l for l in lines if abs(l[0] - around) < window * 4]
    return [l[1] for l in lines]


def main():
    name = sys.argv[1]
    around = None
    if "--around" in sys.argv:
        around = int(sys.argv[sys.argv.index("--around") + 1], 16)
    p = Pdb()
    pe = pefile.PE(EXE, fast_load=True)
    for rva, size, _, n in p.find(name):
        if n == name:
            print(f"== {n} @ {rva:#x} size {size}")
            print("\n".join(disasm(p, pe, rva, size, around)))


if __name__ == "__main__":
    main()
