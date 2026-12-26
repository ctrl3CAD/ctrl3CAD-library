#!/usr/bin/env python3
"""Writes the main dimensions of the drives into their packages, from the makers' dimension sheets.

    tools/add_sizes.py

Run it again after a change here; it raises a package's version when something has changed.
Lengths in mm. The names are those the program reads (README, "Sizes of drives").
"""
import json
from pathlib import Path

DRIVES = Path(__file__).resolve().parent.parent / "packages" / "drives"

# Neugart PLE, catalogue 05/2026, table "Geometry". L1 is the least total length, by stages.
PLE = {
    "PLE040": dict(D1=34, D3=10, D4=12, D5=26, D6=40, G1=(4, 6), L1=(88.5, 106.5, 114), L2=(39, 51.5, 64.5), L3=26, L4=23, L5=18, L6=2.5, L7=2, B1=(3, 3), H1=11.2, C=(3, 9)),
    "PLE060": dict(D1=52, D3=14, D4=17, D5=40, D6=60, G1=(5, 8), L1=(106, 118.5, 131), L2=(47, 59.5, 72), L3=35, L4=30, L5=25, L6=2.5, L7=3, B1=(5, 5), H1=16, C=(5, 12.5)),
    "PLE080": dict(D1=70, D3=20, D4=25, D5=60, D6=80, G1=(6, 10), L1=(133.5, 150.5, 168.5), L2=(60, 78, 95), L3=40, L4=36, L5=28, L6=4, L7=3, B1=(6, 6), H1=22.5, C=(6, 16)),
    "PLE120": dict(D1=100, D3=25, D4=35, D5=80, D6=115, G1=(10, 16), L1=(176.5, 204, 231.5), L2=(74, 102, 129.5), L3=55, L4=50, L5=40, L6=5, L7=4, B1=(8, 7), H1=28, C=(10, 22)),
    "PLE160": dict(D1=145, D3=40, D4=55, D5=130, D6=160, G1=(12, 20), L1=(255.5, 305), L2=(104, 153.5), L3=87, L4=80, L5=65, L6=8, L7=5, B1=(12, 8), H1=43, C=(16, 36)),
}
# Siemens 1FK7 generation 2, IM B5, natural cooling, without brake, encoder with DRIVE-CLiQ.
# By shaft height: P, N, LA, M, AB, T, S, D, D6, E.
FLANGE = {
    36: (90, 60, 8, 75, 72, 3, 6.5, 14, 5, 30),
    48: (120, 80, 10, 100, 96, 3, 7, 19, 6, 40),
    63: (155, 110, 10, 130, 126, 3.5, 9, 24, 8, 50),
    80: (194, 130, 11.5, 165, 155, 3.5, 11, 32, 12, 58),
}
LB = {"1FK7032": 173, "1FK7034": 198, "1FK7040": 147, "1FK7042": 174, "1FK7060": 168, "1FK7062": 190, "1FK7063": 213, "1FK7080": 171}
CENTRE = {5: 12.5, 6: 16, 8: 19, 12: 28}  # DIN 332-2, form DR


def ple(g):
    d, p = PLE[g["name"].split()[0]], g["stages"] - 1
    return dict(housing=d["D6"], housing_length=d["L2"][p], body_length=round(d["L1"][p] - d["L3"], 2), pilot=d["D5"], pilot_height=d["L7"], bolt_circle=d["D1"], thread=d["G1"][0], thread_depth=d["G1"][1],
                shaft=d["D3"], shaft_length=d["L3"], collar=d["D4"], collar_length=d["L3"] - d["L4"], shaft_thread=d["C"][0], shaft_thread_depth=d["C"][1],
                key_width=d["B1"][0], key_height=d["B1"][1], key_length=d["L5"], key_end=d["L6"], key_over=d["H1"])


def fk7(m):
    kind = m["name"][:7]
    P, N, LA, M, AB, T, S, D, D6, E = FLANGE[{"3": 36, "4": 48, "6": 63, "8": 80}[kind[5]]]
    return dict(flange_square=AB, flange_corners=P, flange_thickness=LA, pilot=N, pilot_height=T, bolt_circle=M, hole=S, shaft=D, shaft_length=E, shaft_thread=D6, shaft_thread_depth=CENTRE[D6], body_length=LB[kind])


SOURCES = {
    "neugart_ple": (ple, "gearboxes", "https://www.neugart.com/fileadmin/user_upload/Downloads/Catalog_Chapters/05_2026/PLE/PLE_2026_05_ZH.pdf",
                    "The length is the least; the motor side is drawn plain, for its flange depends on the motor."),
    "siemens_1fk7": (fk7, "motors", "https://mall.industry.siemens.com/mall/collaterals/files/206/pdf/ENG_815495.pdf",
                     "Sizes of the motor without a brake, with a plain shaft and a DRIVE-CLiQ encoder; the connectors are not drawn."),
}


def main():
    for name, (sizes, kind, source, note) in SOURCES.items():
        path = DRIVES / name / "drives.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        before = json.dumps(data)
        data["size_source"], data["size_note"] = source, note
        for product in data[kind]:
            product["size"] = sizes(product)
        if json.dumps(data) == before:
            continue
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        package = DRIVES / name / "package.json"
        words = json.loads(package.read_text(encoding="utf-8"))
        major, minor, _ = words["version"].split(".")
        words["version"] = f"{major}.{int(minor) + 1}.0"
        if note not in words.get("note", ""):
            words["note"] = (words.get("note", "") + " " + note).strip()
        package.write_text(json.dumps(words, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(name, words["version"])


if __name__ == "__main__":
    main()
