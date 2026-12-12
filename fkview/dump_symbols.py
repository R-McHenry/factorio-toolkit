"""Dump every public/function symbol of factorio.exe from factorio.pdb to a TSV.

Uses the system dbghelp.dll through ctypes; no extra packages. Output columns:
rva (hex), size, tag, name. Symbols are undecorated (SYMOPT_UNDNAME).

    python -I dump_symbols.py [factorio.exe] [out.tsv]
"""
import ctypes
import ctypes.wintypes as wt
import sys
import time

EXE = r"C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe"

SYMOPT_UNDNAME = 0x2
SYMOPT_DEFERRED_LOADS = 0x4
SYMOPT_LOAD_LINES = 0x10
SYMOPT_FAIL_CRITICAL_ERRORS = 0x200
SYMOPT_EXACT_SYMBOLS = 0x400

MAX_NAME = 2000


class SYMBOL_INFOW(ctypes.Structure):
    _fields_ = [
        ("SizeOfStruct", wt.ULONG),
        ("TypeIndex", wt.ULONG),
        ("Reserved", ctypes.c_uint64 * 2),
        ("Index", wt.ULONG),
        ("Size", wt.ULONG),
        ("ModBase", ctypes.c_uint64),
        ("Flags", wt.ULONG),
        ("Value", ctypes.c_uint64),
        ("Address", ctypes.c_uint64),
        ("Register", wt.ULONG),
        ("Scope", wt.ULONG),
        ("Tag", wt.ULONG),
        ("NameLen", wt.ULONG),
        ("MaxNameLen", wt.ULONG),
        ("Name", wt.WCHAR * 1),
    ]


def main():
    exe = sys.argv[1] if len(sys.argv) > 1 else EXE
    out = sys.argv[2] if len(sys.argv) > 2 else "symbols.tsv"
    dbg = ctypes.WinDLL("dbghelp.dll")
    dbg.SymSetOptions.argtypes = [wt.DWORD]
    dbg.SymInitializeW.argtypes = [wt.HANDLE, wt.LPCWSTR, wt.BOOL]
    dbg.SymLoadModuleExW.argtypes = [wt.HANDLE, wt.HANDLE, wt.LPCWSTR, wt.LPCWSTR,
                                     ctypes.c_uint64, wt.DWORD, ctypes.c_void_p, wt.DWORD]
    dbg.SymLoadModuleExW.restype = ctypes.c_uint64
    CB = ctypes.WINFUNCTYPE(wt.BOOL, ctypes.POINTER(SYMBOL_INFOW), wt.ULONG, ctypes.c_void_p)
    dbg.SymEnumSymbolsW.argtypes = [wt.HANDLE, ctypes.c_uint64, wt.LPCWSTR, CB, ctypes.c_void_p]

    h = wt.HANDLE(0xF00D)  # any unique value works for a non-process session
    dbg.SymSetOptions(SYMOPT_UNDNAME | SYMOPT_FAIL_CRITICAL_ERRORS | SYMOPT_EXACT_SYMBOLS)
    import os
    if not dbg.SymInitializeW(h, os.path.dirname(exe), False):
        raise OSError(ctypes.get_last_error(), "SymInitialize")
    base = 0x140000000
    t0 = time.time()
    got = dbg.SymLoadModuleExW(h, None, exe, None, base, 0, None, 0)
    if not got:
        raise OSError(ctypes.get_last_error(), "SymLoadModuleEx")
    print(f"loaded at {got:#x} in {time.time()-t0:.1f}s", flush=True)

    n = [0]
    f = open(out, "w", encoding="utf-8", newline="\n")

    def cb(p, size, _):
        s = p.contents
        name = ctypes.wstring_at(ctypes.addressof(s) + SYMBOL_INFOW.Name.offset, s.NameLen)
        f.write(f"{s.Address - got:x}\t{s.Size}\t{s.Tag}\t{name.rstrip(chr(0))}\n")
        n[0] += 1
        return True

    dbg.SymEnumSymbolsW(h, got, "*", CB(cb), None)
    f.close()
    print(f"{n[0]} symbols -> {out} in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
