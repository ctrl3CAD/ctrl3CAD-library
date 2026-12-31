#!/usr/bin/env python3
"""Gives the Parker servo motors Parker's own 3D models, kept in a store beside this library.

    tools/add_parker_models.py STEP_FOLDER STORE_FOLDER            says what would be done
    tools/add_parker_models.py STEP_FOLDER STORE_FOLDER --apply    packs the models and writes the packages

STEP_FOLDER holds Parker's downloads as they are (NX620EA+X_R7011.stp, SMxA82.8.14.2I.A7.stp ...), in any
folders under it; STORE_FOLDER is a clone of ctrl3CAD-models-parker. Run it after tools/add_parker.py, then
tools/make_views.py for the web and tools/make_index.py. An SMH with a connector and a feedback that Parker
has a model of becomes a variant of its own. Left out, each with its reason: files whose code the catalogues
do not explain, special versions (-A226), medium inertia (M), and files whose length says that they show
another motor than their name does. Nothing is written when the packages are not those of add_parker.py.
"""
import argparse
import collections
import concurrent.futures
import copy
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from add_parker import FEEDBACK, LENGTH, KEY, smooth  # noqa: E402
from models import DRIVES, save  # noqa: E402
from place_model import place  # noqa: E402

CONNECTION = {"2I": "round connectors", "2IB": "connectors to the front", "2ID": "connectors to the back", "3M": "terminal box to the back", "3MB": "terminal box to the front", "IZ": "one DSL connector", "0V": "cables"}
SENSOR = {"": "Resolver", "A6": "Hiperface, one turn", "A7": "Hiperface, many turns", "B3": "Incremental encoder", "B9": "EnDat, many turns", "C7": "Hiperface, many turns (SKM36)", "D5": "EnDat, many turns (EQN1325)",
          "F4": "EnDat, many turns (EQI1130)", "S2": "Hiperface SIL2, many turns", "S4": "Hiperface SIL2, many turns (SKM36S)", "S5": "Hiperface DSL, one turn", "S6": "Hiperface DSL, many turns"}
# Of a flange by frame and code: pilot, bolt circle, holes.
FLANGE = {("60", "5"): (60, 75, 5.8), ("60", "8"): (40, 63, 5.5), ("82", "8"): (80, 100, 6.5), ("82", "7"): (60, 75, 6), ("82", "5"): (95, 115, 9), ("100", "5"): (95, 115, 9), ("100", "8"): (80, 100, 7),
          ("115", "5"): (130, 165, 11), ("115", "7"): (110, 130, 9), ("115", "8"): (95, 130, 9), ("115", "9"): (95, 115, 9), ("142", "5"): (130, 165, 11), ("170", "5"): (180, 215, 14)}
SHAFT = {9: (20, 3, 3, 10.2), 11: (23, 4, 4, 12.5), 14: (30, 5, 5, 16), 19: (40, 6, 6, 21.5), 24: (50, 8, 7, 27), 28: (60, 8, 7, 31), 38: (80, 10, 8, 41)}  # length and key of DIN 6885


def measure(job):
    path, shaft, pilot = job
    try:
        return place(str(path), shaft, pilot)
    except (SystemExit, KeyError, ValueError, IndexError):
        return None


def nx_files(files):
    for f in files:
        m = re.fullmatch(r"(NX\d+)([EV])((?:[A-Z][+_]?)+)_R(\d{4})\.stp", f.name)
        if not m:
            continue
        size = m[1] + ("V" if m[2] == "V" else "")
        letters = re.sub(r"[+_]", "", m[3])
        yield f, m[1] + m[2], size, letters, m[4]


def nx(data, files, left):
    byname = collections.defaultdict(list)
    for one in data["motors"]:
        m = re.fullmatch(r"(NX\d+[EV])([A-Z])[A-Z]R(\d{4})", one["name"])
        byname[m[1], m[2], m[3]].append(one)
    jobs = []
    for f, start, size, letters, code in nx_files(files):
        products = [p for letter in letters for p in byname.get((start, letter, code), [])]
        if not products:
            left.append((f.name, "a code the catalogue does not explain"))
            continue
        jobs.append((f, size, "R" if "R" in letters else "P" if "P" in letters or letters == "Q" else "A", letters, code, products))
    with concurrent.futures.ProcessPoolExecutor() as pool:
        found = list(pool.map(measure, [(f, p[0]["size"]["shaft"], p[0]["size"]["pilot"]) for f, *_, p in jobs]))
    # How far the connectors reach behind the motor is the same with and without a brake.
    reach = collections.defaultdict(list)
    for (f, size, group, letters, code, _), r in zip(jobs, found):
        if r:
            reach[size[:3], group, letters, code[0], code[2:] if group == "A" else ""].append(r["back"] - LENGTH[size].get(group, LENGTH[size]["A"])[code[1] == "3"])
    for (f, size, group, letters, code, products), r in zip(jobs, found):
        if not r:
            left.append((f.name, "its shaft and centring are not where the catalogue has them"))
            continue
        own = r["back"] - LENGTH[size].get(group, LENGTH[size]["A"])[code[1] == "3"]
        usual = collections.Counter(round(x) for x in reach[size[:3], group, letters, code[0], code[2:] if group == "A" else ""]).most_common(1)[0][0]
        if own < -1.5 or (letters != "Y" and abs(own - usual) > 4):
            left.append((f.name, f"it is {own - usual:+.0f} mm off the others: another motor than its name says"))
            continue
        yield f, f"{size.lower()}_{letters.lower()}_r{code}", r, products


def smh(data, files, left):
    base = {p["name"]: p for p in data["motors"]}
    jobs = []
    for f in files:
        name = f.name[:-4].replace(",", ".").replace(" ", ".")
        m = re.fullmatch(r"SMx(A?)\.?(60|82|100|115|142|170)\.(?:(0\.55|1\.4|15|35|60)\.)?([5789])\.(\d+)(S?)\.([0-9A-Z]+)(?:\.6[45])?(?:\.([A-Z]\d))?(?:\.(-A\d+|M))?", name)
        if not f.name.startswith("SM"):
            continue
        if not m:
            left.append((f.name, "a code the catalogue does not explain"))
            continue
        brake, frame, torque, flange, shaft, bare, plug, sensor, special = m.groups(default="")
        if special or plug not in CONNECTION or sensor not in SENSOR or int(shaft) not in SHAFT or (frame, flange) not in FLANGE:
            left.append((f.name, "medium inertia" if special == "M" else "a special version" if special else "a code the catalogue does not explain"))
            continue
        jobs.append((f, brake, frame, torque, flange, int(shaft), bare, plug, sensor))
    with concurrent.futures.ProcessPoolExecutor() as pool:
        found = list(pool.map(measure, [(j[0], j[5], FLANGE[j[2], j[4]][0]) for j in jobs]))
    order = list(CONNECTION)
    pairs = sorted(zip(jobs, found), key=lambda x: (x[0][8] != "", order.index(x[0][7]), x[0][0].name))
    for (f, brake, frame, torque, flange, shaft, bare, plug, sensor), r in pairs:
        if not r:
            left.append((f.name, "its shaft and centring are not where the catalogue has them"))
            continue
        windings = {}
        for name, p in base.items():
            m = re.fullmatch(rf"SMH{brake}{frame} (\S+) (\S+) \d \d+S?", name)
            if m and (not torque or m[2] == torque.replace(".", ",")):
                windings.setdefault((m[1], m[2]), p)
        products = []
        for (speed, nominal), p in windings.items():
            plain = f"SMH{brake}{frame} {speed} {nominal} {flange} {shaft}{bare}"
            # What says no connector shows the usual one. The SMH170 60 N·m of the catalogue is 409 mm long, Parker's model 440.
            if plain in base and not sensor and plug in ("2I", "2IB") and not base[plain].get("model") and (frame, torque) != ("170", "60"):
                products.append(base[plain])
            one = copy.deepcopy(p)
            for key in ("model", "model_kind"):
                one.pop(key, None)
            pilot, circle, hole = FLANGE[frame, flange]
            length, wide, high, over = SHAFT[shaft]
            size = {k: v for k, v in smooth(p["size"]).items() if k not in ("shaft_thread", "shaft_thread_depth")}
            size.update({"pilot": pilot, "bolt_circle": circle, "hole": hole, "pilot_height": r["pilot_height"], "shaft": shaft, "shaft_length": length})
            if not bare:
                size.update(zip(KEY[:2], (wide, high)), key_over=over)
            size["body_length"] = round(r["back"], 1)
            one["size"] = size
            one["name"] = f"{plain} {plug}" + (f" {sensor}" if sensor else "")
            one["options"] = {**p["options"], "Flange": f"{flange} · Ø{pilot}", "Shaft": "smooth" if bare else "with a key", "Shaft Ø": f"{shaft} mm", "Connection": CONNECTION[plug],
                              "Feedback": SENSOR["S6"].split(",")[0] if plug == "IZ" and not sensor else SENSOR[sensor]}
            if one["name"] not in base:
                base[one["name"]] = one
                data["motors"].append(one)
                products.append(one)
        yield f, "_".join(filter(None, ("smh" + brake.lower() + frame, torque.replace(".", ""), flange, f"{shaft}{bare.lower()}", plug.lower(), sensor.lower()))), r, products


def main():
    ask = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ask.add_argument("steps", type=Path)
    ask.add_argument("store", type=Path)
    ask.add_argument("--apply", action="store_true")
    given = ask.parse_args()
    files = sorted(given.steps.rglob("*.stp"), key=lambda p: p.name)
    left, total = [], 0
    for package, make in (("parker_nx", nx), ("parker_smh", smh)):
        folder = DRIVES / package
        data = json.loads((folder / "drives.json").read_text(encoding="utf-8"))
        data["motors"] = [m for m in data["motors"] if package != "parker_smh" or "Connection" not in m["options"]]
        for one in data["motors"]:
            one.pop("model", None)
        same, listed = {}, []
        for step, name, r, products in list(make(data, [f for f in files if f.name.startswith(package[7:9].upper())], left)):
            if not products:
                left.append((step.name, "no motor of that size"))
                continue
            text = step.read_bytes()
            body = hashlib.sha256(text.split(b"DATA;", 1)[-1]).hexdigest()
            if body in same and same[body][1] == (r["turn"], r["shift"]):
                name = same[body][0]
            else:
                same[body] = (name, (r["turn"], r["shift"]))
                listed.append({"file": f"{name}.stpz", "from": step.name, "motors": len(products)})
                if given.apply:
                    (given.store / package).mkdir(parents=True, exist_ok=True)
                    (given.store / package / f"{name}.stpz").write_bytes(gzip.compress(text, 9, mtime=0))
            for one in products:
                if not one.get("model"):
                    one["model"] = {"file": f"models/{name}.stpz", "turn": r["turn"], "shift": r["shift"]}
        used = {m["model"]["file"][7:] for m in data["motors"] if m.get("model")}
        listed = [x for x in listed if x["file"] in used]
        last = ("size", "model", "options")
        data["motors"] = [{**{k: v for k, v in m.items() if k not in last}, **{k: m[k] for k in last if k in m}} for m in data["motors"]]
        names = [m["name"] for m in data["motors"]]
        assert len(names) == len(set(names)), "a name is there twice"
        own = sum(1 for m in data["motors"] if m.get("model"))
        print(f"{package}: {len(listed)} models for {own} of {len(names)} motors")
        total += len(listed)
        if not given.apply:
            continue
        for old in (given.store / package).glob("*.stpz"):
            if old.name not in used:
                old.unlink()
        (given.store / package / "models.json").write_text(json.dumps({"package": package, "models": listed}, indent=1) + "\n", encoding="utf-8")
        words = json.loads((folder / "package.json").read_text(encoding="utf-8"))
        words["store"] = "parker"
        words["summary"] = re.sub(r" in \d+ variants", f" in {len(names)} variants", words["summary"])
        for fact in words["facts"]:
            if fact["name"] == "Motors":
                fact["value"] = len(names)
        (folder / "package.json").write_text(json.dumps(words, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        save(folder, data)
    print(f"{total} models; left out: {len(left)}")
    for name, why in sorted(left):
        print(f"  {name}: {why}")


if __name__ == "__main__":
    sys.exit(main())
