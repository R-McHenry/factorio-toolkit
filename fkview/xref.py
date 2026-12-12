"""Direct call sites (E8 rel32) and RIP-relative references in factorio.exe's .text.

    python -m fkrender.xref callers RenderUtil::takeScreenshots
    python -m fkrender.xref refs  <data symbol>

Each hit is named by the function containing it (from the PDB). Indirect calls (vtables,
std::function) are not found.
"""
import sys

import numpy as np
import pefile

from .pdb import EXE, Pdb


class Text:
    def __init__(self, exe=EXE):
        pe = pefile.PE(exe, fast_load=True)
        s = next(s for s in pe.sections if s.Name.rstrip(b"\0") == b".text")
        self.rva0 = s.VirtualAddress
        self.data = np.frombuffer(s.get_data(), dtype=np.uint8)
        self.pe = pe

    def _rel32_targets(self, opcode_len, prefix):
        d = self.data
        n = len(d) - opcode_len - 4
        mask = np.ones(n, dtype=bool)
        for k, b in enumerate(prefix):
            mask &= d[k:n + k] == b
        pos = np.nonzero(mask)[0]
        rel = d[pos + opcode_len].astype(np.int64) | (d[pos + opcode_len + 1].astype(np.int64) << 8) \
            | (d[pos + opcode_len + 2].astype(np.int64) << 16) | (d[pos + opcode_len + 3].astype(np.int64) << 24)
        rel = np.where(rel >= 2**31, rel - 2**32, rel)
        return pos, self.rva0 + pos + opcode_len + 4 + rel

    def callers(self, target_rva):
        pos, tgt = self._rel32_targets(1, [0xE8])
        return [int(self.rva0 + p) for p in pos[tgt == target_rva]]

    def jumps_to(self, target_rva):
        pos, tgt = self._rel32_targets(1, [0xE9])
        return [int(self.rva0 + p) for p in pos[tgt == target_rva]]

    def riprefs(self, target_rva):
        """mov/lea reg, [rip+X] with REX.W (48/4C 8B|8D modrm with mod=00 rm=101)."""
        hits = []
        d = self.data
        for rex in (0x48, 0x4C):
            for op in (0x8B, 0x8D, 0x89):
                n = len(d) - 7
                m = (d[:n] == rex) & (d[1:n + 1] == op) & ((d[2:n + 2] & 0xC7) == 0x05)
                pos = np.nonzero(m)[0]
                rel = d[pos + 3].astype(np.int64) | (d[pos + 4].astype(np.int64) << 8) \
                    | (d[pos + 5].astype(np.int64) << 16) | (d[pos + 6].astype(np.int64) << 24)
                rel = np.where(rel >= 2**31, rel - 2**32, rel)
                tgt = self.rva0 + pos + 7 + rel
                hits += [int(self.rva0 + p) for p in pos[tgt == target_rva]]
        return sorted(hits)


def main():
    kind, name = sys.argv[1], sys.argv[2]
    p = Pdb()
    t = Text()
    if kind == "callers":
        rvas = [h[0] for h in p.find(name) if h[3] == name]
        for r in rvas:
            sites = t.callers(r) + t.jumps_to(r)
            print(f"{name} @ {r:#x}: {len(sites)} direct sites")
            for s in sites:
                print(f"  {s:#x}  in {p.at(s)}")
    elif kind == "refs":
        hits = [h for h in p.find(name, functions_only=False) if h[3] == name]
        for h in hits:
            sites = t.riprefs(h[0])
            print(f"{name} @ {h[0]:#x}: {len(sites)} rip refs")
            for s in sites[:60]:
                print(f"  {s:#x}  in {p.at(s)}")


if __name__ == "__main__":
    main()
