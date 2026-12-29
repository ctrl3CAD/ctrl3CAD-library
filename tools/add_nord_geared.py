#!/usr/bin/env python3
"""Writes the packages of NORD's helical geared motors, NORDBLOC.1 and UNICASE, one for each size of the gears.

    tools/add_nord_geared.py G1000.pdf

The catalogue is G1000, IE3, 50 Hz, issue 4525 (English). Powers, speeds, torques, ratios and masses
are read from its selection tables, the sizes of the motors from the tables under its drawings; the
sizes of the gears are read off the drawings themselves and stand below. Every line is checked: the
speed by the ratio, the torque by the power, the ratio by the tables of what each size is built with
or by two other motors that have it too.
A motor without a column under the drawing is left out and named. Gears behind gears (SK 52/12) are
written by add_nord_units.py. Needs pdftotext (poppler).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import models

DRIVES = Path(__file__).resolve().parent.parent / "packages" / "drives"
VERSION = "1.0.0"
SOURCE = "https://media.nord.com/res/Document/284171.pdf"
# From catalogue M7000 (issue 1425): the rotor, kg·m2, and how many times its rated torque the motor gives at standstill.
ROTOR = {"63 SP": (0.00024, 2.7), "63 LP": (0.00033, 3.3), "71 SP": (0.00086, 3.2), "71 LP": (0.0011, 2.8), "80 SP": (0.00145, 2.6), "80 LP": (0.0019, 3.0), "90 SP": (0.0034, 3.6), "90 LP": (0.0039, 3.3),
         "100 LP": (0.0074, 3.6), "100 AP": (0.0086, 3.2), "112 MP": (0.014, 3.3), "132 SP": (0.032, 3.9), "132 MP": (0.035, 3.9), "160 SP": (0.067, 2.9), "160 MP": (0.067, 2.9), "160 LP": (0.092, 3.8),
         "180 MP": (0.16, 3.4), "180 LP": (0.16, 2.8), "225 RP": (0.49, 3.0), "225 SP": (0.54, 2.9), "225 MP": (0.67, 3.0), "250 WP": (0.82, 2.6)}

# By size: page of the drawing with two and with three stages; shaft: diameter, length, thread, key b, h, length, from the end, over it;
# foot: first hole from the shaft's end, along, hole, front edge from the shaft's end, length, pad, across, width, thickness;
# the axis' height, the top over the floor, the housing's width; behind a flange the bottom under the axis, the top over it;
# flanges: a1, b1, c1, e1, f1, s1.
D20 = (20, 40, 6, 6, 6, 32, 4, 22.5)
D25 = (25, 50, 10, 8, 7, 40, 5, 28)
D30 = (30, 60, 10, 8, 7, 50, 7, 33)
D35 = (35, 70, 12, 10, 8, 60, 5, 38)
THREAD = {5: 12.5, 6: 16, 10: 22, 12: 28, 16: 36, 20: 42, 24: 50}  # depth, DIN 332-2 form D
F572 = [(200, 130, 12, 165, 3.5, 11), (250, 180, 15, 215, 4, 13.5), (300, 230, 15, 265, 4, 14)]
SIZES = {
    "072": [("", (180, None), D20, (48, 95, 6.6, 41, 109, 26, 85, 104, 10), (65, 124, 104), (64.5, 59.5, 110), [(120, 80, 7, 100, 3, 6.6), (140, 95, 9, 115, 3, 9), (160, 110, 10, 130, 3.5, 9)])],
    "172": [("", (181, None), D20, (58, 110, 9, 45.5, 135, 32.5, 110, 140, 11), (75, 142, 140), (73.5, 66.5, 140), [(120, 80, 8, 100, 3, 6.6), (140, 95, 8, 115, 3, 9), (160, 110, 10, 130, 3.5, 9), (200, 130, 12, 165, 3.5, 11)])],
    "372": [("", (182, 183), D25, (75, 130, 9, 60, 160, 36, 110, 150, 15), (90, 168, 150), (90, 77, 150), [(140, 95, 9, 115, 3, 8.6), (160, 110, 10, 130, 3.5, 8.6), (200, 130, 12, 165, 3.5, 11), (250, 180, 15, 215, 4, 13.5)])],
    "572": [("", (184, 185), D35, (100, 165, 14, 82.5, 200, 50, 135, 190, 16.7), (115, 208, 190), (114.5, 92.5, 190), F572),
            ("Ø30 ", (186, 187), D30, (90, 165, 14, 72.5, 200, 50, 135, 190, 16.7), (115, 208, 190), (114.5, 92.5, 190), F572)],
    "672": [("", (188, 189), D35, (100, 195, 14, 80, 235, 55, 150, 210, 27), (130, 232, 210), (129, 102, 210), [(200, 130, 12, 165, 3.5, 11), (250, 180, 16, 215, 4, 14)])],
    "772": [("", (190, 191), (40, 80, 16, 12, 8, 70, 5, 43), (115, 205, 17.5, 95, 245, 70, 170, 230, 25), (140, 240.5, 237), (139.5, 100, 237), [(200, 130, 12, 165, 4, 11), (250, 180, 15, 215, 4, 13.5), (300, 230, 18, 265, 4, 13.5)])],
    "872": [("", (192, 193), (50, 100, 16, 14, 9, 80, 10, 53.5), (140, 260, 17.5, 115, 310, 80, 215, 290, 35), (180, 308, 300), (180, 128.5, 300), [(250, 180, 16, 215, 4, 13.5), (300, 230, 20, 265, 4, 13.5), (350, 250, 20, 300, 5, 17.5)])],
    "972": [("", (194, 195), (60, 120, 20, 18, 11, 100, 10, 64), (160, 310, 22, 132.5, 365, 90, 250, 340, 50), (225, 372, 348), (225, 147, 348), [(300, 230, 20, 265, 4, 13.5), (350, 250, 20, 300, 5, 17.5), (450, 350, 20, 400, 5, 17.5)])],
}
# With a single stage; there the motor stands higher than the shaft. The key of SK 071.1 is 5 wide by its height over the shaft (17), not 6 as the drawing says;
# the holes of the flange of 450 stand on 400, for its centring is 350 (the table says 340).
S120, S140, S160, S200 = (120, 80, 8, 100, 3, 6.6), (140, 95, 8, 115, 3, 9), (160, 110, 10, 130, 3.5, 9), (200, 130, 12, 165, 3.5, 11)
D40 = (40, 80, 16, 12, 8, 70, 5, 43)
SINGLE = {
    "071": [("", (169, None), (15, 30, 5, 5, 5, 25, 2.5, 17), (59, 80, 7, 51, 95, 28, 110, 136, 15), (50, 148.5, 136), (48.5, 98.5, 136), [S120, S140, S160])],
    "171": [("", (170, None), D20, (68, 80, 9, 58.5, 98, 30, 110, 136, 13), (58, 164, 136), (56.5, 106, 136), [S120, S140, S160, S200])],
    "371": [("", (171, None), D25, (78, 110, 9, 67.5, 130, 33, 110, 130, 14), (66, 174, 130), (65, 108, 130), [S120, S140, S160, S200])],
    "571": [("", (172, None), (30, 60, 10, 8, 7, 50, 5, 33), (97, 110, 11, 85, 140, 40, 125, 162, 15), (80, 221, 162), (76.5, 141, 162), [S160, S200, (250, 180, 15, 215, 3.5, 13.5)])],
    "771": [("", (173, None), D40, (120, 145, 13, 106, 173, 49, 145, 184, 20), (95, 255.5, 184), (93, 160.5, 184), [S160, S200, (250, 180, 15, 215, 3.5, 13.5)])],
    "871": [("", (174, None), D35, (100, 160, 17.5, 81.5, 206, 76, 215, 266, 32), (100, 311, 250), (96, 211, 250), [(250, 180, 20, 215, 4, 14), (300, 230, 20, 265, 4, 14)])],
    "971": [("", (176, None), D40, (120, 185, 22, 91.5, 240, 89.5, 250, 320, 36), (112, 343, 250), (110, 231, 250), [(300, 230, 20, 265, 4, 17.5), (350, 250, 20, 300, 5, 17.5)])],
    "1071": [("", (178, None), (60, 120, 20, 18, 11, 100, 10, 64), (152, 210, 22, 127, 260, 100, 310, 360, 45), (140, 437, 350), (130, 302, 350), [(350, 250, 20, 300, 5, 17.5), (450, 350, 24, 400, 5, 17.5)])],
}
# The same for UNICASE. A second top, where the drawing with three stages has another; c1 with three stages likewise; 8: the holes of a flange drawn with eight.
F03 = [(120, 80, 10, 100, 3, 7), (140, 95, 10, 115, 3, 9), (160, 110, 10, 130, 3, 9)]
F33 = [(200, 130, 12, 165, 3.5, 11), (250, 180, 16, 215, 4, 14)]
UNICASE = {
    "02": [("", (298, 299), (20, 40, 6, 6, 6, 32, 5, 22.5), (52, 60, 9, 43, 134, 25, 110, 130, 12), (86, 151, 130), (89, 65, 130), F03)],
    "12": [("", (300, 301), (25, 50, 10, 8, 7, 40, 6, 28), (78, 62, 9, 60, 139, 30, 105, 135, 15), (102, 169, 130), (106, 66, 135), F03)],
    "22": [("", (302, 303), (30, 60, 10, 8, 7, 50, 8, 33), (74, 80, 11, 59, 175, 30, 160, 185, (18, 15)), (125, 225, 200), (125, 100, 200), [(160, 110, 10, 130, 3.5, 9), (200, 130, 12, 165, 3.5, 11)])],
    "32": [("", (304, 305), (40, 80, 16, 12, 8, 70, 5, 43), (96, 120, 13, 79, 214, 40, 185, 210, 20), (155, (258, 257), 200), (155, 103, 210), F33)],
    "42": [("", (306, 307), (45, 90, 16, 14, 9, 80, 5, 48.5), (130, 120, 13, 106, 239, 40, 175, 215, 25), (175, 300, 250), (175, 125, 250), F33)],
    "52": [("", (308, 309), (55, 110, 20, 16, 10, 90, 10, 59), (140, 150, 18, 120, 283, 45, 220, 260, 35), (212, (337, 322), 250), (212, 125, 260), [(250, 180, 16, 215, 4, 14), (300, 230, 20, 265, 4, 14)])],
    "62": [("", (310, 311), (65, 130, 20, 18, 11, 100, 15, 69), (164, 295, 22, 141, 345, 70, 260, 330, 45), (250, 400, 330), (245, 150, 330), [(300, 230, 24, 265, 4, 14)])],
    "72": [("", (312, 313), (75, 140, 20, 20, 12, 125, 7.5, 79.5), (179, 330, 26, 151, 385, 70, 325, 400, 55), (280, 447, 400), (275, 167, 400), [(350, 250, 24, 300, 5, 18)])],
    "82": [("", (314, 315), (90, 170, 24, 25, 14, 140, 15, 95), (215, 400, 33, 178, 472, 90, 360, 450, 55), (315, 508, 450), (309, 197, 450), [(450, 350, 26, 400, 5, 18, 8)])],
    "92": [("", (316, 317), (110, 210, 24, 28, 16, 180, 15, 116), (265, 450, 33, 220, 540, 110, 440, 550, 70), (390, (639, 622), 550), (384, (249, 232), 550), [(450, 350, (26, 28), 400, 5, 18, 8)])],
    "102": [("", (318, 319), (130, 250, 24, 32, 18, 220, 15, 137), (320, 505, 45, 260, 625, 120, 480, 600, 80), (450, (700, 701), 600), (442, 264, 600), [(550, 450, 32, 500, 5, 18, 8)])],
}
# How much lower than the shaft the motor stands behind three stages.
LOWER = {"03": 30, "13": 30, "23": 42.5, "33N": 50, "43": 61, "53": 76}


class Series:
    def __init__(self, name, sizes, selection, tables, gear, single):
        self.name, self.sizes, self.selection, self.tables, self.gear, self.single = name, sizes, selection, tables, gear, single

    def stage(self, size, stage):
        """SK 572.1, SK 573.1; SK 32, SK 33N."""
        name = size[:-1] + stage + (".1" if self.name == "NORDBLOC.1" else "")
        return "33N" if name == "33" else name


class Single(Series):
    def stage(self, size, stage):
        return size + ".1" if stage == "2" else "-"


# The pages of the selection tables and of the tables with the ratios; how a size is written.
SERIES = [Series("NORDBLOC.1", SIZES, (94, 147), (154, 167), r"\d+\.1", lambda gear: gear.endswith("1.1")),
          Series("UNICASE", UNICASE, (226, 274), (276, 296), r"\d+(?:/\d+)?N?", lambda gear: "/" in gear),
          Single("NORDBLOC.1", SINGLE, (94, 147), (150, 153), r"\d+\.1", lambda gear: not gear.endswith("71.1"))]


def of(value, stage):
    return value[stage == "3"] if isinstance(value, tuple) else value


def number(text):
    return float(text.replace(",", "."))


def lines(catalogue, series):
    """The lines of the selection tables: size of the gears, motor, kg, kW, 1/min, N·m, service factor, ratio."""
    words = subprocess.run(["pdftotext", "-bbox", "-f", str(series.selection[0]), "-l", str(series.selection[1]), catalogue, "-"], capture_output=True, text=True, check=True).stdout
    out, wrong, power, type_ = [], [], None, None
    for page in words.split("<page ")[1:]:
        rows = {}
        for x, y, text in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)"[^>]*>([^<]*)</word>', page):
            if 40 < float(x) and 115 < float(y) < 780:
                rows.setdefault(round(float(y)), []).append((float(x), text))
        for y in sorted(rows):  # letters of one line can stand half a point apart
            if y - 1 in rows:
                rows[y - 1] += rows.pop(y)
        for y in sorted(rows):
            row = [text for _, text in sorted(rows[y])]
            whole = " ".join(row)
            values = re.match(r"((?:(?:\d+(?:,\d*)?|-) ){8,9})(.*)$", whole + " ")
            if not values:
                if re.match(r"[\d,]+ [\d,]+ [\d,]+", whole):
                    wrong.append(whole)
                continue
            numbers = values.group(1).split()
            named = re.match(rf"SK ({series.gear}) - (\d+ [A-Z]+)/4 (?:GJL )?([\d.,]+)", values.group(2))
            # The power stands on the first line of its block only, and a mass can follow the type.
            if len(numbers) == 9:
                power = numbers.pop(0)
            if named:
                type_ = named.groups()
            elif "SK" in whole:
                wrong.append(whole)
                continue
            out.append((type_[0], type_[1], number(type_[2]), number(power), *(number(v) for v in numbers[:4])))
    return out, wrong


def motors(page):
    """The columns under a drawing: motor -> its sizes."""
    table = page[re.search(r"A60|\uf02660", page).end():].replace("SP / LP", "SP/LP").replace("MHP", "MP").replace("80 SP/SP", "80 SP/LP").replace("250 WP1)", "250 WP")  # as the other pages have it
    head = re.findall(r"(\d+) ([A-Z]+(?:/[A-Z]+)?)(?=\s|$)", table.split("\n")[0].replace("1)", ""))
    rows = {}
    for line in table.split("\n")[1:]:
        found = re.match(r"\s*(?:[A-Z*]\s+)?(g1|k1|g|k|o|m|n|p|i)(?: / \w+)?\s{2,}(.*)$", line)
        if found:
            rows[found.group(1)] = [number(x) if x != "-" else 0.0 for x in re.findall(r"(-?\d+(?:,\d+)?|-)(?: / \d+(?:,\d+)?)?", found.group(2))][: len(head)]
    out = {}
    for i, (frame, kinds) in enumerate(head):
        for kind in kinds.split("/"):
            out[f"{frame} {kind}"] = {key: values[i] for key, values in rows.items() if i < len(values)}
    return out


def clean(value):
    value = round(value, 3)
    return int(value) if value == int(value) else value


def main():
    catalogue = sys.argv[1]
    for series in SERIES:
        make(catalogue, series)


def shapes(gear, build, stage, m):
    """The forms of a motor with its gears, by its column under the drawing."""
    prefix, _, shaft, foot, (height, top, width), (bottom, over, broad), flanges = build
    d, length, thread, b, h, key, end, whole = shaft
    common = dict(shaft=d, shaft_length=length, shaft_thread=thread, shaft_thread_depth=THREAD[thread], key_width=b, key_height=h, key_length=key, key_end=end, key_over=whole)
    gears = m["k"] - m["o"] - length
    behind = dict(frame=m["g"], box_height=m["g1"], box_width=m["p"], box_length=m["n"], box_from=m["m"])
    drop = height - (m["i"] + m["g"] / 2) if "i" in m else LOWER.get(gear, 0)
    if abs(drop) > 0.3:
        behind["motor_drop" if drop > 0 else "motor_rise"] = abs(drop)
    first, along, hole, edge, long_, pad, across, wide, thick = foot
    made = {f"{prefix}B3": {**common, **behind, "body_length": m["k"] - length, "gear_length": gears, "gear_width": width, "gear_top": of(top, stage) - height, "shaft_height": height, "foot_across": across, "foot_along": along,
                            "foot_from_shaft": first - length, "foot_hole": hole, "foot_end": first - edge, "foot_width": wide, "foot_length": long_, "foot_pad": pad, "foot_thickness": of(thick, stage)}}
    whole_ = m.get("k1", m["k"])
    for a1, b1, c1, e1, f1, s1, *count in flanges:
        made[f"{prefix}F{a1}"] = {**common, **behind, "body_length": whole_ - length, "gear_length": whole_ - m["o"] - length, "gear_width": broad, "gear_top": of(over, stage), "gear_bottom": bottom,
                                  "flange_round": a1, "flange_thickness": of(c1, stage), "pilot": b1, "pilot_height": f1, "bolt_circle": e1, "hole": s1, **({"hole_count": count[0]} if count else {})}
    return made


def make(catalogue, series):
    print(series.name)
    pages = subprocess.run(["pdftotext", "-layout", catalogue, "-"], capture_output=True, text=True, check=True).stdout.split("\f")
    found, dropped, without = {}, 0, set()
    every, wrong = lines(catalogue, series)
    ratios, gear = {}, None  # which each size is built with, by the tables of powers
    for page in pages[series.tables[0] - 1:series.tables[1]]:
        for line in page.split("\n"):
            gear = (re.findall(rf"SK ({series.gear})", line) or [gear])[-1]
            ratios.setdefault(gear, set()).update(map(number, re.findall(r"(?<![\d,])\d+,\d\d(?![\d,])", line)))
    # A misprint: page 264 calls the nine ratios of SK 73 - 160 LP by the name of SK 72, whose block stands above them.
    every = [("73", *one[1:]) if one[:2] == ("72", "160 LP") and one[7] not in ratios["72"] and one[7] in ratios["73"] else one for one in every]
    sold = {}  # the motors a ratio is listed with: some that come only with a motor of their own are not in those tables
    for gear, motor, *_, ratio in every:
        sold.setdefault((gear, ratio), set()).add(motor)

    def known(gear, ratio):
        return ratio in ratios[gear] or (len(sold[gear, ratio]) > 2 and min(ratios[gear]) < ratio < max(ratios[gear]))

    order = {}  # as the catalogue has them
    for gear, motor, mass, power, speed, torque, factor, ratio in every:
        order.setdefault((gear, motor, power, speed, torque, factor, ratio, mass), len(order))
        if series.single(gear):  # another build
            continue
        # Motors of 0.12 kW turn at 1370, those of 37 kW at 1485.
        if not 1340 <= (speed + 0.5) * ratio or not (speed - 0.5) * ratio <= 1500 or abs(torque / (9550 * power * ratio / 1430) - 1) > 0.065 or not known(gear, ratio):
            wrong.append((gear, motor, power, speed, torque, factor, ratio))
        elif factor < 1.0:
            dropped += 1
        else:
            found.setdefault(gear, []).append((gear, motor, power, speed, torque, factor, ratio, mass))
    for name, builds in series.sizes.items():
        sizes, products = {}, {}
        for build in builds:
            for stage, page in zip("23", build[1]):
                if page is None:
                    continue
                gear = series.stage(name, stage)
                for motor, m in motors(pages[page - 1]).items():
                    for form, size in shapes(gear, build, stage, m).items():
                        sizes[f"{gear} {motor} {form}"] = {k: clean(v) for k, v in size.items()}
        for gear, motor, power, speed, torque, factor, ratio, mass in sorted(found.get(series.stage(name, "2"), []) + found.get(series.stage(name, "3"), []), key=order.get):
            forms = [key for key in sizes if key.startswith(f"{gear} {motor} ")]
            if not forms:
                without.add(f"SK {gear} - {motor}/4")
                continue
            label = f"SK {gear} - {motor}/4 i={ratio:.2f}".replace(".", ",").replace(f"SK {gear}".replace(".", ","), f"SK {gear}")
            one = {"name": label, "type": "geared", "power": power, "rated_torque": torque, "peak_torque": round(torque * min(factor, ROTOR[motor][1]), 1), "rated_speed": speed, "ratio": ratio,
                   "inertia": float(f"{ROTOR[motor][0] * ratio * ratio:.3g}"), "mass": mass}
            one["forms"] = [{"name": key.split(" ", 3)[3], "size": key} for key in forms]
            products[label] = one
        used = {form["size"] for one in products.values() for form in one["forms"]}
        write(series, name, {key: size for key, size in sizes.items() if key in used}, list(products.values()))
    print("No drawing, left out:", ", ".join(sorted(without)) or "none")
    print(f"{dropped} lines with a service factor under 1 left out; {len(wrong)} not read:", *wrong[:40], sep="\n  ")


NOTE = ("The values are those of the output shaft. The peak torque is the least of what the gears take at a service factor of 1 (M2max) and what the motor gives at standstill. "
        "The inertia is the rotor's times the ratio squared, from catalogue M7000, without the gears. B3: with feet; F160: with a flange of 160 mm. Choices with a service factor under 1 are left out; which factor a machine needs, the catalogue says. "
        "The housing is drawn simplified, the outside, the mounting and the shaft are to size; no brake.")


def write(series, name, sizes, products):
    two, three = (f"SK {series.stage(name, stage)}" for stage in "23")
    both = two + (f" and {three}" if any(one["name"].startswith(three + " ") for one in products) else "")
    folder = DRIVES / f"nord_sk{name}"
    folder.mkdir(parents=True, exist_ok=True)
    data = {"format": 1, "maker": "NORD", "source": SOURCE, "size_source": SOURCE, "size_note": NOTE, "sizes": sizes, "motors": products}
    target, words_file = folder / "drives.json", folder / "package.json"
    old = json.loads(target.read_text(encoding="utf-8")) if target.is_file() else {}
    for key, size in old.get("sizes", {}).items():  # the maker's models that were added since
        if size.get("model") and key in sizes:
            sizes[key]["model"] = size["model"]
    version = json.loads(words_file.read_text(encoding="utf-8"))["version"] if words_file.is_file() else VERSION

    def span(key):
        values = [one[key] for one in products]
        return f"{clean(min(values))} to {clean(max(values))}"

    words = {"id": folder.name, "name": f"{series.name} geared motors {both}", "category": "drives", "kind": "drives", "maker": "NORD", "version": version,
             "summary": f"{len(products)} helical geared motors {both}, IE3, 400 V 50 Hz, with feet or a flange: power, torque, speed, ratio, inertia and mass",
             "facts": [{"name": "Geared motors", "value": len(products)}, {"name": "Rated power", "value": span("power"), "unit": "kW"}, {"name": "Rated torque", "value": span("rated_torque"), "unit": "N·m"},
                       {"name": "Speed", "value": span("rated_speed"), "unit": "rpm"}, {"name": "Ratio", "value": span("ratio")}],
             "licence": "Facts from the maker's published data; no drawings or texts of the maker. The file itself: CC0-1.0", "source": SOURCE,
             "note": NOTE + " Check the values against the maker's current data before ordering."}
    words_file.write_text(json.dumps(words, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if not target.is_file():
        target.write_text("{}\n", encoding="utf-8")
    models.save(folder, data)
    print(folder.name, len(products), "products,", sum(len(one["forms"]) for one in products), "with their mountings,", len(sizes), "sizes")


if __name__ == "__main__":
    main()
