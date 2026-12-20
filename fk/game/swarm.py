"""Small independent observations. The caller controls time and retains the raw samples."""
import os

from . import link


def sample(game, item=None):
    """One force and surface. Positions are game centres, energy is in joules."""
    tag = f"swarm-{os.getpid()}"
    code = link.lua_text("swarm", SURFACE=link.q(game.surface), FORCE=link.q(game.force),
                         ITEM=link.q(item) if item else "nil", TAG=tag)
    data = game.read_output(code, tag, "swarm")
    for name in ("robots", "ports", "networks", "jobs"):
        data[name] = data.get(name) or []
    for robot in data["robots"]:
        for key in ("orders", "cargo"):
            robot[key] = robot.get(key) or []
    for job in data["jobs"]:
        job["networks"] = job["networks"] or []
    if item:
        for network in data["networks"]:
            for k in ("pickup_points", "delivery_points"):
                network[k] = network.get(k) or []
            network["in_transit"] = sum(
                it["count"] for robot in data["robots"] if robot.get("network") == network["id"]
                for it in robot["cargo"] if it["name"] == item and it.get("quality","normal") == "normal")
    return data


def supply(snapshot, cell, demand):
    """Candidate networks covering a tile. Never pool disconnected networks."""
    if not snapshot.get("item") or demand < 0:
        raise ValueError("sample an item and specify nonnegative demand")
    x, y = cell
    near = {p["network"] for p in snapshot["ports"]
            if max(abs(x + .5 - p["x"]), abs(y + .5 - p["y"])) <= p["radius"]}
    return [dict(network=n["id"], stock=n["stock"], providers=n["supply"],
                 shortfall=max(0, demand - sum(n["supply"].values())),
                 in_transit=n.get("in_transit"),
                 targeted_pickup=n.get("pickup"), targeted_delivery=n.get("delivery"),
                 available=n["available_construction"])
            for n in snapshot["networks"] if n["id"] in near]


def obligations(snapshot):
    """Observed normal-quality jobs by exact set of covering networks, including uncovered jobs."""
    from collections import Counter
    if not snapshot.get("item"):
        raise ValueError("sample a named item")
    groups = Counter()
    for job in snapshot["jobs"]:
        groups[tuple(sorted(job["networks"]))] += job["count"]
    return dict(groups)


def counts(snapshot, area=None):
    """Counts of deployed robots and charging queues within inclusive tile bounds."""
    from collections import Counter
    def inside(r):
        return area is None or (area[0] <= r["x"] < area[2]+1 and area[1] <= r["y"] < area[3]+1)
    out = Counter()
    for r in snapshot["robots"]:
        if inside(r):
            out[r["kind"]] += 1
            out[r["kind"] + "/" + r["state"]] += 1
        orders = r.get("orders")
        if orders:
            if inside(r):
                out["first/" + orders[0]["kind"]] += 1
            if area and not inside(r) and orders[0].get("target") and inside(orders[0]["target"]):
                out["targeting"] += 1
    for p in snapshot["ports"]:
        if inside(p):
            out["queue"] += p["waiting"]
    return out


def averages(samples, area=None):
    """Tick-weighted left endpoint estimates over consecutive observations."""
    from collections import Counter
    samples = list(samples)
    if len(samples) < 2:
        raise ValueError("need at least two samples")
    sums = Counter()
    for a, b in zip(samples, samples[1:]):
        dt = b["tick"] - a["tick"]
        if dt <= 0 or any(a[k] != b[k] for k in ("surface", "force")):
            raise ValueError("need increasing ticks for one force and surface")
        sums.update({k: v * dt for k, v in counts(a, area).items()})
    return {k: v / (samples[-1]["tick"] - samples[0]["tick"]) for k, v in sums.items()}
