#!/usr/bin/env python3
"""Makes the small models for web pages: a *.glb beside every *.stpz of a store.

    CTRL3D_CLI=…/ctrl3d-cli tools/make_views.py STORE_FOLDER             says how many are missing
    CTRL3D_CLI=…/ctrl3d-cli tools/make_views.py STORE_FOLDER --apply     makes them

A view shows the drive as the program does: in metres, its mounting face at 0, the shaft along +Z, what
reaches out the most up. One that is there and newer than its model is left alone, so it can be stopped and
run again. One that fails is named and the others are made; the last line says how many failed.
"""
import argparse
import concurrent.futures
import json
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

DRIVES = Path(__file__).resolve().parent.parent / "packages" / "drives"


def longer(target, one):
    """What is wrong with a view: it has to be whole, and reach in front of the face as this motor's shaft does."""
    data = target.read_bytes()
    if data[:4] != b"glTF" or struct.unpack_from("<I", data, 8)[0] != len(data):
        return "not a whole file"
    scene = json.loads(data[20:20 + struct.unpack_from("<I", data, 12)[0]])
    node = next(n for n in scene["nodes"] if "mesh" in n)
    used = [scene["accessors"][p["attributes"]["POSITION"]] for p in scene["meshes"][node["mesh"]]["primitives"]]
    top = max(a["max"][2] for a in used) / 32767 * node["scale"][2] + node["translation"][2]
    want = one["size"]["shaft_length"] / 1000
    # Some makers draw the screw in the shaft's end too, never more than a third of the shaft.
    return "" if -0.0015 < top - want < want / 3 else f"the shaft ends at {top * 1000:.1f} mm, not at {want * 1000:.1f}"


def make(job):
    """One package's drives.json with one motor, installed by hand in a folder of its own."""
    package, one, step, target = job
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder) / "drives" / package
        (home / "models").mkdir(parents=True)
        (home / "drives.json").write_text(json.dumps({"maker": "", "source": "", "motors": [one]}), encoding="utf-8")
        (home / "package.json").write_text((DRIVES / package / "package.json").read_text(encoding="utf-8"), encoding="utf-8")
        os.symlink(step.resolve(), home / one["model"]["file"])
        cli = subprocess.Popen([os.environ.get("CTRL3D_CLI", "ctrl3d-cli"), "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        ask = [{"method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "views", "version": "1"}}},
               {"method": "tools/call", "params": {"name": "library_product", "arguments": {"name": one["name"], "packages": folder, "view": str(target.resolve())}}}]
        out, _ = cli.communicate("".join(json.dumps({"jsonrpc": "2.0", "id": i, **each}) + "\n" for i, each in enumerate(ask)), timeout=600)
        answer = json.loads(out.strip().split("\n")[-1])
        text = answer.get("result", {}).get("content", [{}])[0].get("text", json.dumps(answer.get("error", "no answer")))
        try:
            kind = json.loads(text)
        except ValueError:
            return target.name, text
        if kind.get("model_kind") != "original" or not target.is_file():
            return target.name, text
        far = longer(target, one)
        if far:
            target.unlink()
        return target.name, far


def main():
    ask = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ask.add_argument("store", type=Path)
    ask.add_argument("--apply", action="store_true")
    given = ask.parse_args()
    jobs = {}
    for folder in sorted(p for p in given.store.iterdir() if (DRIVES / p.name / "drives.json").is_file()):
        for one in json.loads((DRIVES / folder.name / "drives.json").read_text(encoding="utf-8"))["motors"]:
            if not one.get("model"):
                continue
            step = folder / one["model"]["file"].removeprefix("models/")
            target = step.with_suffix(".glb")
            if step.is_file() and (not target.is_file() or target.stat().st_mtime < step.stat().st_mtime):
                jobs.setdefault(target, (folder.name, one, step, target))
    print(f"{len(jobs)} views to make")
    if not given.apply:
        return 0
    failed = 0
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
        for name, why in pool.map(make, jobs.values()):
            if why:
                failed += 1
                print(f"{name}: {why[:300]}")
    print(f"{len(jobs) - failed} made, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
