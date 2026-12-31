#!/usr/bin/env python3
"""Checks every package and writes index.json, the list the program downloads.

    tools/make_index.py            write it
    tools/make_index.py --check    only say whether it is up to date and everything is right

A package is a folder packages/<category>/<id>/ with a package.json. A package whose files have
changed needs a higher version: the program offers an update by the version alone.
"""
import datetime
import hashlib
import json
import os
import re
import sys
from pathlib import Path

from models import FACTS, counts, holders

ROOT = Path(__file__).resolve().parent.parent
FORMAT = 1
STORES = json.loads((ROOT / "stores.json").read_text(encoding="utf-8"))
CLONES = Path(os.environ.get("CTRL3D_STORES", ROOT.parent))
NEEDED = ("id", "name", "category", "kind", "maker", "version", "summary", "licence", "source")
KINDS = {"robot": "robot.json", "drives": "drives.json", "profiles": "profiles.json", "parts": None}
NAME = re.compile(r"[a-z0-9_-]{1,80}")
PATH = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9._ -]*(/[A-Za-z0-9_-][A-Za-z0-9._ -]*)*")

SIZES = ("flange_square", "flange_corners", "flange_thickness", "pilot", "pilot_height", "bolt_circle", "hole", "hole_count", "thread", "thread_depth", "shaft", "shaft_length", "collar", "collar_length",
         "shaft_thread", "shaft_thread_depth", "key_width", "key_height", "key_length", "key_end", "key_over", "housing", "housing_length", "body_length", "frame", "flange_round", "shaft_height", "foot_across", "foot_along", "foot_from_shaft", "foot_hole", "foot_width", "foot_length", "foot_pad",
         "foot_thickness", "box_height", "box_width", "box_length",
         "foot_end", "gear_length", "gear_width", "gear_top", "gear_bottom", "motor_drop", "box_from",
         "hole_angle", "hole_step", "motor_rise", "recess", "gear_from", "gear_depth", "gear_front", "gear_back", "motor_length", "motor_depth", "foot_front", "foot_middle", "bore", "bore_length",
         "arm_hole", "arm_height", "arm_from", "arm_width", "cover", "cover_length", "flange_side", "socket", "socket_depth",
         "side_along", "side_up", "side_hole", "side_ahead", "side_low", "side_width", "side_thickness", "side_length", "side_height",
         "fore_length", "fore_below", "fore_above", "fore_width", "fore_drop", "fore_side", "fore_rise", "fore_front", "fore_depth")
FOOT = ("frame", "shaft_height", "foot_across", "foot_along", "foot_from_shaft", "foot_hole", "shaft", "shaft_length", "body_length")


def stored(folder, store, before, wrong):
    """The models a package keeps in a store: from its clone beside this library, else as the index has them."""
    used = sorted({part["model"]["file"] for part in holders(json.loads((folder / "drives.json").read_text(encoding="utf-8"))).values() if isinstance(part.get("model"), dict)})
    known = {f["path"]: f for f in before.get(folder.name, {}).get("files", []) if f.get("store") == store}
    if store not in STORES:
        wrong(f"stores.json does not say where the store '{store}' is")
        return []
    clone, out = CLONES / STORES[store].rstrip("/").split("/")[-2], []
    for name in used:
        path = clone / folder.name / name.removeprefix("models/")
        if path.is_file():
            data = path.read_bytes()
            out.append({"path": name, "size": len(data), "sha256": hashlib.sha256(data).hexdigest(), "later": True, "store": store})
        elif name in known:
            out.append(known[name])
        else:
            wrong(f"{name} is neither in {clone} nor in the index before")
    return out


def package(folder, problems, before):
    where = folder.relative_to(ROOT).as_posix()

    def wrong(what):
        problems.append(f"{where}: {what}")

    try:
        words = json.loads((folder / "package.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        wrong(f"package.json cannot be read: {e}")
        return None
    for key in NEEDED:
        if not isinstance(words.get(key), str) or not words[key].strip():
            wrong(f"'{key}' is missing")
            return None
    if words["id"] != folder.name or words["category"] != folder.parent.name:
        wrong("'id' and 'category' are the names of its folders")
    if not NAME.fullmatch(folder.name) or not NAME.fullmatch(folder.parent.name):
        wrong("a folder's name has small letters, digits, - and _ only")
    if not re.fullmatch(r"\d+\.\d+\.\d+", words["version"]):
        wrong("a version is three numbers: 1.0.0")
    if words["kind"] not in KINDS:
        wrong(f"'kind' is one of {', '.join(KINDS)}")
    elif KINDS[words["kind"]] and not (folder / KINDS[words["kind"]]).is_file():
        wrong(f"{KINDS[words['kind']]} is missing")
    files = []
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        name = path.relative_to(folder).as_posix()
        if not PATH.fullmatch(name) or name.endswith((".", " ")):
            wrong(f"the name of {name} does not suit every system")
        data = path.read_bytes()
        files.append({"path": name, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        if words.get("models") == "on demand" and name.startswith("models/"):
            files[-1]["later"] = True
    if words.get("store"):
        files += stored(folder, words["store"], before, wrong)
    names = {f["path"] for f in files}
    if words.get("preview") and words["preview"] not in names:
        wrong("its preview is not there")
    if words["kind"] == "robot":
        robot = json.loads((folder / "robot.json").read_text(encoding="utf-8"))
        if robot["id"] != words["id"]:
            wrong("robot.json has another id")
        for link in robot["links"]:
            if link.get("mesh") and link["mesh"] not in names:
                wrong(f"the mesh {link['mesh']} is not there")
    if words["kind"] == "drives":
        data = json.loads((folder / "drives.json").read_text(encoding="utf-8"))
        drives(data, wrong)
        used = {part["model"].get("file") for part in holders(data).values() if isinstance(part.get("model"), dict)}
        said = {f["name"]: f.get("value") for f in words.get("facts", [])}
        if any(said.get(FACTS[kind], 0) != n for kind, n in counts(data).items()):
            wrong("its facts count other 3D models than it has: run tools/models.py --apply")
        for name in sorted({name for name in names if name.startswith("models/")} ^ used, key=str):
            wrong(f"{name} is " + ("not there" if name in used else "used by nothing"))
        # So that a search for one of them finds the package.
        words["products"] = [" ".join(filter(None, (one["name"], form.get("name")))) for one in data.get("motors", []) + data.get("gearboxes", []) if "name" in one for form in one.get("forms") or [{}]]
    if words["kind"] == "profiles":
        data = json.loads((folder / "profiles.json").read_text(encoding="utf-8"))
        profiles(data, wrong)
        words["products"] = [" ".join(filter(None, (one.get("name"), one.get("number")))) for one in data.get("profiles", [])]
    return {**words, "files": files}


def profiles(data, wrong):
    for key in ("maker", "source", "material"):
        if not data.get(key):
            wrong(f"profiles.json says no {key}")
    seen = set()
    for one in data.get("profiles", []):
        name = one.get("name", "?")
        if name in seen:
            wrong(f"{name} is there twice")
        seen.add(name)
        section = one.get("section", {})
        for key in ("width", "height", "module", "slot", "ix", "iy"):
            if not isinstance(one.get(key), (int, float)) or one[key] <= 0:
                wrong(f"{name}: '{key}' is not a number over 0")
                return
        if any(abs(one[side] / one["module"] - round(one[side] / one["module"])) > 1e-6 for side in ("width", "height")):
            wrong(f"{name}: its sides are no whole number of modules")
        if not re.fullmatch(r"M\d+", one.get("screw", "")):
            wrong(f"{name}: 'screw' is M5, M6, M8...")
        if any(side not in ("bottom", "right", "top", "left") for side in one.get("closed", [])):
            wrong(f"{name}: 'closed' names bottom, right, top and left")
        if any(not isinstance(section.get(key), (int, float)) or section[key] <= 0 for key in ("lip", "inner", "shoulder", "depth", "core", "wall")):
            wrong(f"{name}: its section lacks a dimension")
        elif section["lip"] + section["shoulder"] > section["depth"] or section["depth"] + section["core"] / 2 >= one["module"] / 2:
            wrong(f"{name}: its slots do not fit into it")


def drives(data, wrong):
    if not data.get("source"):
        wrong("drives.json says no source")
    for name, part in holders(data).items():
        if part.get("model_kind") != ("original" if part.get("model") else "generated"):
            wrong(f"{name}: 'model_kind' is original with the maker's 'model', else generated: run tools/models.py --apply")
    seen = set()
    for one in data.get("motors", []) + data.get("gearboxes", []):
        name = one.get("name", "?")
        if name in seen:
            wrong(f"{name} is there twice")
        seen.add(name)
        forms = one.get("forms", [])
        if len({form.get("name") for form in forms}) != len(forms) or any(not form.get("name") or not form.get("size") for form in forms):
            wrong(f"{name}: each of its forms needs a name of its own and a size")
        for size in [form.get("size", {}) for form in forms] or [one.get("size", {})]:
            shared = isinstance(size, str)
            if shared:  # by its name in "sizes"
                if size not in data.get("sizes", {}):
                    wrong(f"{name}: there is no size '{size}'")
                    continue
                size = data["sizes"][size]
            for key, value in size.items():
                if shared and key in ("model", "model_kind"):
                    continue
                if key == "hole_angles" and isinstance(value, list) and 0 < len(value) <= 24 and all(isinstance(x, (int, float)) for x in value):
                    continue
                if key not in SIZES or not isinstance(value, (int, float)) or value <= 0:
                    wrong(f"{name}: size '{key}' is not known or not a number over 0")
            unit = "gear_depth" in size  # its output beside or square to its motor
            needed = [key for key in ("frame", "shaft", "body_length", "gear_depth", "gear_width", "gear_top", "shaft_height" if "shaft_height" in size else "gear_bottom") + (("bore", "bore_length") if "bore" in size else ("shaft_length",)) +
                      (("gear_front", "gear_back", "motor_length", "motor_depth") if "gear_front" in size else ("gear_length", "motor_rise"))] if unit else FOOT if "shaft_height" in size else ("pilot", "shaft", "shaft_length", "body_length")
            if size and any(key not in size for key in needed):
                wrong(f"{name}: its size lacks one of {', '.join(needed)}")
            if size.get("key_length") and not size.get("key_end"):
                wrong(f"{name}: a key of a said length needs its 'key_end', from the shaft's end")
            if one.get("type") == "geared" and not unit and any(key not in size for key in ("gear_length", "gear_width", "gear_top", "frame")):
                wrong(f"{name}: a geared motor has the sizes of its gears and its motor")
        for part in [one, *forms, *[data["sizes"][p["size"]] for p in forms or [one] if isinstance(p.get("size"), str) and p["size"] in data.get("sizes", {})]]:
            model = part.get("model")
            if model is None:
                continue
            if not isinstance(model, dict) or not str(model.get("file", "")).endswith((".stpz", ".step")) or set(model) - {"file", "turn", "shift"}:
                wrong(f"{name}: a model has a 'file', *.stpz or *.step, a 'turn' and a 'shift'")
            elif any(len(model.get(key, [0, 0, 0])) != 3 or not all(isinstance(x, (int, float)) for x in model.get(key, [])) for key in ("turn", "shift")):
                wrong(f"{name}: 'turn' and 'shift' are three numbers each")
        for key, value in one.items():
            if key == "options":
                if not isinstance(value, dict) or not 0 < len(value) <= 16 or not all(isinstance(v, str) and v.strip() for v in value.values()):
                    wrong(f"{name}: 'options' has a name and a value for each choice")
                continue
            if key not in ("name", "type", "size", "forms", "model", "model_kind") and not (isinstance(value, (int, float)) and value > 0):
                wrong(f"{name}: '{key}' is not a number over 0")
        needed = ("ratio", "torque", "efficiency") if one in data.get("gearboxes", []) else ("power", "ratio", "rated_torque", "rated_speed") if one.get("type") == "geared" else ("holding_torque",) if one.get("type") == "stepper" else ("rated_torque", "rated_speed", "inertia")
        for key in needed:
            if key not in one:
                wrong(f"{name}: '{key}' is missing")
        if one.get("peak_torque", 1e9) < one.get("rated_torque", one.get("torque", 0)):
            wrong(f"{name}: its peak torque is under the one it gives always")


def main():
    check = "--check" in sys.argv[1:]
    problems, packages = [], []
    target = ROOT / "index.json"
    old = json.loads(target.read_text(encoding="utf-8")) if target.is_file() else {"packages": []}
    before = {p["id"]: p for p in old["packages"]}
    for folder in sorted(p for p in (ROOT / "packages").glob("*/*") if p.is_dir()):
        one = package(folder, problems, before)
        if one:
            packages.append(one)
    ids = [p["id"] for p in packages]
    problems += [f"{i} is there twice" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for p in packages:
        was = before.get(p["id"])
        if was and was["files"] != p["files"] and was["version"] == p["version"]:
            problems.append(f"packages/{p['category']}/{p['id']}: its files have changed, its version has not")
    for each in problems:
        print(each, file=sys.stderr)
    if problems:
        return 1
    if old["packages"] == packages and old.get("format") == FORMAT and old.get("stores") == STORES:
        print(f"{len(packages)} packages, the index is up to date")
        return 0
    if check:
        print("index.json is out of date: run tools/make_index.py", file=sys.stderr)
        return 1
    words = {"format": FORMAT, "updated": datetime.date.today().isoformat(), "stores": STORES, "packages": packages}
    target.write_text(json.dumps(words, ensure_ascii=False, separators=(",", ":")).replace('{"id"', '\n{"id"') + "\n", encoding="utf-8")
    here, there = (sum(f["size"] for p in packages for f in p["files"] if ("store" in f) == away) for away in (False, True))
    print(f"{len(packages)} packages, {here / 1e6:.1f} MB here and {there / 1e6:.1f} MB of models in {len(STORES)} stores")
    return 0


if __name__ == "__main__":
    sys.exit(main())
