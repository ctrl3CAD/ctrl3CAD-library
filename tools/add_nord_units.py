#!/usr/bin/env python3
"""Writes the packages of NORD's parallel shaft, helical bevel and worm geared motors.

    tools/add_nord_units.py G1000.pdf

The catalogue is G1000, IE3, 50 Hz, issue 4525 (English). Powers, speeds, torques, ratios and masses
are read from its selection tables, the sizes of the motors from the tables under its drawings; the
sizes of the gears are read off the drawings themselves and stand below. Every line is checked: the
speed by the ratio, the torque by the power, the ratio by the tables of what each size is built with
or by two other motors that have it too.
A motor without a column under the drawing is left out and named; so are gears behind gears
(SK 2282/02). Needs pdftotext (poppler).
"""
import json
import re
import subprocess
import sys

import models
from add_nord_geared import DRIVES, ROTOR, SOURCE, VERSION, clean, number

THREAD = {5: 12.5, 6: 16, 10: 22, 12: 28, 16: 36, 20: 42, 24: 50, 30: 60, 36: 74}  # depth, DIN 332-2 form D
# Shafts: diameter, length, thread, key b, h, length, from the end, over it.
D20 = (20, 40, 6, 6, 6, 32, 4, 22.5)
D25 = (25, 50, 10, 8, 7, 40, 5, 28)
D30 = (30, 60, 10, 8, 7, 50, 5, 33)
D35 = (35, 70, 12, 10, 8, 60, 5, 38)
D35B = (35, 70, 12, 10, 8, 56, 7, 38)
D45 = (45, 90, 16, 14, 9, 80, 5, 48.5)
D60 = (60, 120, 20, 18, 11, 100, 10, 64)
# Flanges by their diameter: b1, c1, e1, f1, s1, holes.
F120, F140, F160 = (120, 80, 10, 100, 3, 7, 4), (140, 95, 10, 115, 3, 9, 4), (160, 110, 10, 130, 3.5, 9, 4)
F200, F250, F300 = (200, 130, 12, 165, 3.5, 11, 4), (250, 180, 15, 215, 4, 13.5, 4), (300, 230, 20, 265, 4, 14, 4)
F350, F400, F450 = (350, 250, 20, 300, 5, 18, 4), (400, 300, 20, 350, 5, 17.5, 4), (450, 350, 16, 400, 5, 17.5, 8)
F450B, F550, F660 = (450, 350, 22, 400, 5, 18, 8), (550, 450, 28, 500, 5, 18, 8), (660, 550, 32, 600, 6, 22, 8)


def solid(shaft):
    d, length, thread, b, h, key, end, over = shaft
    out = dict(shaft=d, shaft_length=length, shaft_thread=thread, shaft_thread_depth=THREAD[thread], key_width=b, key_height=h, key_over=over)
    return {**out, **({"key_length": key, "key_end": end} if key else {})}


def hollow(bore, outside, length, key, over):
    return dict(bore=bore, shaft=outside, bore_length=length, key_width=key, key_over=over)


def flange(of):
    a1, b1, c1, e1, f1, s1, count = of
    return {"flange_round": a1, "flange_thickness": c1, "pilot": b1, "pilot_height": f1, "bolt_circle": e1, "hole": s1, **({"hole_count": count} if count != 4 else {})}


def motor(m, side):
    return dict(frame=m["g"], box_height=m["g1"], box_width=m["p"], box_length=m["n"], box_from=m["m"], **side)


# --- Parallel shafts. By gear: page; from the reference plane of the catalogue (the end of the hollow shaft or of the
# centring) to the mounting face; from there to the housing, its depth, width, below the axis, the whole height, the motor's
# axis over the shaft's; the eye: from the reference plane, over the axis, its hole, its width; shafts; what else is at the
# face; flanges.
PARALLEL = {
    "0182": [("0182.1", 430, 2, (0, 100, 141, 74, 254, 100), (25, 140, 14, 10), D25, (25, 40, 104, 8, 28.3), {"bolt_circle": 86, "thread": 8, "thread_depth": 15, "hole_angle": 90}, [F160])],
    "0282": [("0282.1", 431, 3, (9, 118, 160, 79, 256, 114), (43.5, 158, 14, 12), D25, (25, 45, 120, 8, 28.3), {"pilot": 80, "pilot_height": 3, "collar": 110}, [F160])],
    "1282": [("1282.1", 434, 3, (8, 155, 168, 94, 300, 137), (45, 165, 11, 14), D30, (30, 50, 161, 8, 33.3), {"pilot": 80, "pilot_height": 3, "collar": 140}, [F200]),
             ("1382.1", 438, 3, (8, 155, 168, 94, 300, 137), (45, 165, 11, 14), D30, (30, 50, 158, 8, 33.3), {"pilot": 80, "pilot_height": 3, "collar": 140}, [F200]),
             ("1282", 441, 0, (4, 115, 157, 77, 260, 122), (34, 165, 11, 14), D30, (30, 45, 122, 8, 33.3), {}, [F200])],
    "2282": [(g, p, 0, (5, 126, 191, 90, 327, rise), (38, 211, 14, 16), D35, (35, 50, 139, 10, 38.3), {}, [(250, 180, 16, 215, 4, 13.5, 4)]) for g, p, rise in (("2282", 442, 147), ("2382", 443, 104.5))],
    "3282": [(g, p, 0, (6, 162, 226, 106, 384, rise), (39, 250, 14, 18), D45, (40, 55, 174, 12, 43.3), {}, [F250, (300, 230, 20, 265, 4, 13.5, 4)]) for g, p, rise in (("3282", 444, 178), ("3382", 445, 128))],
    "4282": [(g, p, 0, (7, 181, 255, 123, 439, rise), (48, 281, 22, 22), (55, 110, 20, 16, 10, 90, 10, 59), (50, 70, 195, 14, 53.8), {}, [F300]) for g, p, rise in (("4282", 446, 206), ("4382", 447, 145))],
    "5282": [(g, p, 0, (7.5, 215, 306, 144, 520, rise), (53, 341, 22, 28), (65, 130, 20, 18, 11, 100, 15, 69), (60, 85, 230, 18, 64.4), {}, [F350]) for g, p, rise in (("5282", 448, 251), ("5382", 449, 175))],
    "6282": [(g, p, 0, (8.5, 273, 344, 167, 570, 281), (70, 357, 26, 35), (75, 140, 20, 20, 12, 125, 7.5, 79.5), (70, 100, 290, 20, 74.9), {}, [F400, F450]) for g, p in (("6282", 450), ("6382", 451))],
    "7282": [(g, p, 0, (6, 298, 410, 196, 654, 316), (70, 399, 26, 40), (90, 170, 24, 25, 14, 140, 15, 95), (80, 110, 310, 22, 85.4), {}, [F450B, F550]) for g, p in (("7282", 452), ("7382", 453))],
    "8282": [(g, p, 0, (7, 352, 470, 225, 748, 360), (83, 465, 31, 50), (110, 210, 24, 28, 16, 180, 15, 116), (100, 130, 366, 28, 106.4), {}, [F550]) for g, p in (("8282", 454), ("8382", 455))],
    "9282": [(g, p, 0, (10, 410, 647, 295, 953, 464), (94, 584, 31, 55), (140, 250, 24, 36, 20, 200, 25, 148), (120, 160, 430, 32, 127.4), {}, [F660]) for g, p in (("9282", 456), ("9382", 457))],
    "10382": [("10382.1", 458, 0, (8, 429, 656, 325.5, 1176.5, 525), (143, 660, 39, 80), (160, 300, 36, 40, 22, 250, 25, 169), (160, 220, 475, 40, 169.4), {"collar": 450}, [(660, 550, 35, 600, 8, 26, 6)])],
    "11382": [("11382.1", 459, 0, (8, 494, 790, 403.5, 1367, 630), (158, 853, 52, 90), (180, 300, 36, 45, 25, 250, 25, 190), (180, 240, 522, 45, 190.4), {"collar": 450}, [(660, 550, 35, 600, 8, 26, 6)])],
}


def parallel(build, m):
    _, _, ahead, (before, depth, width, bottom, whole, rise), (eye, over, hole, wide), shaft, bore, face, flanges = build
    start = m["k1"] - m["o"] - ahead  # from the mounting face to the motor
    housing = motor(m, dict(gear_depth=depth, gear_width=width, gear_bottom=bottom, gear_top=whole - bottom, motor_rise=rise, arm_height=over, arm_hole=hole, arm_width=wide))
    length = shaft[1]
    in_front = m["k"] - m["k1"] + ahead
    # A hollow shaft ends where the housing does, behind; before it as far as it is longer.
    end = bore[2] - (depth + {2: 2, 3: 2 if before == 9 else 3}.get(ahead, 0) + before) if ahead else 0.0
    out = {"V": {**housing, **solid(shaft), **face, "shaft_length": in_front, "recess": length - in_front, "gear_from": before, "gear_length": start, "arm_from": eye - ahead},
           "A": {**housing, **hollow(*bore), **face, "gear_from": before, "gear_length": start, "arm_from": eye - ahead, **({"collar_length": end} if end > 0 else {"recess": -end})}}
    if ahead == 2:
        out["V"]["collar"], out["V"]["collar_length"] = 74, 2
    further = m["k2"] - m["k1"] + ahead  # the flange stands before the other mounting face
    beyond = m.get("k3", m["k"]) - m["k2"]
    for f in flanges:
        common = {**housing, **flange(f), "gear_from": before + further, "gear_length": start + further, "arm_from": eye - ahead + further}
        out[f"VF{f[0]}"] = {**common, **solid(shaft), "shaft_length": beyond, "recess": length - beyond}
        out[f"AF{f[0]}"] = {**common, **hollow(*bore), "recess": further - end}
    for size in out.values():
        size["body_length"] = size["gear_length"] + m["o"]
    return out


# --- Square to the motor. What the types have in common: from the output's axis to the housing's front and to the motor's
# side, below and over the axis, half its depth, how much higher the motor's axis stands.
def angled(m, front, back, below, over, half, rise, length, from_face, feet=None):
    """from_face: from the housing's side to the mounting face."""
    motor_from = length - m["o"] - front
    out = motor(m, dict(gear_front=front, gear_back=min(back, motor_from), motor_length=m["o"], gear_depth=2 * half, gear_width=front + back, gear_top=over, motor_depth=half + from_face, gear_from=from_face))
    if motor_from > back + 0.05:
        out["gear_length"] = motor_from
    if abs(rise) > 0.01:
        out["motor_rise" if rise > 0 else "motor_drop"] = abs(rise)
    if feet:
        along, first, across, hole, thick, *middle = feet
        out.update(shaft_height=below, foot_along=along, foot_across=across, foot_front=first, foot_from_shaft=half + from_face - along / 2, foot_hole=hole, foot_thickness=thick)
        if middle:
            out["foot_middle"] = middle[0]
    else:
        out["gear_bottom"] = below
    out["body_length"] = from_face + 2 * half
    return out


# NORDBLOC.1 helical bevel: page, front, back, below, top over the floor, half, the shaft's shoulder before the housing, motor higher;
# feet: along the shaft, first hole from the axis, across, hole, thickness; four threads in the side: circle, thread, depth; shafts; from the housing to the flange; flanges.
S20, S25A, S25B, S30, S35, S40 = (D20, (20, 30, 100, 6, 22.8)), (D25, (25, 40, 121, 8, 28.3)), (D25, (25, 50, 125, 8, 28.3)), (D30, (30, 60, 145, 8, 33.3)), (D35B, (35, 75, 170, 10, 38.3)), ((40, 80, 16, 12, 8, 70, 5, 43), (40, 85, 192, 12, 43.3))
FB1, FB3, FB6 = [(120, 80, 8, 100, 3.5, 7, 4), (160, 110, 12, 130, 3.5, 9, 4), (200, 130, 14, 165, 3.5, 9, 4)], [(160, 110, 12, 130, 3.5, 9, 4), F200], [F160, (200, 130, 12, 165, 3.5, 11.4, 4)]
BLOC = {
    "920072.1": (566, 50, 104, 50, 104, 47.5, 2.5, 31, (75, 30, 60, 7, 7), (80, 8, 16), S20, 36, [F120, F140]),
    "92072.1": (568, 56, 118, 56, 117.5, 58, 2.5, 31, (90, 35, 70, 7, 8), (95, 8, 18), S25A, 25, [F140]),
    "92172.1": (570, 63, 139, 63, 130, 60, 2.5, 39, (90, 40, 80, 9, 9), (106, 8, 18), S25B, 32, FB1),
    "92372.1": (572, 80, 162, 80, 166, 70, 2.5, 45, (100, 50, 100, 9, 13), (130, 10, 20), S30, 50, FB3),
    "92672.1": (574, 100, 194, 100, 202, 81, 4, 57, (120, 60, 120, 11, 16.5), (160, 10, 20), S35, 42, FB6),
    "92772.1": (576, 112, 222, 112, 225, 93, 3, 77, (140, 70, 140, 13.5, 20), (175, 12, 20), S40, 46, [F250]),
    "930072.1": (578, 52, 104.5, 51, 106, 47.5, 2.5, 31, None, (80, 8, 18), S20, 36, [F120, F140]),
    "93072.1": (580, 59, 118, 59, 121.5, 58, 2.5, 31, None, (95, 8, 18), S25A, 25, [F140]),
    "93172.1": (582, 65, 139, 65, 130, 60, 2.5, 39, None, (106, 8, 18), S25B, 32, FB1),
    "93372.1": (584, 84, 162, 84, 170, 70, 2.5, 45, None, (130, 10, 20), S30, 50, FB3),
    "93672.1": (586, 104.5, 193.5, 104.5, 207.5, 81, 4, 57, None, (160, 10, 20), S35, 42, FB6),
    "93772.1": (588, 117, 217, 117, 247.5, 93, 3, 77, None, (175, 12, 20), S40, 46, [F250]),
}


def bloc(build, m):
    _, front, back, below, top, half, shoulder, rise, feet, (circle, thread, deep), (shaft, bore), further, flanges = build
    face = {"bolt_circle": circle, "thread": thread, "thread_depth": deep, "hole_angle": 90}
    side = angled(m, front, back, below, top - below, half, rise, m["k"], 0.0, feet)
    out = {"V": {**side, **solid(shaft), **face, "shaft_length": shaft[1] + shoulder, "collar": bore[1], "collar_length": shoulder},
           "A": {**side, **hollow(*bore), **face, "collar_length": bore[2] / 2 - half}}
    for f in flanges:
        side = angled(m, front, back, below, top - below, half, rise, m["k"], further)
        out[f"VF{f[0]}"] = {**side, **solid(shaft), **flange(f)}
        out[f"AF{f[0]}"] = {**side, **hollow(*bore), **flange(f), "recess": half + further - bore[2] / 2}
    return out


# UNICASE helical bevel: page, motor lower; then what a size has in common with three stages.
U2 = {
    # front, back, height, top; half, shoulder from the middle; feet; shaft; hollow shaft; with a flange: front, below, top; flange from the middle; hollow shaft; flanges
    "9012": ((71, 167, 112, 193), 71, 75, (120, 35, 130, 11, 16), D30, (30, 45, 148, 8, 33.3), (82, 112, 197), 113, (35, 50, 148, 10, 38.3), [F200]),
    "9016": ((71, 167, 112, 193), 71, 75, (120, 35, 130, 11, 16), D35B, (30, 45, 148, 8, 33.3), (82, 112, 197), 113, (40, 50, 148, 12, 43.3), [F200]),
    "9022": ((100, 189, 140, 236), 86, 91, (140, 30, 120, 14, 22), D35, (35, 50, 180, 10, 38.3), (102, 143, 246), 134, (40, 55, 180, 12, 43.3), [(250, 180, 16, 215, 4, 13.5, 4)]),
    "9032": ((112, 207, 180, 295), 100, 106, (165, 40, 150, 17.5, 25), D45, (40, 55, 210, 12, 43.3), (126, 180, 300), 150, (50, 70, 210, 14, 53.8), [F250, F300]),
    "9042": ((132, 247, 212, 347), 115, 120, (180, 55, 180, 22, 32), D60, (50, 70, 240, 14, 53.8), (154, 217, 357), 165, (60, 80, 240, 18, 64.4), [F350]),
    "9052": ((160, 300, 265, 425), 145, 151, (240, 75, 240, 26, 38), (70, 140, 20, 20, 12, 110, 15, 74.5), (70, 100, 300, 20, 74.9), (187, 262, 427), 201, (70, 100, 300, 20, 74.9), [(400, 300, 20, 350, 5, 18, 4), (450, 350, 16, 400, 5, 18, 8)]),
    "9072": ((200, 368, 315, 509), 170, 177, (270, 95, 280, 33, 42), (90, 170, 24, 25, 14, 140, 15, 95), (90, 120, 350, 25, 95.4), (218, 315, 509), 227, (90, 120, 350, 25, 95.4), [F450B, F550]),
    "9082": ((225, 500, 375, 613), 200, 208, (330, 115, 350, 39, 45), (110, 210, 24, 28, 16, 180, 15, 116), (100, 130, 420, 28, 106.4), (240, 375, 618), 257, (110, 140, 420, 28, 116.4), [F550]),
    "9086": ((250, 501, 450, 710), 238, 247, (420, 140, 380, 39, 50), (120, 210, 24, 32, 18, 180, 15, 127), (110, 140, 500, 28, 116.4), (265, 450, 720), 315, (120, 160, 500, 32, 127.4), [F660]),
    "9092": ((315, 590, 500, 815), 295, 305, (480, 200, 540, 33, 50, 270), (140, 250, 30, 36, 20, 220, 15, 148), (120, 160, 610, 32, 127.4), (311, 500, 815), 368, (150, 200, 610, 36, 158.4), [F660]),
    "9096": ((355, 605, 600, 966), 326.5, 337, (540, 215, 620, 39, 50, 310), (190, 320, 36, 45, 25, 300, 10, 200), (160, 200, 674, 40, 169.4), (350, 600, 966), 410, (160, 200, 674, 40, 169.4), [(660, 550, 35, 600, 8, 26, 8)]),
}
BEVEL = {"9012.1": (590, "9012", 10), "9013.1": (592, "9012", 40), "9016.1": (594, "9016", 10), "9017.1": (596, "9016", 40), "9022.1": (598, "9022", 14), "9023.1": (600, "9022", 44), "9032.1": (602, "9032", 24), "9033.1": (604, "9032", 74),
         "9042.1": (606, "9042", 36), "9043.1": (608, "9042", 97), "9052.1": (610, "9052", 41), "9053.1": (612, "9052", 117), "9072.1": (614, "9072", 55.7), "9082.1": (616, "9082", 52), "9086.1": (618, "9086", 89), "9092.1": (620, "9092", 100), "9096.1": (622, "9096", 112)}


def bevel(build, m):
    _, size, lower = build
    (front, back, height, top), half, shoulder, feet, shaft, bore, (front_, below, top_), at, bore_, flanges = U2[size]
    out = {"V": {**angled(m, front, back, height, top - height, half, -lower, m["k"], shoulder - half, feet), **solid(shaft)},
           "AX": {**angled(m, front, back, height, top - height, half, -lower, m["k"], bore[2] / 2 - half, feet), **hollow(*bore)}}
    side = angled(m, front_, back, below, top_ - below, half, -lower, m["k1"], at - half)
    for f in flanges:
        out[f"VF{f[0]}"] = {**side, **solid(shaft), **flange(f), "shaft_length": shoulder + shaft[1] - at, "recess": at - shoulder}
        out[f"AF{f[0]}"] = {**side, **hollow(*bore_), **flange(f), "recess": at - bore_[2] / 2}
    return out


# Helical worm: front, back, height, top; half, shoulder from the middle; feet; shaft; without feet: front, back, below, top, half; the hollow shaft,
# its side (from the middle, centring and its height, circle, thread, depth); flange from the middle with a hollow and a solid shaft; their flanges.
W2 = {
    "050": ((75, 110, 100, 168), 61, 65, (100, 35, 80, 11, 14), D25, (70, 110, 100, 175, 63), (25, 45, 132, 8, 28.3), (60, 95, 3, 115, 8, 13), 105, [F200], 85, [(160, 110, 10, 130, 4, 9, 4)]),
    "063": ((80, 120, 112, 189), 69, 74, (110, 45, 100, 11, 16), D30, (75, 121, 121, 202, 70), (30, 50, 148, 8, 33.3), (67, 95, 3, 115, 8, 13), 112, [F200], 96, [(200, 130, 12, 165, 4, 11, 4)]),
    "080": ((100, 141, 140, 232), 80, 90, (130, 60, 130, 14, 20), D35, (101, 141, 146, 257, 79), (40, 65, 168, 12, 43.3), (75, 130, 4, 165, 10, 16), 128, [(250, 180, 15, 215, 4, 14, 4), F300], 114, [(200, 130, 12, 165, 4, 11, 4)]),
    "100": ((125, 163, 180, 289), 95, 105, (150, 75, 135, 18, 28), D45, (122, 163, 182, 315, 96), (50, 85, 202, 14, 53.8), (92, 180, 4, 215, 12, 20), 149, [F350], 142, [(250, 180, 16, 215, 4, 14, 4)]),
    "125": ((150, 202, 225, 357), 125, 135, (200, 92, 180, 22, 35), D60, (150, 202, 224, 388, 119), (60, 95, 250, 18, 64.4), (115, 230, 4, 265, 12, 20), 175, [(400, 300, 20, 350, 5, 18, 4), F450B], 187, [F350]),
}
WORM = {"02040.1": (692, None, 8.5), "02050": (694, "050", 7.5), "13050": (696, "050", 37.5), "12063": (698, "063", 13), "13063": (700, "063", 43), "12080": (702, "080", 19), "13080": (704, "080", 49),
        "32100": (706, "100", 24), "33100": (708, "100", 74), "42125": (710, "125", 39), "43125": (712, "125", 100)}


def worm(build, m):
    _, size, lower = build
    if size is None:  # SK 02040.1
        bore, face = (20, 35, 120, 6, 22.8), {"bolt_circle": 75, "thread": 6, "hole_angle": 90}
        side = lambda further: angled(m, 63, 99, 80, 63, 57, -lower, m["k"], further)
        out = {"V": {**side(0.0), **solid(D20), **face, "shaft_length": 43, "collar": 35, "collar_length": 3}, "A": {**side(0.0), **hollow(*bore), **face, "collar_length": 3}}
        for f in [(120, 80, 8, 100, 3, 6.6, 4), F160]:
            out[f"VF{f[0]}"] = {**side(18), **solid(D20), **flange(f)}
            out[f"AF{f[0]}"] = {**side(18), **hollow(*bore), **flange(f), "recess": 15}
        return out
    (front, back, height, top), half, shoulder, feet, shaft, (front_, back_, below, top_, half_), bore, (face, pilot, high, circle, thread, deep), at, flanges, at_, flanges_ = W2[size]
    out = {"V": {**angled(m, front, back, height, top - height, half, -lower, m["k"], shoulder - half, feet), **solid(shaft)},
           "AZ": {**angled(m, front_, back_, below, top_ - below, face, -lower, m["k1"], 0.0), **hollow(*bore), "pilot": pilot, "pilot_height": high, "collar_length": bore[2] / 2 - face,
                  "bolt_circle": circle, "thread": thread, "thread_depth": deep, "hole_count": 7, "hole_angle": 135, "hole_step": 45}}
    for f in flanges:
        out[f"AF{f[0]}"] = {**angled(m, front_, back_, below, top_ - below, half_, -lower, m["k1"], at - half_), **hollow(*bore), **flange(f), "recess": at - bore[2] / 2}
    for f in flanges_:
        out[f"VF{f[0]}"] = {**angled(m, front_, back_, below, top_ - below, half_, -lower, m["k1"], at_ - half_), **solid(shaft), **flange(f)}
    return out


# UNIVERSAL worm: pages with feet and without; with feet: front, whole length, height, top; without: front, length, below, top; half; motor higher; shaft; from the middle to its end;
# feet: along, first, across, hole, thickness, plate along the shaft and across; hollow shaft; threads in the side: circle, thread; the flange: from the middle, a flange.
SMI = {
    "31": (758, (40, 97, 40, 92), (40, 97, 40, 90), 31.5, 31, (14, 30, 5, 5, 5, 0, 0, 16), 66.5, (75, 31, 65, 6.6, 8, 90, 83), (14, 25, 68, 5, 16.3), (60, 6), (65, (105, 70, 8, 85, 2.5, 7, 4))),
    "40": (760, (48, 117, 53, 115), (50, 119, 50, 112), 39, 40, (18, 40, 5, 6, 6, 0, 0, 20.5), 84, (100, 40, 80, 9, 10, 120, 96), (18, 35, 83, 6, 20.8), (80, 8), (75, (120, 80, 10, 100, 3, 7, 4))),
    "50": (762, (60, 131, 63, 133), (60, 131, 60, 130), 46, 50, (25, 50, 10, 8, 7, 0, 0, 28), 101, (100, 40, 80, 9, 12, 120, 120), (25, 40, 97, 8, 28.3), (100, 8), (85, (160, 110, 12, 130, 3.5, 9, 4))),
    "63": (764, (72, 157, 75, 161), (72, 157, 72, 158), 56, 63, (25, 50, 10, 8, 7, 0, 0, 28), 111, (110, 50, 100, 11, 15, 135, 144), (25, 55, 117, 8, 28.3), (120, 10), (94, (200, 130, 15, 165, 3.5, 11, 4))),
    "75": (766, (86, 200, 90, 202), (86, 200, 86, 198), 62.5, 75, (35, 70, 12, 10, 8, 0, 0, 38), 137.5, (140, 65, 130, 11, 16, 170, 172), (35, 65, 130, 10, 38.3), (145, 12), None),
}


def universal(build, m):
    _, (front, whole, height, top), (front_, whole_, below, top_), half, rise, shaft, end, (*feet, wide, long_), bore, (circle, thread), its = build
    m = {**m, "k": whole + m["o"] + m["k"], "k1": whole_ + m["o"] + m["k"], "o": m["k"]}  # 'k' of these pages is the motor, 'o' what stands before it
    shoulder, plate = end - shaft[1], {"foot_width": wide, "foot_length": long_}
    face = {"bolt_circle": circle, "thread": thread, "hole_angle": 90}
    with_feet = lambda further: angled(m, front, whole - front, height, top - height, half, rise, m["k"], further, feet)
    without = lambda further: angled(m, front_, whole_ - front_, below, top_ - below, half, rise, m["k1"], further)
    out = {"VX": {**with_feet(shoulder - half), **solid(shaft), **plate}, "AX": {**with_feet(bore[2] / 2 - half), **hollow(*bore), **plate},
           "VZ": {**without(0.0), **solid(shaft), **face, "shaft_length": end - half, "collar": bore[1], "collar_length": shoulder - half}, "AZ": {**without(0.0), **hollow(*bore), **face, "collar_length": bore[2] / 2 - half}}
    if its:
        at, f = its
        out[f"VF{f[0]}"] = {**without(at - half), **solid(shaft), **flange(f)}
        out[f"AF{f[0]}"] = {**without(at - half), **hollow(*bore), **flange(f), "recess": at - bore[2] / 2}
    return out


class Kind:
    def __init__(self, title, words, selection, tables, gear, groups, make, page, efficiency):
        self.title, self.words, self.selection, self.tables, self.gear, self.groups, self.make, self.page, self.efficiency = title, words, selection, tables, gear, groups, make, page, efficiency


def pairs(table, order):
    return {name: {gear: table[gear] for gear in gears} for name, gears in order.items()}


KINDS = [
    Kind("parallel shaft", "with a solid or a hollow shaft, with or without a flange", (344, 404), (406, 428), r"\d{4,5}(?:\.1)?", {name: {b[0]: b for b in builds} for name, builds in PARALLEL.items()}, parallel, lambda b: b[1], (0.94, 1.07)),
    Kind("NORDBLOC.1 helical bevel", "with a solid or a hollow shaft, with threads in its side or a flange", (494, 545), (548, 564), r"9[23]0?0?\d72\.1", pairs(BLOC, {g: (f"{g}.1", f"{g.replace('92', '93', 1)}.1") for g in ("920072", "92072", "92172", "92372", "92672", "92772")}), bloc, lambda b: b[0], (0.93, 1.07)),
    Kind("UNICASE helical bevel", "with a solid or a hollow shaft, with feet or a flange", (494, 545), (548, 564), r"90\d\d\.1", pairs(BEVEL, {g: tuple(k for k, b in BEVEL.items() if b[1] == g) for g in U2}), bevel, lambda b: b[0], (0.93, 1.07)),
    Kind("helical worm", "with a solid or a hollow shaft, with feet, threads in its side or a flange", (658, 681), (685, 690), r"\d{5}(?:\.1)?", pairs(WORM, {"02040": ("02040.1",), "02050": ("02050", "13050"), "12063": ("12063", "13063"), "12080": ("12080", "13080"), "32100": ("32100", "33100"), "42125": ("42125", "43125")}), worm, lambda b: b[0], (0.25, 1.05)),
    Kind("UNIVERSAL worm", "with a solid or a hollow shaft, with feet, threads in its side or a flange", (726, 738), (739, 743), r"1SMI ?\d\d", {"smi": {f"1SMI {g}": b for g, b in SMI.items()}}, universal, lambda b: b[0], (0.25, 1.05)),
]


def lines(catalogue, kind):
    """The lines of the selection tables: size of the gears, motor, kg (0: not said), kW, 1/min, N·m, service factor, ratio. Two sizes named in one block both have its lines."""
    words = subprocess.run(["pdftotext", "-bbox", "-f", str(kind.selection[0]), "-l", str(kind.selection[1]), catalogue, "-"], capture_output=True, text=True, check=True).stdout
    out, wrong, power = [], [], None
    for page in words.split("<page ")[1:]:
        rows, block, named, last = {}, [], [], None
        for x, y, text in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)"[^>]*>([^<]*)</word>', page):
            if 40 < float(x) and 115 < float(y) < 780:
                rows.setdefault(round(float(y)), []).append((float(x), text))
        for y in sorted(rows):  # letters of one line can stand half a point apart
            if y - 1 in rows:
                rows[y - 1] += rows.pop(y)

        def close():
            for gear, motor_, mass in named:
                out.extend((gear, motor_, mass, *row) for row in block)

        for y in sorted(rows):
            row = [re.sub(r"(?<=\d);(?=\d)", ",", text).rstrip(",") for _, text in sorted(rows[y]) if text != "*"]  # a star: the gears take less than the motor gives
            whole = " ".join(row)
            values = re.match(r"((?:(?:\d+(?:,\d*)?|-) ){%d,9})(.*)$" % (6 if kind.make is universal else 8), whole + " ")
            names = re.search(r"SK (\S+(?: \d\d)?) - (?:IEC ?\d+ - )?(\d+ [A-Z]+)/4\S*((?: GJL)? [\d.,]+(?= |$))?", whole)
            numbers = values.group(1).split() if values else []
            if kind.make is universal:  # the loads of stronger bearings are said on some pages only
                numbers = [x for x in numbers if x != "-"]
                numbers += ["-"] * (2 + len(numbers) - len(numbers) // 7 - 6 if len(numbers) in (6, 7) else 0)
            if names:
                if values:
                    close()
                    block, named = [], []
                gear = re.sub(r"SMI(?=\d)", "SMI ", names.group(1))
                if re.fullmatch(kind.gear, gear):
                    mass = (names.group(3) or "0").replace("GJL", "").strip()
                    named.append((gear, names.group(2), number(mass)))
            if values:
                if len(numbers) == 9:
                    power = numbers.pop(0)
                block.append((number(power), *(number(v) for v in numbers[:4])))
            elif re.match(r"[\d,]+ [\d,]+ [\d,]+ [\d,]+", whole):
                wrong.append(whole)
        close()
    return out, wrong


def motors(page):
    """The columns under a drawing: motor -> its sizes."""
    table = page[page.index("A60"):].replace("SP / LP", "SP/LP").replace("MHP", "MP").replace("80 SP/SP", "80 SP/LP")
    head = re.findall(r"(\d+) ([A-Z]+(?:/[A-Z]+)*)(?:1\))?(?=\s|$)", table.split("\n")[0].replace("1)", ""))
    rows = {}
    for line in table.split("\n")[1:]:
        found = re.match(r"\s*(?:[A-Z]\s+)?(g1|k1|k2|k3|g|k|o|m|n|p|i)(?: ?/ ?\w+)?\s{2,}(.*)$", line)
        if found and found.group(1) not in rows:
            rows[found.group(1)] = [number(x) if x != "-" else 0.0 for x in re.findall(r"(- ?\d+(?:,\d+)?|\d+(?:,\d+)?|-)(?: ?/ ?\d+(?:,\d+)?)?", found.group(2)) if x.strip()][: len(head)] if found.group(1) != "i" else []
    out = {}
    for i, (frame, kinds) in enumerate(head):
        for kind in kinds.split("/"):
            out[f"{frame} {kind}"] = {key: values[i] for key, values in rows.items() if i < len(values)}
    return out


NOTE = ("The values are those of the output shaft. The peak torque is the least of what the gears take at a service factor of 1 (M2max) and what the motor gives at standstill. "
        "The inertia is the rotor's times the ratio squared, from catalogue M7000, without the gears. {forms} Choices with a service factor under 1 are left out; which factor a machine needs, the catalogue G1000 says. "
        "The housing is drawn simplified, the outside, the mounting and the shaft are to size; no brake.")
FORMS = {"parallel": "V: solid shaft, A: hollow shaft, both held by the eye of the housing; VF200, AF200: with a flange of 200 mm.",
         "bloc": "V: solid shaft, A: hollow shaft; VF160, AF160: with a flange of 160 mm.", "bevel": "V: solid shaft and feet, AX: hollow shaft and feet; VF250, AF250: with a flange of 250 mm.",
         "worm": "V: solid shaft and feet, AZ: hollow shaft and threads in the side; VF200, AF200: with a flange of 200 mm. SK 02040.1: V and A with threads in the side.",
         "universal": "VX, AX: solid and hollow shaft with feet, VZ, AZ: with threads in the side; VF160, AF160: with a flange of 160 mm."}


def main():
    catalogue = sys.argv[1]
    pages = subprocess.run(["pdftotext", "-layout", catalogue, "-"], capture_output=True, text=True, check=True).stdout.split("\f")
    boxes = {}  # where the terminal box of a motor stands, for the pages that do not say
    for kind in KINDS[1:4]:
        for builds in kind.groups.values():
            for build in builds.values():
                for name, m in motors(pages[kind.page(build) - 1]).items():
                    boxes.setdefault((name, m["o"]), {key: m[key] for key in "mnp"})
    for kind in KINDS:
        make(catalogue, kind, pages, boxes)


def make(catalogue, kind, pages, boxes):
    print(kind.title)
    every, wrong = lines(catalogue, kind)
    same = {g: next(iter(builds)) if kind.make is bloc else g for builds in kind.groups.values() for g in builds}  # an open and a closed housing with the same gears
    ratios, gear = {}, None  # which each size is built with, by the tables of powers
    for page in pages[kind.tables[0] - 1:kind.tables[1]]:
        for line in page.split("\n"):
            gear = (re.findall(rf"SK ({kind.gear})(?![\d/])", line) or [gear])[-1]
            gear = gear and re.sub(r"SMI(?=\d)", "SMI ", gear)
            two = re.findall(r"(?<![\d,.])\d+[.,]\d\d(?![\d,.])", line) if kind.make is not universal else re.findall(r"(?<![\d,])\d+(?:,\d)?(?= )", line)[:4]
            ratios.setdefault(same.get(gear, gear), set()).update(number(x) for x in two)
    sold = {}
    for gear, motor_, *_, ratio in every:
        sold.setdefault((same.get(gear), ratio), set()).add(motor_)

    def known(gear, ratio):
        its = ratios.get(same[gear], set())
        return ratio in its or (len(sold[same[gear], ratio]) > 2 and its and min(its) < ratio < max(its))

    found, dropped, without, seen = {}, 0, set(), set()
    for gear, motor_, mass, power, speed, torque, factor, ratio in every:
        if gear not in same:
            wrong.append((gear, motor_, ratio))
            continue
        turn, efficiency = speed * ratio, torque / (9550 * power * ratio / 1430)
        if not 1340 <= (speed + 0.5) * ratio or not (speed - 0.5) * ratio <= 1500 or not kind.efficiency[0] <= efficiency <= kind.efficiency[1] or not known(gear, ratio):
            wrong.append((gear, motor_, power, speed, torque, factor, ratio, round(turn), round(efficiency, 2), known(gear, ratio)))
        elif factor < 1.0:
            dropped += 1
        elif (gear, motor_, power, ratio) not in seen:
            seen.add((gear, motor_, power, ratio))
            found.setdefault(gear, []).append((motor_, power, speed, torque, factor, ratio, mass))
    for name, builds in kind.groups.items():
        sizes, products = {}, []
        for gear, build in builds.items():
            columns = motors(pages[kind.page(build) - 1])
            for motor_, m in columns.items():
                m.setdefault("k1", m["k"])  # the same with and without feet
                if "m" not in m:
                    m.update(boxes.get((motor_, m["k"]), {"m": m["g"] * 0.15, "n": m["g"] * 0.65, "p": m["g"] * 0.65}))
                for form, size in kind.make(build, m).items():
                    sizes[f"SK {gear} {motor_} {form}"] = {key: clean(value) for key, value in size.items() if value > 0.001}
            for motor_, power, speed, torque, factor, ratio, mass in found.get(gear, []):
                forms = [key for key in sizes if key.startswith(f"SK {gear} {motor_} ")]
                if not forms:
                    without.add(f"SK {gear} - {motor_}/4")
                    continue
                label = f"SK {gear} - {motor_}/4 i=" + f"{ratio:.2f}".replace(".", ",")
                one = {"name": label, "type": "geared", "power": power, "rated_torque": torque, "peak_torque": round(torque * min(factor, ROTOR[motor_][1]), 1), "rated_speed": speed, "ratio": ratio,
                       "inertia": float(f"{ROTOR[motor_][0] * ratio * ratio:.3g}"), **({"mass": mass} if mass else {}), "forms": [{"name": key.rsplit(" ", 1)[1], "size": key} for key in forms]}
                products.append(one)
        if not products:
            print("  nothing for", name)
            continue
        used = {form["size"] for one in products for form in one["forms"]}
        write(kind, name, builds, {key: size for key, size in sizes.items() if key in used}, products)
    print("No drawing, left out:", ", ".join(sorted(without)) or "none")
    print(f"{dropped} lines with a service factor under 1 left out; {len(wrong)} not read:", *wrong[:int(sys.argv[2]) if len(sys.argv) > 2 else 12], sep="\n  ")


def write(kind, name, builds, sizes, products):
    sold = [gear for gear in builds if any(one["name"].startswith(f"SK {gear} - ") for one in products)]
    both = "SK " + ", ".join(sold[:-1]) + " and " + sold[-1] if len(sold) > 1 else f"SK {sold[0]}"
    folder = DRIVES / ("nord_smi" if name == "smi" else f"nord_sk{name}")
    folder.mkdir(parents=True, exist_ok=True)
    note = NOTE.format(forms=FORMS[kind.make.__name__])
    data = {"format": 1, "maker": "NORD", "source": SOURCE, "size_source": SOURCE, "size_note": note, "sizes": sizes, "motors": products}
    target, words_file = folder / "drives.json", folder / "package.json"
    old = json.loads(target.read_text(encoding="utf-8")) if target.is_file() else {}
    for key, size in old.get("sizes", {}).items():  # the maker's models that were added since
        if size.get("model") and key in sizes:
            sizes[key]["model"] = size["model"]
    version = json.loads(words_file.read_text(encoding="utf-8"))["version"] if words_file.is_file() else VERSION

    def span(key):
        values = [one[key] for one in products]
        return f"{clean(min(values))} to {clean(max(values))}"

    title = kind.title[0].upper() + kind.title[1:]
    words = {"id": folder.name, "name": f"{title} geared motors {both}", "category": "drives", "kind": "drives", "maker": "NORD", "version": version,
             "summary": f"{len(products)} {kind.title} geared motors {both}, IE3, 400 V 50 Hz, {kind.words}: power, torque, speed, ratio, inertia and mass",
             "facts": [{"name": "Geared motors", "value": len(products)}, {"name": "Rated power", "value": span("power"), "unit": "kW"}, {"name": "Rated torque", "value": span("rated_torque"), "unit": "N·m"},
                       {"name": "Speed", "value": span("rated_speed"), "unit": "rpm"}, {"name": "Ratio", "value": span("ratio")}],
             "licence": "Facts from the maker's published data; no drawings or texts of the maker. The file itself: CC0-1.0", "source": SOURCE,
             "note": note + " Check the values against the maker's current data before ordering."}
    words_file.write_text(json.dumps(words, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if not target.is_file():
        target.write_text("{}\n", encoding="utf-8")
    models.save(folder, data)
    print(" ", folder.name, len(products), "products,", sum(len(one["forms"]) for one in products), "with their mountings,", len(sizes), "sizes")


if __name__ == "__main__":
    main()
