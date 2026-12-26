#!/usr/bin/env python3
"""Makes a package of every robot in a folder of ctrl3CAD robots (robot.json and a mesh per link).

    tools/from_robots.py ../ctrl3CAD/app/resources/robots

A package that is there already keeps its version unless one of its files has changed; then the last
number of the version goes up by one.

Robots of Universal Robots are left out: their terms let the shapes be downloaded by the public only
as part of a software package. They come with the program itself.
"""
import filecmp
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LICENCES = {
    "ABB": "LICENSE-ABB-Apache-2.0.txt",
    "KUKA": "LICENSE-KUKA-Apache-2.0.txt",
    "FANUC": "LICENSE-FANUC-BSD-3-Clause.txt",
    "Staubli": "LICENSE-Staubli-Apache-2.0.txt",
    "Stäubli": "LICENSE-Staubli-Apache-2.0.txt",
    "Kawasaki": "LICENSE-Kawasaki-BSD-3-Clause.txt",
    "Yaskawa": "LICENSE-Yaskawa-motoman-BSD-3-Clause.txt",
}


def main():
    source = Path(sys.argv[1])
    for folder in sorted(p for p in source.iterdir() if (p / "robot.json").is_file()):
        robot = json.loads((folder / "robot.json").read_text(encoding="utf-8"))
        if robot["maker"] == "Universal Robots":
            continue
        name = robot["id"]
        target = ROOT / "packages" / "robots" / name
        target.mkdir(parents=True, exist_ok=True)
        wanted = {p.name: p for p in folder.iterdir() if p.is_file()}
        # A delta robot is drawn by ctrl3CAD itself; the others carry their source's licence.
        if "ros-industrial" in robot["source"] or "Kawasaki" in robot["source"]:
            wanted.setdefault("LICENSE.txt", source / LICENCES[robot["maker"]])
        else:
            wanted.setdefault("LICENSE.txt", source.parent.parent.parent / "LICENSE")
        # Its picture as the program shows it.
        picture = source.parent / "toolbox" / f"robot_{name}.png"
        if picture.is_file():
            wanted["preview.png"] = picture
        changed = False
        for file, path in wanted.items():
            if not (target / file).is_file() or not filecmp.cmp(path, target / file, shallow=False):
                shutil.copyfile(path, target / file)
                changed = True
        package = target / "package.json"
        old = json.loads(package.read_text(encoding="utf-8")) if package.is_file() else None
        version = old["version"] if old else "1.0.0"
        if old and changed:
            parts = version.split(".")
            version = ".".join(parts[:-1] + [str(int(parts[-1]) + 1)])
        axes = sum(1 for j in robot["joints"] if "mimic" not in j and "follows" not in j and j.get("type") != "fixed")
        words = {
            "id": name,
            "name": robot["name"],
            "category": "robots",
            "kind": "robot",
            "maker": robot["maker"],
            "version": version,
            "summary": f"{robot['maker']} {robot['name']}: {robot['payload']:g} kg, {robot['reach']:g} mm",
            "facts": [
                {"name": "Payload", "value": robot["payload"], "unit": "kg"},
                {"name": "Reach", "value": robot["reach"], "unit": "mm"},
                {"name": "Axes", "value": axes},
            ],
            "licence": robot["licence"],
            "source": robot["source"],
            "note": robot.get("notice", ""),
        }
        if "preview.png" in wanted:
            words["preview"] = "preview.png"
        package.write_text(json.dumps(words, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
