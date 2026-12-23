"""Where the game keeps its data in memory (X23), read from the symbols shipped with it.

Factorio on Windows comes with ``factorio.pdb`` beside its executable. It names every class, its
members and their places. ``of(exe)`` turns the ones ``fk.game.memory`` reads into one flat
table of numbers for that build:

- ``"Class.member"``: the member's offset in its class, bases included;
- ``"sizeof Class"``: the class's size;
- a symbol's name (``global``, a prototype list, a virtual table): its offset in the module;
- ``"Class.CONSTANT"``: a constant's value, or an enumeration's;
- ``"slot Class::method"``: the method's place in the class's virtual table.

The table is worked out once for a build, in about two seconds, and kept in
``<fk>/.game/memory/<build>.json``; another build of the game gets its own. A build with no symbols
has no table, and says so (``Unmapped``).

On Linux the game's executable has its symbols (``fk.game.elf``) and nothing of its classes. Where
their members are is worked out on Windows, from the symbols of the same version, by the rules of
the Linux compiler (``fk.game.itanium``), and comes with fk: ``memory_linux.json``, by the game's
version, with the builds it was held against. A build that is not among them has no table.
"""
from __future__ import annotations

import json
import os
import struct
import zlib

__all__ = ["Unmapped", "build_of", "of", "derive"]


class Unmapped(RuntimeError):
    """No table for this build of the game."""


_FLOW = "FlowStatistics<IDWithQuality<ID<%s,unsigned short> >,unsigned __int64,void>"
_HUNG = "IntrusiveListImplementation<%s,%sTag,1,1>::%s"
#: a long type name -> the short one its members are kept under
_SHORT = {
    _FLOW % "ItemPrototype": "ItemFlow",
    _FLOW % "EntityPrototype": "EntityFlow",
    "InfiniteVector<Chunk *>": "ChunkRow",
    _HUNG % ("Ghost", "GhostConstructionManager", "List"): "OrderList",
    _HUNG % ("Ghost", "GhostConstructionManager", "Hook"): "OrderHook",
    "SmallVector<WorkerRobotOrder,2,0>": "RobotOrders",
    "NotifiableTargeter<TileGhost,10,0>": "TileTarget",
    "Pair<IDWithQuality<ID<ItemPrototype,unsigned short> >,ItemInventoryPositions>": "InsertItem",
}
_LONG = {v: k for k, v in _SHORT.items()}
#: the base of each class that hangs in a list, all of one form: its long name
_HOOKS = {"Ghost": "GhostConstructionManager", "DeconstructionOrder": "DeconstructionOrder"}

#: class -> the members read (``@Base``: where that base class begins)
_MEMBERS = {
    "GlobalContext": ("map", "scenario"),
    "Scenario": ("map",),
    "Map": ("entityTick", "surfaces", "forceManager"),
    "ForceManager": ("allForces",),
    "Surface": ("@InfiniteRectangle<Chunk *>", "index", "name"),
    "ChunkRow": ("data", "lowIndex", "highIndex"),
    "Chunk": ("tiles", "advancedTiles", "generatedStatus"),
    "EntityConnector": ("nextOnTile", "entity"),
    "Entity": ("prototype", "position", "boundingBox", "usageBitMask", "surface"),
    "EntityWithOwner": ("forceID", "unitNumber", "qualityID"),
    "EntityWithHealth": ("upgradeTargetID",),
    "ResourceEntity": ("resourceAmount",),
    "Cliff": ("cliffOrientation",),
    "Ghost": ("unitNumber", "@OrderHook"),
    "EntityGhost": ("innerEntity", "insertPlan"),
    "TileGhost": ("innerTile",),
    "InsertPlan": ("data",),
    "InsertItem": ("second",),
    "ItemInventoryPositions": ("gridCount", "inventoryPositions"),
    "ItemStackLocationWithCount": ("count",),
    "OrderList": ("listSize", "data"),
    "OrderHook": ("next",),
    "ConstructionManager": (
        "surfaceIndex", "toRebuild", "toRebuildOutOfNetwork", "tilesToRebuild",
        "tilesToRebuildOutOfNetwork", "toDeconstruct", "toDeconstructOutOfNetwork", "toUpgrade",
        "toUpgradeOutOfNetwork"),
    "DeconstructionOrder": ("@OrderHook",),
    "DeconstructibleTileProxy": ("forceID",),
    "UpgradeOrder": ("entity",),
    "RobotWithLogisticInterface": ("orderQueue",),
    "RobotOrders": ("begin_",),
    "WorkerRobotOrder": ("type", "data"),
    "ConstructionJob": ("constructionTarget", "tileGhostJobData"),
    "TileGhostJobData": ("ghosts",),
    "DeconstructionJob": ("deconstructionTarget",),
    "UpgradeJob": ("upgradeTarget1", "upgradeTarget2"),
    "LogisticCell": ("owner", "logisticParameters", "logisticCellFlags"),
    "LogisticCellParameters": ("constructionRadius", "allowDispatchingRobots"),
    "TransportBeltConnectable": ("leftLine", "rightLine"),
    "UndergroundBelt": ("leftUndergroundLine", "rightUndergroundLine"),
    "Splitter": ("secondaryLeftLine", "secondaryRightLine", "leftSplitLine", "rightSplitLine",
                 "secondaryLeftSplitLine", "secondaryRightSplitLine"),
    "TransportLineConnector": ("line", "range"),
    "TransportLine": ("distanceToFirst", "distanceAfterLast", "length", "items"),
    "CompactDeque<ItemOnTransportLine>": ("_data", "_capacity", "_head", "_size"),
    "ItemOnTransportLine": ("distanceToNext", "stack"),
    "ItemStack": ("count", "itemID", "qualityID"),
    "Inventory": ("data", "dataSize"),
    "ContainerEntity": ("inventory",),
    "LogisticContainer": ("trashInventory",),
    "CraftingMachine": ("sourceInventory", "resultInventory", "moduleInventory",
                        "trashInventory", "energySource"),
    "Lab": ("inputInventory", "moduleInventory", "trashInventory", "energySource"),
    "MiningDrill": ("moduleInventory", "energySource"),
    "Boiler": ("energySource",),
    "Reactor": ("energySource",),
    "Beacon": ("broadcastModuleInventory",),
    "Roboport": ("robotInventory", "materialInventory"),
    "AmmoTurret": ("inventory",),
    "Inserter": ("heldStack", "pickupTarget", "dropTarget", "energySource"),
    "TargeterBase": ("target",),
    "Burner": ("fuelInventory", "burntResultInventory"),
    "Turret": ("baseDirection", "orientation"),
    "CargoBay": ("direction",),
    "CargoBayPrototype": ("hasDirection",),
    "EntityPrototype": ("flags",),
    "PrototypeBase": ("name",),
    "ForceData": ("id", "name", "technologies", "researchManager", "logisticManagers",
                  "constructionManagers", "statistics", "turrets", "entityCounts"),
    "ForceStatistics": ("itemProductionStatistics", "killCountStatistics"),
    "ItemFlow": ("inputRunningCounts", "outputRunningCounts"),
    "EntityFlow": ("inputRunningCounts", "outputRunningCounts"),
    "LogisticManager": ("surfaceIndex", "networks", "noNetworkRobots"),
    "LogisticNetwork": ("supply", "stationedLogisticRobots", "stationedConstructionRobots",
                        "allLogisticRobotCount", "allConstructionRobotCount", "allRobots", "cells",
                        "minimizedConstructionAreas"),
    "LogisticSupply": ("itemStates",),
    "LogisticSupplyItemState": ("availableInStorages", "availableInProviders"),
    "Technologies": ("indexToInstance",),
    "Technology": ("prototype", "researchCount"),
    "TechnologyPrototype": ("level", "maxLevel"),
    "ResearchManager": ("researchProgress", "numResearchUnits", "technologyInResearch",
                        "researchQueue", "labs"),
    "ResearchQueue": ("queue",),
}
_SIZES = ("ItemOnTransportLine", "ItemStack", "Technology", "ForceStatistics", "ChunkRow",
          "WorkerRobotOrder", "UpgradeOrder", "InsertItem", "ItemStackLocationWithCount",
          "TileTarget")
_SYMBOLS = ("global", "PrototypeList<ItemPrototype>::indexToPrototype",
            "PrototypeList<EntityPrototype>::indexToPrototype",
            "PrototypeList<QualityPrototype>::indexToPrototype",
            "PrototypeList<TilePrototype>::indexToPrototype",
            "EntityGhost::`vftable'", "TileGhost::`vftable'",
            "EntityGhost::getDirection", "Turret::getDirection", "CargoBay::getDirection")
_CONSTANTS = {
    "EntityUsageBitMask": ("TO_BE_DECONSTRUCTED", "TO_BE_UPGRADED"),
    "RobotOrderType": ("Construct", "Deconstruct", "Upgrade"),
    "LogisticCellOptions::Type": ("IsMobile",),
    "EntityPrototypeFlags": ("BUILDING_DIRECTION_8_WAY", "BUILDING_DIRECTION_16_WAY"),
}
#: enumerations read whole: ``"Name.VALUE"`` for each value
_ENUMS = ("CliffOrientation", "ChunkGeneratedStatus::Enum")
#: what Linux needs besides: how a class with one base and a class with more are described
_ELF_SYMBOLS = ("__cxxabiv1::__si_class_type_info::`vftable'",
                "__cxxabiv1::__vmi_class_type_info::`vftable'")
#: what is listed above, as a number: a table made from another list is not this one's
_LIST = zlib.crc32(repr((_SHORT, _HOOKS, _MEMBERS, _SIZES, _SYMBOLS, _CONSTANTS,
                         _ENUMS)).encode())


def build_of(header: bytes) -> str:
    """The build an executable is, from the first bytes of its file or of its module in memory:
    its link stamp and its size in memory."""
    if header[:2] != b"MZ":
        raise Unmapped("not a Windows executable")
    pe, = struct.unpack_from("<I", header, 0x3C)
    if header[pe:pe + 4] != b"PE\0\0":
        raise Unmapped("not a Windows executable")
    stamp, = struct.unpack_from("<I", header, pe + 8)
    size, = struct.unpack_from("<I", header, pe + 24 + 56)
    return f"{stamp:08x}-{size:x}"


def _image(exe: str):
    """``read(rva, n)`` over the executable's file as it is laid out in memory, and the address
    its pointers are written for."""
    with open(exe, "rb") as f:
        head = f.read(4096)
    pe, = struct.unpack_from("<I", head, 0x3C)
    count, = struct.unpack_from("<H", head, pe + 6)
    opt, = struct.unpack_from("<H", head, pe + 20)
    base, = struct.unpack_from("<Q", head, pe + 24 + 24)
    parts = [struct.unpack_from("<IIII", head, pe + 24 + opt + 40 * i + 8) for i in range(count)]

    def read(rva, n):
        for _vsize, at, size, raw in parts:
            if at <= rva and rva + n <= at + size:
                with open(exe, "rb") as f:
                    f.seek(raw + rva - at)
                    return f.read(n)
        raise Unmapped(f"nothing of the file at {rva:#x}")
    return read, base


def laid_out(offset, size, pdb) -> dict:
    """The part of the table that is of classes: ``offset(class, member)`` and ``size(class)`` are
    the compiler's, the constants are the game's own."""
    out = {}
    for short, names in _MEMBERS.items():
        for name in names:
            out[f"{short}.{name}"] = offset(
                _LONG.get(short, short), name if name != "@OrderHook"
                else "@" + _HUNG % (short, _HOOKS[short], "Hook"))
    for short in _SIZES:
        out[f"sizeof {short}"] = size(_LONG.get(short, short))
    for cls, names in _CONSTANTS.items():
        for name in names:
            out[f"{cls}.{name}"] = pdb.constant(cls, name)
    for name in _ENUMS:
        for value, n in pdb.enum_values(name).items():
            out[f"{name}.{value}"] = n
    return out


def _slot(table: bytes, method: int) -> int:
    """Where a method's address stands in a class's virtual table."""
    want = struct.pack("<Q", method)
    slots = [i for i in range(0, len(table), 8) if table[i:i + 8] == want]
    if len(slots) != 1:
        raise Unmapped(f"getDirection stands {len(slots)} times in a ghost's virtual table")
    return slots[0]


def derive(exe: str) -> dict:
    """The table of the build ``exe`` is, from the symbols beside it."""
    if not os.path.exists(os.path.splitext(exe)[0] + ".pdb"):
        raise Unmapped(f"no symbols (factorio.pdb) beside {exe}")
    from .pdb import Pdb
    pdb = Pdb(exe)
    try:
        out = laid_out(pdb.offset, lambda cls: pdb.size(pdb.type_index(cls)), pdb)
        for name in _SYMBOLS:
            out[name] = pdb.symbol(name)
    except KeyError as exc:
        raise Unmapped(f"this build's symbols have no {exc.args[0]}") from None
    read, base = _image(exe)
    out["slot Entity::getDirection"] = _slot(read(out["EntityGhost::`vftable'"], 8 * 600),
                                             base + out["EntityGhost::getDirection"])
    return out


#: the layouts that come with fk: {the game's version: {"builds": [a build id], "table": {}}}
LINUX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "memory_linux.json")


def _linux_layout(build: str) -> dict:
    """The part of a Linux build's table that is of classes."""
    with open(LINUX, encoding="utf-8") as f:
        known = json.load(f)
    got = next((v["table"] for v in known.values() if build in v["builds"]), None)
    if got is None:
        raise Unmapped(f"no table for the Linux build {build[:12]}: there is one for "
                       + ", ".join(sorted(known)))
    want = [f"{c}.{n}" for part in (_MEMBERS, _CONSTANTS) for c, names in part.items()
            for n in names] + [f"sizeof {c}" for c in _SIZES]
    gone = [n for n in want if n not in got]
    if gone:
        raise Unmapped(f"the table for the Linux build {build[:12]} has no {gone[0]}")
    return got


def derive_linux(exe: str, layout: dict) -> dict:
    """The table of the Linux build ``exe`` is: ``layout`` and the places of its symbols."""
    from .elf import Elf
    try:
        elf = Elf(exe)
        out = dict(layout, **{name: elf.symbol(name) for name in _SYMBOLS + _ELF_SYMBOLS})
        out["slot Entity::getDirection"] = _slot(elf.read(out["EntityGhost::`vftable'"], 8 * 300),
                                                 elf.base + out["EntityGhost::getDirection"])
    except ValueError as exc:
        raise Unmapped(str(exc)) from None
    except KeyError as exc:
        raise Unmapped(f"this build's symbols have no {exc.args[0]}") from None
    return out


def _path(build: str, mark: int = _LIST) -> str:
    from .server import game_root
    return os.path.join(game_root(), "memory", f"{build}-{mark:08x}.json")


def of(exe: str) -> dict:
    """The table of the build ``exe`` is, kept from the first time it was asked for."""
    with open(exe, "rb") as f:
        head = f.read(4096)
        if head[:4] == b"\x7fELF":
            from . import elf

            def read(at, n):
                f.seek(at)
                return f.read(n)
            try:
                build = elf.build_of(read)
            except ValueError as exc:
                raise Unmapped(str(exc)) from None
            layout = _linux_layout(build)
            path = _path(build, zlib.crc32(json.dumps(layout, sort_keys=True).encode(), _LIST))
        else:
            layout, build = None, build_of(head)
            path = _path(build)
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        pass
    table = dict(derive(exe) if layout is None else derive_linux(exe, layout), build=build)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    part = f"{path}.{os.getpid()}"
    with open(part, "w", encoding="utf-8") as f:
        json.dump(table, f, indent=1)
    os.replace(part, path)
    return table
