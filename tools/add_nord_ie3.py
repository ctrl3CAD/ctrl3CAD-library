#!/usr/bin/env python3
"""Writes the package of NORD's IE3 motors: 2, 4 and 6 poles, on feet or a flange, with and without a brake.

    tools/add_nord_ie3.py

The tables are those of catalogue M7000, issue 1425: the values of pages C2, C8 and C10 (400 V, 50 Hz),
the brakes of B4 (the standard one of each 4-pole motor), the sizes of D2 to D13. Every torque is checked
by its power and speed. A motor the catalogue gives no size for has its values only. Models of the maker
that were added stay. After it run tools/make_index.py.
"""
import json
from pathlib import Path

import models

FOLDER = Path(__file__).resolve().parent.parent / "packages" / "drives" / "nord_ie3"
SOURCE = "https://media.nord.com/res/Document/253286.pdf"
NOTE = ("Catalogue M7000, issue 1425; depths of the centre threads by DIN 332-2, the eight holes of the flange of 450 mm by IEC 60072-1. The peak torque is the one at standstill (MA). "
        "BRE: with the brake that is standard for the motor, its torque, mass and inertia counted in.")

# Type, kW, rpm, N·m, A at 400 V, MA/MN, kg·m2, kg.
VALUES = """
63 SP/4 0.12 1370 0.84 0.39 2.7 0.00024 3.8|63 LP/4 0.18 1385 1.24 0.59 3.3 0.00033 4.7|71 SP/4 0.25 1415 1.69 0.70 3.2 0.00086 6.1|71 LP/4 0.37 1405 2.51 0.91 2.8 0.0011 7.2
80 SP/4 0.55 1420 3.70 1.29 2.6 0.00145 9.7|80 LP/4 0.75 1415 5.06 1.79 3.0 0.0019 10.2|90 SP/4 1.1 1430 7.35 2.38 3.6 0.0034 15.1|90 LP/4 1.5 1415 10.1 3.23 3.3 0.0039 16.8
100 LP/4 2.2 1460 14.4 4.68 3.6 0.0074 24.5|100 AP/4 3 1450 19.8 6.26 3.2 0.0086 27.4|112 MP/4 4 1440 26.5 7.85 3.3 0.014 35.5|132 SP/4 5.5 1465 35.8 10.9 3.9 0.032 55
132 MP/4 7.5 1460 49 15.7 3.9 0.035 62|160 SP/4 9.2 1470 59.8 16.7 2.9 0.067 93|160 MP/4 11 1465 71.7 20.5 2.9 0.067 93|160 LP/4 15 1465 97.8 27.9 3.8 0.092 122
180 MP/4 18.5 1480 119 34 3.4 0.16 155|180 LP/4 22 1475 142 39.3 2.8 0.16 155|225 RP/4 30 1485 193 56.2 3.0 0.49 315|225 SP/4 37 1485 238 68.2 2.9 0.54 330
225 MP/4 45 1485 289 81.7 3.0 0.67 365|250 WP/4 55 1480 355 96.1 2.6 0.82 400
63 SP/2 0.18 2750 0.63 0.45 3.3 0.00021 3.8|63 LP/2 0.25 2770 0.86 0.57 3.2 0.00024 4.7|71 SP/2 0.37 2845 1.24 0.88 3.4 0.00035 6.1|71 LP/2 0.55 2820 1.86 1.22 3.8 0.00046 7.2
80 SP/2 0.75 2870 2.50 1.57 3.9 0.000897 9.7|90 RP/2 1.1 2865 3.67 2.14 3.0 0.00145 15.1|90 SP/2 1.5 2875 4.98 3.01 3.5 0.0016 15.1|90 LP/2 2.2 2895 7.26 4.58 3.9 0.0023 16.8
112 SP/2 3 2940 9.74 5.81 4.6 0.0069 35.5|112 MP/2 4 2920 13.08 7.36 3.6 0.00769 35.5|132 SP/2 5.5 2945 17.84 9.96 4.3 0.0155 55|132 MP/2 7.5 2945 24.32 13.35 4.2 0.02 55
71 RP/6 0.12 935 1.23 0.46 2.3 0.00091 6.1|71 SP/6 0.18 935 1.84 0.61 3.3 0.0015 6.1|80 RP/6 0.25 940 2.54 0.76 2.0 0.0017 9.7|80 SP/6 0.37 940 3.76 1.07 2.8 0.00264 9.7
90 RP/6 0.55 950 5.53 1.35 2.2 0.005 15.1|90 SP/6 0.75 945 7.58 2.00 2.9 0.005 15.1|100 SP/6 1.1 955 11 2.68 2.5 0.0092 24.5|100 LP/6 1.5 955 15 3.97 3.5 0.0128 24.5
112 MP/6 2.2 965 21.77 5.51 3.6 0.018 35.5|132 SP/6 3 975 29.38 6.87 3.1 0.038 55|132 MP/6 4 965 39.59 8.55 2.4 0.0377 55
"""
# The standard brake of the 4-pole motors, N·m; what a brake adds: kg, 10^-3 kg·m2.
BRAKE = {"63 SP": 5, "63 LP": 5, "71 SP": 5, "71 LP": 5, "80 SP": 10, "80 LP": 10, "90 SP": 20, "90 LP": 20, "100 LP": 40, "100 AP": 40, "112 MP": 60, "132 SP": 60, "132 MP": 100, "160 SP": 150,
         "160 MP": 150, "160 LP": 250, "180 MP": 250, "180 LP": 250, "225 SP": 400, "225 MP": 800}
ADDS = {5: (2, .015), 10: (3, .045), 20: (5.5, .173), 40: (7, .45), 60: (10, .86), 100: (14, 1.22), 150: (19, 2.85), 250: (27, 7.18), 400: (39, 21.5), 800: (62, 42)}

# Which types have which size: 100 is of the series APAB, that of 4 poles.
SIZED = {"63": ("SP/4", "LP/4", "SP/2", "LP/2"), "71": ("SP/4", "LP/4", "SP/2", "LP/2", "RP/6", "SP/6"), "80": ("SP/4", "LP/4", "SP/2", "RP/6", "SP/6"), "90": ("SP/4", "LP/4", "RP/2", "SP/2", "LP/2", "RP/6", "SP/6"),
         "100": ("LP/4", "AP/4"), "112": ("MP/4", "MP/2", "MP/6"), "132": ("SP/4", "MP/4", "SP/2", "MP/2", "SP/6", "MP/6"), "160": ("SP/4", "MP/4", "LP/4"), "180": ("MP/4", "LP/4"), "225": ("SP/4", "MP/4")}
# Shaft: D, E, F, its height, GA, EB, centre thread, its depth.
SHAFT = {63: (11, 23, 4, 4, 12.5, 16, 4, 10), 71: (14, 30, 5, 5, 16, 20, 5, 12.5), 80: (19, 40, 6, 6, 21.5, 32, 6, 16), 90: (24, 50, 8, 7, 27, 40, 8, 19), 100: (28, 60, 8, 7, 31, 50, 10, 22),
         112: (28, 60, 8, 7, 31, 50, 10, 22), 132: (38, 80, 10, 8, 41, 70, 12, 28), 160: (42, 110, 12, 8, 45, 90, 16, 36), 180: (48, 110, 14, 9, 51.5, 100, 16, 36), 225: (60, 140, 18, 11, 64, 125, 20, 42)}
# Feet: A, AA, AB, B, BB, HA, K, C; B and BB can go by the type.
FEET = {63: (100, 21, 120, 80, 105, 9, 7, 40), 71: (112, 24, 136, 90, 108, 10, 7, 45), 80: (125, 30, 160, 100, 125, 11, 10, 50), 90: (140, 34, 174, 125, 155, 12, 10, 56), 100: (160, 40, 200, 140, 175, 18, 12, 63),
        112: (190, 40, 224, 140, 175, 15, 12, 70), 132: (216, 58, 260, 178, 218, 18, 12, 89), 160: (254, 72, 318, 210, 264, 25, 14.5, 108), 180: (279, 88.5, 340, 241, 281, 27, 14.5, 121), 225: (356, 79, 443, 286, 359, 20, 20, 149)}
LONGER = {"160 LP": (254, 308), "180 LP": (279, 319), "225 MP": (311, 359)}
# Flange B5: LA, M, N, P, S, T; face B14: M, N, P, thread, its depth, T.
B5 = {63: (10, 115, 95, 140, 9, 3), 71: (10, 130, 110, 160, 9, 3.5), 80: (11, 165, 130, 200, 11, 3.5), 90: (11, 165, 130, 200, 11, 3.5), 100: (15, 215, 180, 250, 13.5, 4), 112: (15, 215, 180, 250, 13, 4),
      132: (20, 265, 230, 300, 13, 4), 160: (20, 300, 250, 350, 17.5, 5), 180: (14, 300, 250, 350, 17.5, 5), 225: (20, 400, 350, 450, 17.5, 5)}
B14 = {63: (75, 60, 90, 5, 8, 2.5), 71: (85, 70, 105, 6, 12, 2.5), 80: (100, 80, 120, 6, 12, 3), 90: (115, 95, 140, 8, 15, 3), 100: (130, 110, 160, 8, 16, 4), 112: (130, 110, 160, 8, 12, 3.5), 132: (165, 130, 200, 10, 18, 3.5)}
# AC; without a brake: L, AD, AG, HH, LL.
BODY = {63: (123, 215, 115, 100, 12, 100), 71: (138, 244, 124, 100, 20, 100), 80: (156, 276, 142, 114, 22, 114), 90: (176, 326, 147, 114, 26, 114), 100: (194, 366, 170, 111, 32, 112), 112: (218, 411, 179, 114, 35, 114),
        132: (258, 491, 204, 122, 47, 122), 160: (310, 602, 242, 186, 52, 186), 180: (348, 726, 259, 186, 54, 186), 225: (443, 882, 347, 245, 94, 245)}
# With a brake: L, AD, AG, HH, LL.
BRAKED = {63: (271, 123, 89, 19, 134), 71: (302, 132, 89, 27, 134), 80: (340, 142, 108, 26, 153), 90: (401, 147, 108, 30, 153), 100: (448, 170, 111, 32, 165), 112: (505, 182, 108, 39, 153),
          132: (598, 201, 139, 40, 185), 160: (737, 242, 186, 52, 186), 180: (851, 259, 186, 54, 186), 225: (1062, 347, 245, 94, 245)}
LENGTH = {("160 LP", False): 646, ("160 LP", True): 781}


def sizes(motor, braked):
    h = int(motor.split()[0])
    d, e, f, high, ga, eb, thread, depth = SHAFT[h]
    length, ad, ag, hh, ll = BRAKED[h] if braked else BODY[h][1:]
    length = LENGTH.get((motor, braked), length)
    same = dict(shaft=d, shaft_length=e, key_width=f, key_height=high, key_over=ga, key_length=eb, key_end=(e - eb) / 2, shaft_thread=thread, shaft_thread_depth=depth, frame=BODY[h][0], body_length=length - e,
                box_height=ad, box_width=ag, box_length=ll, box_from=hh)
    a, aa, ab, b, bb, ha, k, c = FEET[h]
    b, bb = LONGER.get(motor, (b, bb))
    yield "B3", dict(same, shaft_height=h, foot_across=a, foot_along=b, foot_from_shaft=c, foot_hole=k, foot_width=ab, foot_pad=aa, foot_length=bb, foot_thickness=ha)
    la, m, n, p, s, t = B5[h]
    yield "B5", dict(same, flange_round=p, flange_thickness=la, pilot=n, pilot_height=t, bolt_circle=m, hole=s, **({"hole_count": 8} if m >= 400 else {}))
    if h in B14:
        m, n, p, s, deep, t = B14[h]
        yield "B14", dict(same, flange_round=p, pilot=n, pilot_height=t, bolt_circle=m, thread=s, thread_depth=deep)


def main():
    shared, motors = {}, []
    for line in VALUES.strip().replace("\n", "|").split("|"):
        frame, code, *numbers = line.split()
        kw, rpm, torque, amps, start, inertia, mass = map(float, numbers)
        if abs(9549.3 * kw / rpm / torque - 1.0) > 0.015:
            raise SystemExit(f"{line}: the torque does not go with the power and the speed")
        name, motor = f"{frame} {code}", f"{frame} {code.split('/')[0]}"
        for brake in [0] + ([BRAKE[motor]] if code.endswith("/4") and motor in BRAKE else []):
            kg, more = ADDS.get(brake, (0, 0))
            one = dict(name=name + (f" BRE {brake}" if brake else ""), type="induction", power=kw, rated_torque=torque, peak_torque=round(torque * start, 2), rated_speed=rpm,
                       inertia=float(f"{inertia + more / 1000:.4g}"), mass=round(mass + kg, 1), rated_current=amps)
            if brake:
                one["brake_torque"] = brake
            if code in SIZED.get(frame, ()):
                one["forms"] = []
                for form, size in sizes(motor, bool(brake)):
                    size = {k: int(v) if v == int(v) else v for k, v in size.items()}
                    # Types that look the same share a size.
                    key = next((k for k, v in shared.items() if v == size), None)
                    if key is None:
                        key = f"{motor}{' BRE' if brake else ''} {form}"
                        shared[key] = size
                    one["forms"].append(dict(name=form, size=key))
            motors.append({k: int(v) if isinstance(v, float) and v == int(v) else v for k, v in one.items()})
    data = dict(format=1, maker="NORD", source=SOURCE, size_source=SOURCE, size_note=NOTE, sizes=shared, motors=motors)
    words_file, target = FOLDER / "package.json", FOLDER / "drives.json"
    for key, size in json.loads(target.read_text(encoding="utf-8")).get("sizes", {}).items():
        if size.get("model") and key in shared:
            shared[key]["model"] = size["model"]
    words = json.loads(words_file.read_text(encoding="utf-8"))

    def span(key):
        values = [m[key] for m in motors]
        return f"{min(values):g} to {max(values):g}"
    words.update(name="IE3 motors", source=SOURCE, note=NOTE + " Check the values against the maker's current data before ordering.",
                 summary=f"{len(motors)} three-phase motors IE3, 2, 4 and 6 poles, 400 V 50 Hz, with feet (B3), a flange (B5) or a face (B14), with and without a brake: power, torque, speed, inertia, mass and current",
                 facts=[dict(name="Motors", value=len(motors)), dict(name="Rated power", value=span("power"), unit="kW"), dict(name="Rated torque", value=span("rated_torque"), unit="N·m"),
                        dict(name="Speed", value=span("rated_speed"), unit="rpm")])
    words_file.write_text(json.dumps(words, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    models.save(FOLDER, data)
    print(len(motors), "motors,", len(shared), "sizes,", sum(len(m.get("forms", [])) for m in motors), "products with a model; without:", ", ".join(m["name"] for m in motors if "forms" not in m))


if __name__ == "__main__":
    main()
