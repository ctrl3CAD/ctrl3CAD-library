#!/usr/bin/env python3
"""Says which 3D models of the drives are their makers' own and which the program makes, and adds one.

    tools/models.py                                       what there is, package by package
    tools/models.py nord_sk572                            the sizes of one, with the kind of their model
    tools/models.py --apply                               writes "model_kind" and the facts of the packages
    tools/models.py nord_sk572 "572.1 80 SP B3" a.step [--turn X Y Z --shift X Y Z] [--apply]
    tools/models.py --folder DIR [--apply]                adds every STEP file of a folder, by its name

A file of a folder is named by its size, "572.1 80 SP B3" as 572-1_80_SP_B3.step; what separates the
words does not matter. One that does not fit is named with the reason and the others are added.

The third one gives a size (or a product, or a product and its mounting) the maker's STEP file: packs it
into models/, finds how it lies, compares it with the catalogue's size and marks it "original". Shared sizes with the
same dimensions take the model too. Without --apply nothing is written, only said what would be. It fails, and leaves everything as it was, when the
drive's axis is not found or the model is more than 2 mm off the catalogue; look at it then. --turn and
--shift give its place by hand. After it run tools/make_index.py. The maker has to allow passing its
models on; say so in the package's "licence".
"""
import argparse
import gzip
import json
import re
import sys
from pathlib import Path

DRIVES = Path(__file__).resolve().parent.parent / "packages" / "drives"
FACTS = {"original": "Original 3D models", "generated": "Generated 3D models"}


def holders(data):
    """What has a size: a shared one, a product or one of its mountings, by name."""
    out = {name: size for name, size in data.get("sizes", {}).items()}
    for one in data.get("motors", []) + data.get("gearboxes", []):
        for part in one.get("forms") or [one]:
            if isinstance(part.get("size"), dict):
                out[" ".join(filter(None, (one["name"], part["name"] if part is not one else "")))] = part
    return out


def mark(data):
    for part in holders(data).values():
        part["model_kind"] = "original" if part.get("model") else "generated"


def dimensions(part):
    return json.dumps({k: v for k, v in part.get("size", part).items() if k not in ("model", "model_kind")}, sort_keys=True)


def counts(data):
    """Original: the makers' files; generated: the outlines without one. Products of one size share it."""
    parts = holders(data).values()
    outlines = {dimensions(p) for p in parts if not p.get("model")}
    return {"original": len({p["model"]["file"] for p in parts if p.get("model")}), "generated": len(outlines)}


def save(folder, data):
    """Writes both files; a package whose files change gets a new version."""
    mark(data)
    target, words_file = folder / "drives.json", folder / "package.json"
    old, words = target.read_text(encoding="utf-8"), json.loads(words_file.read_text(encoding="utf-8"))
    facts = [f for f in words.get("facts", []) if f["name"] not in (*FACTS.values(), "3D models of the maker")]
    words["facts"] = facts + [{"name": FACTS[kind], "value": n} for kind, n in counts(data).items() if n]
    text = json.dumps(data, ensure_ascii=False, indent=1) if "\n  {\n" in old else compact(data)
    if text.strip() == old.strip():
        words_file.write_text(json.dumps(words, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return False
    major, minor, patch = words["version"].split(".")
    words["version"] = f"{major}.{int(minor) + 1}.0"
    target.write_text(text.rstrip() + "\n", encoding="utf-8")
    words_file.write_text(json.dumps(words, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return True


def compact(data):
    """A product and a shared size a line."""
    out = []
    for key, value in data.items():
        if isinstance(value, list) and value and isinstance(value[0], dict):
            out.append(f' "{key}": [\n' + ",\n".join("  " + json.dumps(v, ensure_ascii=False) for v in value) + "\n ]")
        elif isinstance(value, dict) and key == "sizes":
            out.append(f' "{key}": {{\n' + ",\n".join(f"  {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}" for k, v in value.items()) + "\n }")
        else:
            out.append(f' "{key}": ' + json.dumps(value, ensure_ascii=False))
    return "{\n" + ",\n".join(out) + "\n}\n"


def expected(size):
    """How far it reaches to the right, up and down, for what is not the same all round."""
    r, drop, disc = size.get("frame", 0) / 2, size.get("motor_drop", 0), size.get("flange_round", 0) / 2
    if "gear_length" in size:
        wide = max(size["gear_width"] / 2, size.get("foot_width", 0) / 2, disc, r)
        return max(size.get("box_height", 0), wide), max(size["gear_top"], r - drop, disc), size.get("shaft_height") or max(size.get("gear_bottom", 0), r + drop, disc)
    if "shaft_height" in size or disc:
        return max(r, disc, size.get("foot_width", 0) / 2), max(size.get("box_height", 0), r, disc), size.get("shaft_height") or max(r, disc)
    return None  # a servo motor: its connectors up


def plain(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower().replace("ø", "d")).strip("_")


def add_folder(folders, source, apply):
    """Every STEP file of a folder to the size it is named by. Says how many fitted."""
    where, packages = {}, {}
    for folder in folders:
        packages[folder] = json.loads((folder / "drives.json").read_text(encoding="utf-8"))
        for name in holders(packages[folder]):
            where.setdefault(plain(name), []).append((folder, name))
    added, failed = 0, 0
    for step in sorted(p for p in source.rglob("*") if p.suffix.lower() in (".step", ".stp")):
        found = where.get(plain(step.stem), [])
        try:
            if len(found) != 1:
                raise SystemExit("no size of that name" if not found else "more packages have a size of that name")
            add(found[0][0], packages[found[0][0]], found[0][1], step, None, None, apply)
            added += 1
        except (SystemExit, KeyError, ValueError, IndexError) as why:
            print(f"{step.name}: NOT ADDED, {why}")
            failed += 1
    print(f"{added} fitted, {failed} did not" + ("" if apply else " (nothing written: --apply)"))
    return 1 if failed else 0


def add(folder, data, name, step, turn, shift, apply):
    from place_model import place
    all_ = holders(data)
    if name not in all_:
        raise SystemExit(f"{folder.name} has no size '{name}'; tools/models.py {folder.name} lists them")
    part = all_[name]
    size = part.get("size", part)
    text = step.read_bytes()
    if text[:9] != b"ISO-10303":
        raise SystemExit(f"{step} is no STEP file")
    if turn is None or shift is None:
        found = place(str(step), size["shaft"], size.get("pilot"), size.get("bolt_circle"), length=size["shaft_length"], reaches=expected(size))
        turn, shift = found["turn"], found["shift"]
        off = {"body_length": found["back"] - size["body_length"], "shaft_length": found["shaft_to"] - size["shaft_length"]}
        print(json.dumps({"turn": turn, "shift": shift, "off the catalogue, mm": {k: round(v, 2) for k, v in off.items()}, "up": found["up"]}))
        if any(abs(v) > 2.0 for v in off.values()):
            raise SystemExit("It does not agree with the catalogue: nothing was written")
    file = "models/" + re.sub(r"[^a-z0-9]+", "_", (f"{folder.name.split('_', 1)[1]} {name}" if name in data.get("sizes", {}) else name).lower()).strip("_") + ".stpz"
    part["model"] = {"file": file, "turn": turn, "shift": shift}
    # By the catalogue these look the same: they take it too, until they get one of their own.
    alike = [n for n, p in all_.items() if name in data.get("sizes", {}) and not p.get("model") and dimensions(p) == dimensions(part)]
    for one in alike:
        all_[one]["model"] = dict(part["model"])
    if alike:
        print("  also for " + ", ".join(alike))
    print(f"{folder.name}: {name} -> {file}" + ("" if apply else " (nothing written: --apply)"))
    if apply:
        (folder / "models").mkdir(exist_ok=True)
        (folder / file).write_bytes(gzip.compress(text, 9, mtime=0))
        save(folder, data)


def main():
    ask = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ask.add_argument("package", nargs="?")
    ask.add_argument("size", nargs="?")
    ask.add_argument("step", nargs="?", type=Path)
    ask.add_argument("--turn", type=float, nargs=3)
    ask.add_argument("--shift", type=float, nargs=3)
    ask.add_argument("--folder", type=Path)
    ask.add_argument("--apply", action="store_true")
    given = ask.parse_args()
    folders = [DRIVES / given.package] if given.package else sorted(p for p in DRIVES.iterdir() if p.is_dir())
    if given.folder:
        return add_folder(folders, given.folder, given.apply)
    for folder in folders:
        data = json.loads((folder / "drives.json").read_text(encoding="utf-8"))
        if given.step:
            return add(folder, data, given.size, given.step, given.turn, given.shift, given.apply)
        n = counts(data)
        print(f"{folder.name}: {n['original']} original, {n['generated']} generated" + (", written" if given.apply and save(folder, data) else ""))
        if given.package:
            for name, part in holders(data).items():
                print(f"  {'original ' if part.get('model') else 'generated'}  {name}")


if __name__ == "__main__":
    sys.exit(main())
