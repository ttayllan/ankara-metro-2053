"""Saved stages: each result is kept with a key made from everything it depends on, and is only worked out again when that changes."""
import os, pickle, time
import net
STORE = os.path.join(net.HERE, "cache"); os.makedirs(STORE, exist_ok=True)
LAND = ("local.json", "station_counts_2025.csv", "bus_routes.json.gz", "depths.csv", "parkride.csv", "cells.csv", "heights.npz", "workplaces.csv", "zones.csv", "growth.csv", "growth_low.csv", "sampled_trips.csv"); CORE = ("model.py", "purposes.py", "compete.py", "plan.py", "simulate.py", "sim.c", "zones.py", "zones.c", "bus.py")
SETTINGS = [os.environ.get(k, "") for k in ("GROWTH", "PENALTY", "WAIT")]
def key(*x, code=(), data=()):
    """What a result depends on, and after the dash the list of stations: results are stored by station number, so they hold for one list only."""
    return net.digest(SETTINGS, net.files(*code, *data), *x) + "-" + net.digest(list(net.NET["stations"]))

def stage(name, k, make, quiet=False):
    """The saved result of a stage, or make() if its key has changed."""
    if name == "calibration": k = k.split("-")[0]                                    # stored by station name, so stations that open later make no difference
    f = os.path.join(STORE, name.replace("/", "_") + "." + k + ".pkl")
    if os.path.exists(f):
        os.utime(f); r = pickle.load(open(f, "rb"))
        if not quiet: print(f"  {name}: saved", flush=True)
        return r
    t = time.time(); r = make(); tmp = f + f".{os.getpid()}"; pickle.dump(r, open(tmp, "wb")); os.replace(tmp, f)
    if not quiet: print(f"  {name}: {time.time() - t:.0f} s", flush=True)
    old = sorted((x for x in os.listdir(STORE) if x.startswith(name.replace("/", "_") + ".")), key=lambda x: os.path.getmtime(os.path.join(STORE, x)))
    for x in old[:-3]: os.remove(os.path.join(STORE, x))                             # the last three versions are kept
    return r
