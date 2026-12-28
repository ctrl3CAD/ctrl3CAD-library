#!/usr/bin/env python3
"""Writes the packages of NORD's helical geared motors NORDBLOC.1, one for each size of the gears.

    tools/add_nord_geared.py G1000.pdf

The catalogue is G1000, IE3, 50 Hz, issue 4525 (English). Powers, speeds, torques, ratios and masses
are read from its selection tables, the sizes of the motors from the tables under its drawings; the
sizes of the gears are read off the drawings themselves and stand below. Every line is checked: the
speed by the ratio, the torque by the power, the ratio by the tables of what each size is built with.
A motor without a column under the drawing is left out and named. Needs pdftotext (poppler).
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
         "180 MP": (0.16, 3.4), "180 LP": (0.16, 2.8), "225 RP": (0.49, 3.0), "225 SP": (0.54, 2.9)}

# By size: page of the drawing with two and with three stages; shaft: diameter, length, thread, key b, h, length, from the end, over it;
# foot: first hole from the shaft's end, along, hole, front edge from the shaft's end, length, pad, across, width, thickness;
# the axis' height, the top over the floor, the housing's width; behind a flange the bottom under the axis, the top over it;
# flanges: a1, b1, c1, e1, f1, s1.
D20 = (20, 40, 6, 6, 6, 32, 4, 22.5)
D25 = (25, 50, 10, 8, 7, 40, 5, 28)
D30 = (30, 60, 10, 8, 7, 50, 7, 33)
D35 = (35, 70, 12, 10, 8, 60, 5, 38)
THREAD = {6: 16, 10: 22, 12: 28, 16: 36, 20: 42}  # depth, DIN 332-2 form D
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


def number(text):
    return float(text.replace(",", "."))


def lines(catalogue):
    """The lines of the selection tables: size of the gears, motor, kg, kW, 1/min, N·m, service factor, ratio."""
    words = subprocess.run(["pdftotext", "-bbox", "-f", "94", "-l", "147", catalogue, "-"], capture_output=True, text=True, check=True).stdout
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
            values = re.match(r"((?:(?:\d+(?:,\d+)?|-) ){8,9})(.*)$", whole + " ")
            if not values:
                if re.match(r"[\d,]+ [\d,]+ [\d,]+", whole):
                    wrong.append(whole)
                continue
            numbers = values.group(1).split()
            named = re.match(r"SK (\d+\.1) - (\d+ [A-Z]+)/4 (?:GJL )?([\d.,]+)", values.group(2))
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
    table = page[page.index("A60"):].replace("SP / LP", "SP/LP").replace("MHP", "MP")  # as the other pages have it
    head = re.findall(r"(\d+) ([A-Z]+(?:/[A-Z]+)?)(?=\s|$)", table.split("\n")[0])
    rows = {}
    for line in table.split("\n")[1:]:
        found = re.match(r"\s*(?:[A-Z]\s+)?(g1|k1|g|k|o|m|n|p|i)(?: / \w+)?\s{2,}(.*)$", line)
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
    pages = subprocess.run(["pdftotext", "-layout", catalogue, "-"], capture_output=True, text=True, check=True).stdout.split("\f")
    found, dropped, without = {}, 0, set()
    every, wrong = lines(catalogue)
    ratios, gear = {}, None  # which each size is built with, by the tables of powers
    for page in pages[153:167]:
        for line in page.split("\n"):
            gear = (re.findall(r"SK (\d+\.1)", line) or [gear])[-1]
            ratios.setdefault(gear, set()).update(map(number, re.findall(r"(?<![\d,])\d+,\d\d(?![\d,])", line)))
    for gear, motor, mass, power, speed, torque, factor, ratio in every:
        if gear.endswith("1.1"):  # one stage: another build
            continue
        # Motors of 0.12 kW turn at 1370, those of 37 kW at 1485.
        if not 1340 <= (speed + 0.5) * ratio or not (speed - 0.5) * ratio <= 1500 or abs(torque / (9550 * power * ratio / 1430) - 1) > 0.065 or ratio not in ratios[gear]:
            wrong.append((gear, motor, power, speed, torque, factor, ratio))
        elif factor < 1.0:
            dropped += 1
        else:
            found.setdefault(gear[:-3] + "2", []).append((gear, motor, power, speed, torque, factor, ratio, mass))
    for name, builds in SIZES.items():
        sizes, products = {}, {}
        for prefix, at, shaft, foot, (height, top, width), (bottom, over, broad), flanges in builds:
            d, length, thread, b, h, key, end, whole = shaft
            common = dict(shaft=d, shaft_length=length, shaft_thread=thread, shaft_thread_depth=THREAD[thread], key_width=b, key_height=h, key_length=key, key_end=end, key_over=whole)
            for stage, page in zip("23", at):
                if page is None:
                    continue
                for motor, m in motors(pages[page - 1]).items():
                    gears = m["k"] - m["o"] - length
                    behind = dict(frame=m["g"], box_height=m["g1"], box_width=m["p"], box_length=m["n"], box_from=m["m"])
                    drop = height - (m["i"] + m["g"] / 2)
                    if abs(drop) > 0.3:
                        behind["motor_drop"] = drop
                    first, along, hole, edge, long_, pad, across, wide, thick = foot
                    made = {f"{prefix}B3": {**common, **behind, "body_length": m["k"] - length, "gear_length": gears, "gear_width": width, "gear_top": top - height, "shaft_height": height, "foot_across": across, "foot_along": along,
                                            "foot_from_shaft": first - length, "foot_hole": hole, "foot_end": first - edge, "foot_width": wide, "foot_length": long_, "foot_pad": pad, "foot_thickness": thick}}
                    whole_ = m.get("k1", m["k"])
                    for a1, b1, c1, e1, f1, s1 in flanges:
                        made[f"{prefix}F{a1}"] = {**common, **behind, "body_length": whole_ - length, "gear_length": whole_ - m["o"] - length, "gear_width": broad, "gear_top": over, "gear_bottom": bottom,
                                                  "flange_round": a1, "flange_thickness": c1, "pilot": b1, "pilot_height": f1, "bolt_circle": e1, "hole": s1}
                    for form, size in made.items():
                        sizes[f"{name[:-1]}{stage}.1 {motor} {form}"] = {k: clean(v) for k, v in size.items()}
        for gear, motor, power, speed, torque, factor, ratio, mass in found[name]:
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
        write(name, {key: size for key, size in sizes.items() if key in used}, list(products.values()))
    print("No drawing, left out:", ", ".join(sorted(without)) or "none")
    print(f"{dropped} lines with a service factor under 1 left out; {len(wrong)} not read:", *wrong[:40], sep="\n  ")


NOTE = ("The values are those of the output shaft. The peak torque is the least of what the gears take at a service factor of 1 (M2max) and what the motor gives at standstill. "
        "The inertia is the rotor's times the ratio squared, from catalogue M7000, without the gears. B3: with feet; F160: with a flange of 160 mm. Choices with a service factor under 1 are left out; which factor a machine needs, the catalogue says. "
        "The housing is drawn simplified, the outside, the mounting and the shaft are to size; no brake.")


def write(name, sizes, products):
    two, three = f"SK {name}.1", f"SK {name[:-1]}3.1"
    both = two + (f" and {three}" if any(three in one["name"] for one in products) else "")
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

    words = {"id": folder.name, "name": f"NORDBLOC.1 geared motors {both}", "category": "drives", "kind": "drives", "maker": "NORD", "version": version,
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
