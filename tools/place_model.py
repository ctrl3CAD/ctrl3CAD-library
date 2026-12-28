#!/usr/bin/env python3
"""Finds how a drive lies in its maker's STEP file and measures it, for "model" in drives.json.

    tools/place_model.py motor.stp --shaft 19 --pilot 95 [--circle 115]

Prints as JSON: "turn" and "shift", which put the mounting face at 0, the shaft along +Z and the side
that reaches out the most (the connectors) up; and what it measured, to be compared with the
catalogue. The drive's axis is the one that has a cylinder of the shaft's and of the pilot's
diameter; the mounting face is where the pilot begins. A STEP file is a plain text of numbered
records, read here without a geometry kernel: only planes, cylinders, circles and corners.
Fails, with nothing printed, when there is no such axis: a wrong diameter, or a drive that does not
lie along X, Y or Z.
"""
import argparse
import collections
import json
import math
import re

INCH = 25.4


def read(path):
    text = open(path, encoding="latin1").read()
    records = dict(re.findall(r"#(\d+)\s*=\s*((?:[^;']|'[^']*')*);", text))

    def numbers(i):
        return tuple(float(x) for x in re.search(r"\(\s*([-\d.Ee+][-\d.Ee+, \r\n]*)\)\s*\)$", records[i].strip()).group(1).split(","))

    def axis(i):
        refs = re.findall(r"#(\d+)", records[i])
        return numbers(refs[0]), numbers(refs[1])

    corners, cylinders, planes, circles = [], [], [], []
    for value in records.values():
        if value.startswith("VERTEX_POINT"):
            corners.append(numbers(re.search(r"#(\d+)", value).group(1)))
            continue
        round_ = re.match(r"(CYLINDRICAL_SURFACE|CIRCLE)\s*\('[^']*',\s*#(\d+),\s*([\d.Ee+-]+)\)", value)
        if round_:
            (cylinders if round_.group(1)[1] == "Y" else circles).append((*axis(round_.group(2)), 2.0 * float(round_.group(3))))
            continue
        flat = re.match(r"PLANE\s*\('[^']*',\s*#(\d+)", value)
        if flat:
            planes.append(axis(flat.group(1)))
    return corners, cylinders, planes, circles


def along(direction):
    i = max(range(3), key=lambda j: abs(direction[j]))
    return i if abs(direction[i]) > 0.9999 else None


def place(path, shaft, pilot, circle=None, wall=0.03):
    corners, cylinders, planes, circles = read(path)
    found = None
    for unit in (1.0, INCH):
        shafts = [(along(d), o) for o, d, size in cylinders if abs(size * unit - shaft) < wall]
        for o, d, size in cylinders:
            i = along(d)
            if i is None or abs(size * unit - pilot) > wall:
                continue
            others = [j for j in range(3) if j != i]
            if any(k == i and all(abs(q[j] - o[j]) * unit < 0.05 for j in others) for k, q in shafts):
                found = (unit, i, tuple(c * unit for c in o))
        if found:
            break
    if not found:
        raise SystemExit(f"{path}: no axis with both {shaft} and {pilot} mm")
    unit, i, o = found
    others = [j for j in range(3) if j != i]

    def off(p):
        return math.hypot(*(p[j] * unit - o[j] for j in others))

    # The pilot begins at the mounting face and ends towards the shaft.
    pilots = sorted({round(q[i] * unit, 3) for q, d, size in circles if along(d) == i and off(q) < 0.05 and abs(size * unit - pilot) < wall})
    shafts = sorted({round(q[i] * unit, 3) for q, d, size in circles if along(d) == i and off(q) < 0.05 and abs(size * unit - shaft) < wall})
    middle = sum(shafts) / len(shafts)
    side = 1 if abs(shafts[-1] - pilots[-1]) > abs(shafts[0] - pilots[0]) else -1
    if (middle - sum(pilots) / len(pilots)) * side < 0:
        side = -side
    ends = [p for p in pilots if abs(p - pilots[-1 if side > 0 else 0]) < 12.0]
    face, top = (min(ends), max(ends)) if side > 0 else (max(ends), min(ends))
    reach = {(j, g): max(g * (p[j] * unit - o[j]) for p in corners) for j in others for g in (1, -1)}
    (up, sign), _ = max(reach.items(), key=lambda t: t[1])
    z, y = [0] * 3, [0] * 3
    z[i], y[up] = side, sign
    x = [y[1] * z[2] - y[2] * z[1], y[2] * z[0] - y[0] * z[2], y[0] * z[1] - y[1] * z[0]]
    turn = [x, y, z]
    if abs(turn[2][0]) < 1:
        angles = (math.atan2(turn[2][1], turn[2][2]), math.asin(-turn[2][0]), math.atan2(turn[1][0], turn[0][0]))
    else:
        angles = (0.0, -math.pi / 2 if turn[2][0] > 0 else math.pi / 2, math.atan2(-turn[0][1], turn[1][1]))
    at = [0.0] * 3
    at[i] = face
    for j in others:
        at[j] = o[j]
    holes = collections.Counter()
    for q, d, size in circles:
        if along(d) == i and off(q) > pilot / 2 and abs((q[i] * unit - face) * side) < 0.05:
            holes[round(2 * off(q), 1), round(size * unit, 2)] += 1
    levels = sorted({round((q[i] * unit - face) * side, 2) for q, d in planes if along(d) == i})
    return {
        "unit": "inch" if unit != 1.0 else "mm",
        "turn": [round(math.degrees(a)) % 360 if round(math.degrees(a)) != -90 else -90 for a in angles],
        "shift": [round(-sum(turn[q][j] * at[j] for j in range(3)), 3) + 0.0 for q in range(3)],
        "pilot_height": round(abs(top - face), 2),
        "shaft_to": round(max((p - face) * side for p in shafts), 2),
        "longest": round(max((p[i] * unit - face) * side for p in corners), 2),
        "back": round(-min((p[i] * unit - face) * side for p in corners), 2),
        "up": round(reach[up, sign], 2),
        "holes": [[*key, n] for key, n in sorted(holes.items()) if n >= 4 and (circle is None or abs(key[0] - circle) < 8)],
        "levels_behind": [-v for v in levels if v < -20],
        "levels_before": [v for v in levels if v > -20],
    }


if __name__ == "__main__":
    ask = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ask.add_argument("file")
    ask.add_argument("--shaft", type=float, required=True)
    ask.add_argument("--pilot", type=float, required=True)
    ask.add_argument("--circle", type=float)
    given = ask.parse_args()
    print(json.dumps(place(given.file, given.shaft, given.pilot, given.circle)))
