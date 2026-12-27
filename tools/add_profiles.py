#!/usr/bin/env python3
"""Writes the packages of slotted aluminium profiles from the makers' catalogues.

    tools/add_profiles.py            all makers (some minutes: the inside of each new profile is fitted)
    tools/add_profiles.py item       one

A profile whose values here have not changed keeps the section it has. The values (A, Ix, Iy, It, kg/m) are the
makers'; the inside of the section is drawn by fit_profile.py so that it gives them.
Width runs along x, height along y; Ix is about the horizontal axis. cm2, cm4, kg/m as in the catalogues.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fit_profile as fp  # noqa: E402

PACKAGES = Path(__file__).resolve().parent.parent / "packages" / "profiles"
B, R, T, L = "bottom", "right", "top", "left"
SCREW = {"i5": "M5", "i6": "M6", "i8": "M8", "r6": "M5", "r8": "M6", "r40": "M8", "r45": "M8", "r50": "M8", "m30": "M5", "m45": "M8", "v": "M5"}
LINE = {"i5": "Line 5", "i6": "Line 6", "i8": "Line 8", "r6": "Slot 6", "r8": "Slot 8", "r40": "Slot 10, module 40", "r45": "Slot 10, module 45", "r50": "Slot 10, module 50", "m30": "Series 30", "m45": "Series 45", "v": "V-Slot 20"}

# name, number, line, width, height, A, Ix, Iy, It, kg/m, closed sides
ITEM = [
    ("Profile 5 20x20", "0.0.370.03", "i5", 20, 20, 1.8, .72, .72, .07, .48, ()),
    ("Profile 5 40x20", "0.0.370.04", "i5", 40, 20, 3.32, 1.41, 5.14, .62, .89, ()),
    ("Profile 5 40x20 2N", "0.0.437.75", "i5", 40, 20, 3.36, 1.46, 5.19, 1.32, .91, (B,)),
    ("Profile 5 40x20 2N180", "0.0.437.76", "i5", 40, 20, 3.36, 1.4, 5.38, 1.09, .91, (L, R)),
    ("Profile 5 40x20 4N180", "0.0.437.78", "i5", 40, 20, 3.43, 1.52, 5.26, 1.92, .93, (B, T)),
    ("Profile 6 30x30 light", "0.0.419.06", "i6", 30, 30, 3.43, 2.9, 2.9, .3, .93, ()),
    ("Profile 6 30x30", "0.0.451.03", "i6", 30, 30, 4.67, 4.15, 4.15, .41, 1.26, ()),
    ("Profile 6 30x30 1N light", "0.0.439.43", "i6", 30, 30, 3.49, 2.91, 3.01, .78, .94, (R,)),
    ("Profile 6 30x30 3N light", "0.0.451.67", "i6", 30, 30, 3.6, 3.02, 3.14, 2.23, 1.0, (B, R, L)),
    ("Profile 6 60x30 light", "0.0.451.14", "i6", 60, 30, 6.13, 5.54, 21.22, 3.18, 1.65, ()),
    ("Profile 6 60x30", "0.0.419.02", "i6", 60, 30, 8.47, 7.92, 29.3, 4.87, 2.29, ()),
    ("Profile 6 60x30 2N light", "0.0.439.46", "i6", 60, 30, 6.24, 5.77, 21.47, 5.23, 1.68, (B,)),
    ("Profile 6 60x30 2N180 light", "0.0.439.49", "i6", 60, 30, 6.24, 5.54, 22.21, 4.18, 1.69, (L, R)),
    ("Profile 6 60x30 3N90 light", "0.0.439.48", "i6", 60, 30, 6.3, 5.77, 21.97, 6.04, 1.7, (B, R)),
    ("Profile 8 40x40 light", "0.0.026.33", "i8", 40, 40, 6.46, 9, 9, 1.36, 1.74, ()),
    ("Profile 8 40x40", "0.0.026.03", "i8", 40, 40, 9.16, 13.96, 13.96, 1.88, 2.47, ()),
    ("Profile 8 40x40 1N light", "", "i8", 40, 40, 6.64, 9.59, 9.01, 3.14, 1.79, (B,)),
    ("Profile 8 40x40 2N90 light", "0.0.404.50", "i8", 40, 40, 6.75, 9.5, 9.5, 5.41, 1.82, (B, R)),
    ("Profile 8 40x40 2N180 light", "0.0.404.51", "i8", 40, 40, 6.78, 10.12, 9.12, 4.99, 1.83, (B, T)),
    ("Profile 8 40x40 3N light", "0.0.454.37", "i8", 40, 40, 6.96, 9.62, 10.22, 8.27, 1.9, (B, R, L)),
    ("Profile 8 80x40 light", "0.0.026.34", "i8", 80, 40, 11.26, 16.6, 69.52, 0, 3.04, ()),
    ("Profile 8 80x40", "0.0.026.04", "i8", 80, 40, 16.76, 26.87, 101.19, 18.83, 4.53, ()),
    ("Profile 8 80x40 1N light", "0.0.607.75", "i8", 80, 40, 11.53, 16.92, 72.13, 12.07, 3.11, (R,)),
    ("Profile 8 80x40 2N light", "0.0.422.75", "i8", 80, 40, 11.6, 17.73, 70.87, 16.79, 3.13, (B,)),
    ("Profile 8 80x40 3N90 light", "0.0.674.51", "i8", 80, 40, 11.75, 17.7, 73.25, 19.61, 3.17, (B, R)),
    ("Profile 8 80x80 light", "0.0.265.80", "i8", 80, 80, 19.75, 134.06, 134.06, 80.8, 5.33, ()),
    ("Profile 8 80x80", "0.0.026.27", "i8", 80, 80, 26.66, 187.7, 187.7, 128.4, 7.19, ()),
]
# Wx and Wy of 80x40 light are published, not Ix, Iy and A: Ix = Wx h/2, A = m / 2.7.
REXROTH = [
    ("20x20", "", "r6", 20, 20, 1.6, .7, .7, .08, .4, ()),
    ("20x40", "3 842 992 891", "r6", 20, 40, 2.9, 4.6, 1.2, .68, .8, ()),
    ("30x30", "", "r8", 30, 30, 3.1, 2.8, 2.8, .29, .9, ()),
    ("30x30 1N", "", "r8", 30, 30, 3.7, 3.1, 3.5, 2.8, 1.0, (R,)),
    ("40x40L", "3 842 993 120", "r40", 40, 40, 5.6, 9.1, 9.1, 0, 1.5, ()),
    ("40x40L 1N", "3 842 993 185", "r40", 40, 40, 6.1, 9.8, 10.3, 0, 1.7, (R,)),
    ("40x80L", "3 842 993 130", "r40", 40, 80, 9.9, 63.4, 17.3, 0, 2.7, ()),
    ("40x120L", "3 842 993 139", "r40", 40, 120, 15.5, 203.2, 27.8, 0, 4.2, ()),
    ("40x160L", "3 842 993 143", "r40", 40, 160, 20.5, 466.7, 37.2, 0, 5.5, ()),
    ("80x80L", "3 842 993 133", "r40", 80, 80, 18.2, 132.1, 132.1, 0, 4.9, ()),
    ("80x120L", "3 842 993 201", "r40", 80, 120, 25.6, 389.2, 192.8, 0, 6.9, ()),
    ("80x160L", "3 842 993 127", "r40", 80, 160, 32.9, 850.7, 253.4, 0, 8.9, ()),
    ("45x45L", "3 842 992 425", "r45", 45, 45, 6.0, 11.7, 11.7, 0, 1.6, ()),
    ("45x45L 1N", "3 842 992 401", "r45", 45, 45, 6.5, 12.6, 13.5, 0, 1.8, (R,)),
    ("45x45L 2N", "3 842 992 403", "r45", 45, 45, 6.4, 11.6, 13.5, 0, 1.7, (R, L)),
    ("45x45L 2NVS", "3 842 992 402", "r45", 45, 45, 6.4, 12.6, 12.6, 0, 1.7, (B, R)),
    ("45x45", "3 842 990 520", "r45", 45, 45, 7.5, 13.8, 13.8, 2.65, 2.0, ()),
    ("45x90L", "3 842 992 432", "r45", 45, 90, 11.3, 82.0, 23.6, 0, 3.0, ()),
    ("45x90", "3 842 990 300", "r45", 45, 90, 15.4, 124.6, 32.8, 0, 4.2, ()),
    ("45x180", "3 842 990 335", "r45", 45, 180, 25.5, 766.7, 57.3, 0, 6.9, ()),
    ("90x90L", "3 842 992 415", "r45", 90, 90, 24.1, 211.1, 211.1, 0, 6.5, ()),
    ("90x90", "3 842 990 500", "r45", 90, 90, 38.4, 299.8, 299.8, 0, 10.4, ()),
    ("90x180L", "3 842 992 857", "r45", 90, 180, 42.8, 1380, 401, 0, 11.6, ()),
    ("50x50L", "3 842 993 156", "r50", 50, 50, 9.3, 21.2, 21.2, 0, 2.5, ()),
    ("50x100L", "3 842 993 163", "r50", 50, 100, 17.2, 162.8, 42.6, 0, 4.6, ()),
    ("100x100L", "3 842 993 171", "r50", 100, 100, 29.9, 318.3, 318.3, 0, 8.1, ()),
]
MINITEC = [  # A = m / 2.7
    ("Profile 30x30", "20.1068/0", "m30", 30, 30, .652 / .27, 2.133, 2.133, 0, .652, ()),
    ("Profile 45x45 UL", "20.1063/0", "m45", 45, 45, 1.445 / .27, 9.953, 9.953, 0, 1.445, ()),
    ("Profile 45x45 F", "20.1033/0", "m45", 45, 45, 2.005 / .27, 14.172, 14.172, 0, 2.005, ()),
    ("Profile 45x45", "20.1006/0", "m45", 45, 45, 2.205 / .27, 15.934, 15.934, 0, 2.205, ()),
    ("Profile 45x90 F", "20.1032/0", "m45", 45, 90, 3.134 / .27, 100.988, 24.34, 0, 3.134, ()),
    ("Profile 45x90", "20.1009/0", "m45", 45, 90, 3.667 / .27, 113.205, 28.584, 0, 3.667, ()),
    ("Profile 90x90 L", "20.1010/0", "m45", 90, 90, 5.222 / .27, 186.26, 186.26, 0, 5.222, ()),
]
VSLOT = [  # only the second moments are published
    ("V-Slot 20x20", "", "v", 20, 20, 0, .6988, .6988, 0, 0, ()),
    ("V-Slot 20x40", "", "v", 20, 40, 0, 4.8163, 1.2305, 0, 0, ()),
    ("V-Slot 20x60", "", "v", 20, 60, 0, 14.9336, 1.7622, 0, 0, ()),
    ("V-Slot 20x80", "", "v", 20, 80, 0, 33.6224, 2.2938, 0, 0, ()),
    ("V-Slot 40x40", "", "v", 40, 40, 0, 8.1407, 8.1407, 0, 0, ()),
]
MAKERS = {
    "item": ("item_profiles", "item", "Building kit profiles, lines 5, 6 and 8", ITEM, "https://www.item24.com/en-de/profile-8-40x40-light-natural-2633"),
    "rexroth": ("rexroth_profiles", "Bosch Rexroth", "Strut profiles, slots 6, 8 and 10", REXROTH, "https://www.avansgroup.se/assets/files/linjarteknik/aluminiumprofiler/10-mm-spar.pdf"),
    "minitec": ("minitec_profiles", "MiniTec", "Profiles, series 30 and 45", MINITEC, "https://www.minitecsolutions.com/wp-content/uploads/2018/12/minitec-profile-system-catalog.pdf"),
    "openbuilds": ("openbuilds_vslot", "OpenBuilds", "V-Slot profiles", VSLOT, "https://naylampmechatronics.com/img/cms/V-Slot/How%20to%20Estimate%20Deflection%20in%20Your%20Open%20Builds%20Projects_v2.pdf"),
}


# As the maker names it; item says no alloy.
MATERIALS = {"item": "Aluminium, anodized", "rexroth": "EN AW-6060 T66", "minitec": "EN AW-6063", "openbuilds": "EN AW-6063 T5"}

def section(line, width, height, area, ix, iy, closed):
    shut = tuple(int(s in closed) for s in (B, R, T, L))
    best = None
    for seed in range(1, 5):
        p, (a, i, j) = fp.fit(line, width, height, area, ix, iy, shut, 9.16 if line == "v" else 0, seed)
        off = max(abs(a / area - 1) * 2 if area else 0, abs(i / ix - 1), abs(j / iy - 1)) + (0 if p["ok"] and p["gap"] > .55 else 9)
        if best is None or off < best[0]:
            best = (off, p, (a, i, j))
        if best[0] < .03:
            break
    off, p, got = best
    if off > .12:
        return None, got
    keys = dict(l="lip", w="inner", h="shoulder", d="depth", core="core", t="wall", k="chamber", g="room", wi="room_width", kv="centre")
    out = {name: round(float(p[key]), 2) for key, name in keys.items() if key in p}
    out["corner"] = 1.5
    return out, got


def main():
    wanted = sys.argv[1:] or list(MAKERS)
    for key in wanted:
        folder, maker, name, rows, source = MAKERS[key]
        here = PACKAGES / folder
        here.mkdir(parents=True, exist_ok=True)
        file = here / "profiles.json"
        old = {p["name"]: p for p in json.loads(file.read_text())["profiles"]} if file.is_file() else {}
        profiles = []
        for title, number, line, width, height, area, ix, iy, it, mass, closed in rows:
            m, slot = fp.L[line][0], fp.L[line][1]
            one = {"name": title, **({"number": number} if number else {}), "line": LINE[line], "width": width, "height": height, "module": m, "slot": slot, **({"mouth": 9.16} if line == "v" else {}), "screw": SCREW[line],
                   **({"closed": list(closed)} if closed else {}), **{k: round(v, 5) for k, v in dict(area=area * 100, ix=ix * 1e4, iy=iy * 1e4, it=it * 1e4, mass=mass).items() if v}}
            before = old.get(title)
            if before and all(before.get(k) == v for k, v in one.items()):
                profiles.append(before)
                continue
            inside, got = section(line, width, height, area, ix, iy, closed)
            print(f"{maker} {title}: A {got[0]:.2f} ({area:.2f}) Ix {got[1]:.2f} ({ix}) Iy {got[2]:.2f} ({iy})" + ("" if inside else "  LEFT OUT"), flush=True)
            if inside:
                profiles.append({**one, "section": inside})
        file.write_text(json.dumps({"maker": maker, "source": source, "material": MATERIALS[key], "profiles": profiles}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


main()
