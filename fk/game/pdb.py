"""factorio.pdb through the system dbghelp.dll: symbols, function signatures, struct layouts.

    from fk.game.pdb import Pdb
    p = Pdb()
    p.find("RenderUtil::takeScreenshot")      # [(rva, size, type_index, name)]
    print(p.signature("RenderUtil::takeScreenshot"))
    print(p.layout("ScreenshotRequest"))

Addresses are RVAs (offsets from the module base). The module is loaded at the image's
preferred base only inside dbghelp; at run time add the real base.
"""
import ctypes
import ctypes.wintypes as wt
import os

EXE = r"C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe"

SYMOPT_UNDNAME = 0x2
SYMOPT_FAIL_CRITICAL_ERRORS = 0x200
SYMOPT_EXACT_SYMBOLS = 0x400

# IMAGEHLP_SYMBOL_TYPE_INFO
TI_GET_SYMTAG, TI_GET_SYMNAME, TI_GET_LENGTH, TI_GET_TYPE, TI_GET_TYPEID = 0, 1, 2, 3, 4
TI_GET_BASETYPE, TI_GET_ARRAYINDEXTYPEID, TI_FINDCHILDREN, TI_GET_DATAKIND = 5, 6, 7, 8
TI_GET_ADDRESSOFFSET, TI_GET_OFFSET, TI_GET_VALUE, TI_GET_COUNT = 9, 10, 11, 12
TI_GET_CHILDRENCOUNT, TI_GET_BITPOSITION, TI_GET_VIRTUALBASECLASS = 13, 14, 15
TI_GET_CLASSPARENTID, TI_GET_ADDRESS, TI_GET_THISADJUST, TI_GET_UDTKIND = 18, 22, 23, 24
TI_GET_CALLING_CONVENTION = 26

TAG = {5: "Function", 7: "Data", 10: "Public", 11: "UDT", 12: "Enum", 13: "FunctionType",
       14: "Pointer", 15: "Array", 16: "BaseType", 17: "Typedef", 18: "BaseClass",
       19: "Friend", 20: "FunctionArgType", 25: "VTableShape", 26: "VTable"}
BASIC = {0: "notype", 1: "void", 2: "char", 3: "wchar_t", 6: "int", 7: "unsigned", 8: "float",
         9: "bcd", 10: "bool", 13: "long", 14: "unsigned long", 25: "currency", 26: "date",
         27: "variant", 28: "complex", 29: "bit", 30: "char16_t", 31: "char32_t", 32: "char8_t"}
CALLCONV = {0: "near_c", 1: "far_c", 2: "near_pascal", 4: "fastcall", 7: "stdcall",
            11: "thiscall", 20: "clrcall"}
DATAKIND = {0: "unknown", 1: "local", 2: "static_local", 3: "param", 4: "object_ptr",
            5: "file_static", 6: "global", 7: "member", 8: "static_member", 9: "constant"}


class SYMBOL_INFOW(ctypes.Structure):
    _fields_ = [("SizeOfStruct", wt.ULONG), ("TypeIndex", wt.ULONG),
                ("Reserved", ctypes.c_uint64 * 2), ("Index", wt.ULONG), ("Size", wt.ULONG),
                ("ModBase", ctypes.c_uint64), ("Flags", wt.ULONG), ("Value", ctypes.c_uint64),
                ("Address", ctypes.c_uint64), ("Register", wt.ULONG), ("Scope", wt.ULONG),
                ("Tag", wt.ULONG), ("NameLen", wt.ULONG), ("MaxNameLen", wt.ULONG),
                ("Name", wt.WCHAR * 1)]


_CB = ctypes.WINFUNCTYPE(wt.BOOL, ctypes.POINTER(SYMBOL_INFOW), wt.ULONG, ctypes.c_void_p)


def _name_of(p):
    s = p.contents
    # NameLen counts the terminating NUL on some dbghelp versions
    return ctypes.wstring_at(ctypes.addressof(s) + SYMBOL_INFOW.Name.offset,
                             s.NameLen).rstrip("\x00")


class Pdb:
    BASE = 0x140000000

    def __init__(self, exe=EXE):
        self.exe = exe
        d = self.dbg = ctypes.WinDLL("dbghelp.dll", use_last_error=True)
        d.SymSetOptions.argtypes = [wt.DWORD]
        d.SymInitializeW.argtypes = [wt.HANDLE, wt.LPCWSTR, wt.BOOL]
        d.SymLoadModuleExW.argtypes = [wt.HANDLE, wt.HANDLE, wt.LPCWSTR, wt.LPCWSTR,
                                       ctypes.c_uint64, wt.DWORD, ctypes.c_void_p, wt.DWORD]
        d.SymLoadModuleExW.restype = ctypes.c_uint64
        d.SymEnumSymbolsW.argtypes = [wt.HANDLE, ctypes.c_uint64, wt.LPCWSTR, _CB, ctypes.c_void_p]
        d.SymGetTypeInfo.argtypes = [wt.HANDLE, ctypes.c_uint64, wt.ULONG, ctypes.c_int,
                                     ctypes.c_void_p]
        d.SymGetTypeFromNameW.argtypes = [wt.HANDLE, ctypes.c_uint64, wt.LPCWSTR,
                                          ctypes.c_void_p]
        d.SymFromAddrW.argtypes = [wt.HANDLE, ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64),
                                   ctypes.c_void_p]
        d.SymFromNameW.argtypes = [wt.HANDLE, wt.LPCWSTR, ctypes.c_void_p]
        self.h = wt.HANDLE(0xF00D + id(self) % 4096)
        d.SymSetOptions(SYMOPT_UNDNAME | SYMOPT_FAIL_CRITICAL_ERRORS | SYMOPT_EXACT_SYMBOLS)
        if not d.SymInitializeW(self.h, os.path.dirname(exe), False):
            raise ctypes.WinError(ctypes.get_last_error())
        self.base = d.SymLoadModuleExW(self.h, None, exe, None, self.BASE, 0, None, 0)
        if not self.base:
            raise ctypes.WinError(ctypes.get_last_error())
        self._tn = {}

    # ---- symbols -------------------------------------------------------------
    def find(self, mask, functions_only=True):
        """Every symbol matching a dbghelp mask (wildcards * ?), as (rva, size, typeidx, name)."""
        out = []

        def cb(p, size, _):
            s = p.contents
            if not functions_only or s.Tag == 5:
                out.append((s.Address - self.base, s.Size, s.TypeIndex, _name_of(p)))
            return True

        self.dbg.SymEnumSymbolsW(self.h, self.base, mask, _CB(cb), None)
        return out

    def rva(self, name):
        hits = [h for h in self.find(name) if h[3] == name]
        if len(hits) != 1:
            raise KeyError(f"{name}: {len(hits)} matches")
        return hits[0][0]

    def symbol(self, name):
        """The rva of one symbol by its exact name: looked up, where ``find`` goes through them
        all."""
        buf = ctypes.create_string_buffer(ctypes.sizeof(SYMBOL_INFOW) + 2000 * 2)
        si = SYMBOL_INFOW.from_buffer(buf)
        si.SizeOfStruct = ctypes.sizeof(SYMBOL_INFOW)
        si.MaxNameLen = 2000
        if not self.dbg.SymFromNameW(self.h, name, buf) or not si.Address:
            raise KeyError(name)
        return si.Address - self.base

    def at(self, rva):
        buf = ctypes.create_string_buffer(ctypes.sizeof(SYMBOL_INFOW) + 2000 * 2)
        si = SYMBOL_INFOW.from_buffer(buf)
        si.SizeOfStruct = ctypes.sizeof(SYMBOL_INFOW)
        si.MaxNameLen = 2000
        disp = ctypes.c_uint64()
        if not self.dbg.SymFromAddrW(self.h, self.base + rva, ctypes.byref(disp), buf):
            return None
        return _name_of(ctypes.pointer(si)), disp.value

    # ---- type info -----------------------------------------------------------
    def _ti(self, idx, what, ctype=wt.DWORD):
        v = ctype()
        if not self.dbg.SymGetTypeInfo(self.h, self.base, idx, what, ctypes.byref(v)):
            return None
        return v.value

    def _name(self, idx):
        p = ctypes.c_void_p()
        if not self.dbg.SymGetTypeInfo(self.h, self.base, idx, TI_GET_SYMNAME, ctypes.byref(p)):
            return None
        s = ctypes.wstring_at(p.value)
        ctypes.windll.kernel32.LocalFree(p)
        return s

    def children(self, idx):
        n = self._ti(idx, TI_GET_CHILDRENCOUNT) or 0
        if not n:
            return []

        class P(ctypes.Structure):
            _fields_ = [("Count", wt.ULONG), ("Start", wt.ULONG), ("ChildId", wt.ULONG * n)]

        prm = P(n, 0)
        if not self.dbg.SymGetTypeInfo(self.h, self.base, idx, TI_FINDCHILDREN, ctypes.byref(prm)):
            return []
        return list(prm.ChildId)

    def tag(self, idx):
        return self._ti(idx, TI_GET_SYMTAG)

    def size(self, idx):
        return self._ti(idx, TI_GET_LENGTH, ctypes.c_uint64)

    def type_name(self, idx, depth=0):
        if idx is None:
            return "?"
        if idx in self._tn:
            return self._tn[idx]
        t = self.tag(idx)
        if t == 16:
            bt = self._ti(idx, TI_GET_BASETYPE)
            n = BASIC.get(bt, f"bt{bt}")
            ln = self.size(idx)
            if bt in (6, 7, 13, 14):
                n = {1: "int8", 2: "int16", 4: "int32", 8: "int64"}.get(ln, n)
                if bt in (7, 14):
                    n = "u" + n
            elif bt == 8:
                n = "double" if ln == 8 else "float"
        elif t == 14:
            n = self.type_name(self._ti(idx, TI_GET_TYPEID), depth + 1) + "*"
        elif t == 15:
            n = (self.type_name(self._ti(idx, TI_GET_TYPEID), depth + 1)
                 + f"[{self._ti(idx, TI_GET_COUNT)}]")
        elif t == 13:
            ret = self.type_name(self._ti(idx, TI_GET_TYPEID), depth + 1)
            args = [self.type_name(self._ti(c, TI_GET_TYPEID), depth + 1)
                    for c in self.children(idx)]
            n = f"{ret}(*)({', '.join(args)})"
        else:
            n = self._name(idx) or f"<{TAG.get(t, t)}#{idx}>"
        self._tn[idx] = n
        return n

    def type_index(self, name):
        buf = ctypes.create_string_buffer(ctypes.sizeof(SYMBOL_INFOW) + 2000 * 2)
        si = SYMBOL_INFOW.from_buffer(buf)
        si.SizeOfStruct = ctypes.sizeof(SYMBOL_INFOW)
        si.MaxNameLen = 2000
        if not self.dbg.SymGetTypeFromNameW(self.h, self.base, name, buf):
            raise KeyError(name)
        return si.TypeIndex

    def layout(self, name_or_idx):
        """Struct layout: size, bases, data members with offsets, vtable presence."""
        idx = self.type_index(name_or_idx) if isinstance(name_or_idx, str) else name_or_idx
        out = {"name": self.type_name(idx), "size": self.size(idx), "bases": [],
               "fields": [], "methods": 0, "virtual": False}
        for c in self.children(idx):
            t = self.tag(c)
            if t == 18:
                out["bases"].append((self._ti(c, TI_GET_OFFSET),
                                     self.type_name(self._ti(c, TI_GET_TYPEID))))
            elif t == 7:
                kind = DATAKIND.get(self._ti(c, TI_GET_DATAKIND), "?")
                if kind != "member":
                    continue
                ty = self._ti(c, TI_GET_TYPEID)
                out["fields"].append((self._ti(c, TI_GET_OFFSET), self.size(ty),
                                      self.type_name(ty), self._name(c)))
            elif t == 5:
                out["methods"] += 1
            elif t == 26:
                out["virtual"] = True
        out["fields"].sort()
        return out

    def offset(self, cls, name):
        """Where member ``name`` of class ``cls`` is, its bases' members included; ``@Base``:
        where that base class begins."""
        def look(idx):
            for c in self.children(idx):
                t = self.tag(c)
                if t == 7 and DATAKIND.get(self._ti(c, TI_GET_DATAKIND)) == "member" \
                        and self._name(c) == name:
                    return self._ti(c, TI_GET_OFFSET)
                if t == 18:
                    base, at = self._ti(c, TI_GET_TYPEID), self._ti(c, TI_GET_OFFSET)
                    if name == "@" + self.type_name(base):
                        return at
                    got = look(base)
                    if got is not None:
                        return at + got
            return None
        got = look(self.type_index(cls))
        if got is None:
            raise KeyError(f"{cls}.{name}")
        return got

    def constant(self, cls, name):
        """The value of a class's constant."""
        for c in self.children(self.type_index(cls)):
            if self.tag(c) == 7 and self._name(c) == name:
                var = (ctypes.c_ubyte * 24)()
                if self.dbg.SymGetTypeInfo(self.h, self.base, c, TI_GET_VALUE, ctypes.byref(var)):
                    width = {2: 2, 3: 4, 16: 1, 17: 1, 18: 2, 19: 4, 22: 4, 23: 4}.get(
                        var[0] | var[1] << 8, 8)
                    return int.from_bytes(bytes(var[8:8 + width]), "little")
        raise KeyError(f"{cls}.{name}")

    def enum_values(self, name_or_idx):
        """{name: value} of an enum, or of the enum nested in a UDT (e.g. a BitField's Enum)."""
        idx = self.type_index(name_or_idx) if isinstance(name_or_idx, str) else name_or_idx
        if self.tag(idx) != 12:
            nested = [c for c in self.children(idx) if self.tag(c) == 12]
            if not nested:
                raise KeyError(f"no enum in {name_or_idx}")
            idx = nested[0]
        out = {}
        for c in self.children(idx):
            var = (ctypes.c_ubyte * 24)()
            if self.dbg.SymGetTypeInfo(self.h, self.base, c, TI_GET_VALUE, ctypes.byref(var)):
                vt = var[0] | var[1] << 8
                raw = int.from_bytes(bytes(var[8:16]), "little")
                width = {2: 2, 3: 4, 16: 1, 17: 1, 18: 2, 19: 4, 20: 8, 21: 8, 22: 4, 23: 4}.get(vt, 8)
                v = raw & ((1 << (8 * width)) - 1)
                if vt in (2, 3, 16, 20, 22) and v >> (8 * width - 1):
                    v -= 1 << (8 * width)
                out[self._name(c)] = v
        return out

    def methods(self, name):
        idx = self.type_index(name)
        res = []
        for c in self.children(idx):
            if self.tag(c) == 5:
                res.append((self._name(c), self.type_name(self._ti(c, TI_GET_TYPEID))))
        return res

    def signature(self, name):
        """Signatures of every function symbol called exactly `name`."""
        res = []
        for rva, size, ti, n in self.find(name):
            if n != name:
                continue
            # SYMBOL_INFO.TypeIndex of a function is its FunctionType already.
            # References show as pointers (MSVC passes them as pointers).
            ft = ti if self.tag(ti) == 13 else self._ti(ti, TI_GET_TYPEID)
            if ft is None:
                res.append({"rva": rva, "size": size, "name": n, "type": "?"})
                continue
            parent = self._ti(ft, TI_GET_CLASSPARENTID)
            ret = self.type_name(self._ti(ft, TI_GET_TYPEID))
            args = [self.type_name(self._ti(c, TI_GET_TYPEID)) for c in self.children(ft)]
            res.append({"rva": rva, "size": size, "name": n, "ret": ret, "args": args,
                        "this": self.type_name(parent) if parent else None,
                        "thisadjust": self._ti(ft, TI_GET_THISADJUST),
                        "callconv": CALLCONV.get(self._ti(ft, TI_GET_CALLING_CONVENTION))})
        return res


def fmt_layout(L):
    lines = [f"{L['name']}  size={L['size']}  virtual={L['virtual']}"]
    for off, b in L["bases"]:
        lines.append(f"  base +{off:#x} {b}")
    for off, sz, ty, n in L["fields"]:
        lines.append(f"  +{off:#06x} [{sz:>4}] {ty} {n}")
    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    p = Pdb()
    for a in sys.argv[1:]:
        if a.startswith("T:"):
            print(fmt_layout(p.layout(a[2:])))
        else:
            for s in p.signature(a):
                print(s)
