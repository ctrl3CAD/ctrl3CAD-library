#!/usr/bin/env python3
"""Writes the package of WEG W22 motors.

    tools/add_motors.py

The tables are read off the maker's catalogue, named below; what it does not print is taken from
IEC 60072-1 (flanges, shaft ends, holes of the feet) and DIN 332-2, or left out. Every torque is
checked against its power and speed. Run it again after a change here, raise VERSION
and run tools/models.py --apply.
"""
import json
from pathlib import Path

DRIVES = Path(__file__).resolve().parent.parent / "packages" / "drives"
VERSION = "1.2.0"
OWN = "Facts from the maker's published data; no drawings or texts of the maker. The file itself: CC0-1.0"

# IEC 60072-1. Shaft end by frame: D, E, key b, h, over the key GA; the thread in it by DIN 332-2 form D.
SHAFT = {63: (11, 23, 4, 4, 12.5, 4, 10), 71: (14, 30, 5, 5, 16, 5, 12.5), 80: (19, 40, 6, 6, 21.5, 6, 16), 90: (24, 50, 8, 7, 27, 8, 19), 100: (28, 60, 8, 7, 31, 10, 22),
         112: (28, 60, 8, 7, 31, 10, 22), 132: (38, 80, 10, 8, 41, 12, 28), 160: (42, 110, 12, 8, 45, 16, 36), 180: (48, 110, 14, 9, 51.5, 16, 36), 200: (55, 110, 16, 10, 59, 20, 42),
         225: (60, 140, 18, 11, 64, 20, 42), 250: (65, 140, 18, 11, 69, 20, 42), 280: (75, 140, 20, 12, 79.5, 20, 42), 315: (80, 170, 22, 14, 85, 20, 42), 355: (100, 210, 28, 16, 106, 24, 50)}
# From 225 the motors of 2 poles have a thinner one.
FAST = {225: SHAFT[200], 250: SHAFT[225], 280: (65, 140, 18, 11, 69, 20, 42), 315: (65, 140, 18, 11, 69, 20, 42), 355: (75, 140, 20, 12, 79.5, 20, 42)}
# Flange FF by frame: M, N, P, S, T.
FLANGE = {63: (115, 95, 140, 10, 3), 71: (130, 110, 160, 10, 3.5), 80: (165, 130, 200, 12, 3.5), 90: (165, 130, 200, 12, 3.5), 100: (215, 180, 250, 15, 4), 112: (215, 180, 250, 15, 4),
          132: (265, 230, 300, 15, 4), 160: (300, 250, 350, 19, 5), 180: (300, 250, 350, 19, 5), 200: (350, 300, 400, 19, 5),
          225: (400, 350, 450, 19, 5), 250: (500, 450, 550, 19, 5), 280: (500, 450, 550, 19, 5), 315: (600, 550, 660, 24, 6), 355: (740, 680, 800, 24, 6)}
# Face C-DIN by frame: M, N, P, thread, T.
FACE = {63: (75, 60, 90, 5, 2.5), 71: (85, 70, 105, 6, 2.5), 80: (100, 80, 120, 6, 3), 90: (115, 95, 140, 8, 3), 100: (130, 110, 160, 8, 3.5), 112: (130, 110, 160, 8, 3.5), 132: (165, 130, 200, 10, 3.5)}
# Feet by frame with its length letter: A, B, C, K.
FEET = {"63": (100, 80, 40, 7), "71": (112, 90, 45, 7), "80": (125, 100, 50, 10), "90S": (140, 100, 56, 10), "90L": (140, 125, 56, 10), "100L": (160, 140, 63, 12), "112M": (190, 140, 70, 12),
        "132S": (216, 140, 89, 12), "132M": (216, 178, 89, 12), "160M": (254, 210, 108, 14.5), "160L": (254, 254, 108, 14.5), "180M": (279, 241, 121, 14.5), "180L": (279, 279, 121, 14.5),
        "200L": (318, 305, 133, 18.5), "225S": (356, 286, 149, 18.5), "225M": (356, 311, 149, 18.5), "250S": (406, 311, 168, 24), "250M": (406, 349, 168, 24), "280S": (457, 368, 190, 24),
        "280M": (457, 419, 190, 24), "315S": (508, 406, 216, 28), "315M": (508, 457, 216, 28), "315L": (508, 508, 216, 28), "355M": (610, 560, 254, 28), "355L": (610, 630, 254, 28)}


def height(frame):
    return int("".join(c for c in frame if c.isdigit()))


def end(h, poles):
    return FAST[h] if poles == 2 and h in FAST else SHAFT[h]


def shaft(h, poles=4):
    d, e, b, t, over, thread, depth = end(h, poles)
    return dict(shaft=d, shaft_length=e, key_width=b, key_height=t, key_over=over, shaft_thread=thread, shaft_thread_depth=depth)


def only(**values):
    return {k: v for k, v in values.items() if v is not None}


def body(h, length, ac, ad, box, poles):
    # The catalogue's AC is the width over the ribs; round, it would reach below the feet of the bigger ones.
    from_, across, along = box or (None, None, None)
    return dict(frame=min(ac, 2 * h - 4), body_length=round(length - end(h, poles)[1], 2), box_height=ad, **only(box_width=across, box_length=along, box_from=from_), **shaft(h, poles))


def feet(frame, length, ac, ad, ab=None, aa=None, bb=None, ha=None, box=None, poles=4):
    a, b, c, hole = FEET[frame]
    return dict(name="B3", size=dict(shaft_height=height(frame), foot_across=a, foot_along=b, foot_from_shaft=c, foot_hole=hole, **only(foot_width=ab, foot_pad=aa, foot_length=bb, foot_thickness=ha),
                                     **body(height(frame), length, ac, ad, box, poles)))


def flange(frame, length, ac, ad, la=None, box=None, poles=4):
    h = height(frame)
    m, n, p, hole, t = FLANGE[h]
    return dict(name="B5", size=dict(flange_round=p, pilot=n, pilot_height=t, bolt_circle=m, hole=hole, **only(flange_thickness=la, hole_count=8 if m >= 400 else None), **body(h, length, ac, ad, box, poles)))


def face(frame, length, ac, ad, box=None):
    h = height(frame)
    m, n, p, thread, t = FACE[h]
    return dict(name="B14", size=dict(flange_round=p, pilot=n, pilot_height=t, bolt_circle=m, thread=thread, thread_depth=1.5 * thread, **body(h, length, ac, ad, box, 4)))


def induction(name, kw, rpm, torque, amps, start, inertia, mass, forms):
    # What it gives while it speeds up is no less than its torque at standstill.
    assert abs(9549.3 * kw / rpm / torque - 1.0) < 0.025, (name, 9549.3 * kw / rpm, torque)
    return dict(name=name, type="induction", power=kw, rated_torque=torque, peak_torque=round(torque * start, 2), rated_speed=rpm, inertia=inertia, mass=mass, rated_current=amps, forms=forms)


# WEG W22, IE3, 400 V 50 Hz: kW, frame, N·m, Tl/Tn, kg·m2, kg, rpm, A.
WEG = {4: [(.12, "63", .81, 2.3, .0004, 5.2, 1425, .38), (.18, "63", 1.25, 2.2, .0006, 7.2, 1380, .52), (.25, "71", 1.69, 2.4, .0009, 8, 1410, .68), (.37, "71", 2.55, 2.8, .0008, 9.5, 1385, .99),
           (.55, "80", 3.69, 2.8, .0027, 12.5, 1425, 1.23), (.75, "80", 4.99, 3.6, .0032, 14.5, 1435, 1.68), (1.1, "90S", 7.27, 2.3, .0055, 19.5, 1445, 2.39), (1.5, "90L", 9.88, 2.9, .0066, 23, 1450, 3.34),
           (2.2, "100L", 14.6, 3.5, .009, 31.5, 1435, 4.62), (3, "L100L", 19.9, 3.9, .012, 37.5, 1440, 6.15), (4, "112M", 26.4, 2.7, .018, 44, 1450, 8.69), (5.5, "132S", 36, 2.3, .0491, 66, 1460, 10.8),
           (7.5, "132M", 48.9, 2.5, .0563, 74, 1465, 14.6), (11, "160M", 71.1, 2.7, .1191, 113, 1479, 20.9), (15, "160L", 97.2, 2.7, .1534, 140, 1475, 28.3), (18.5, "180M", 120, 3.0, .174, 191, 1476, 35.2),
           (22, "180L", 142, 3.3, .2097, 208, 1478, 41), (30, "200L", 194, 2.8, .3202, 228, 1480, 57.1)],
       6: [(.25, "80", 2.5, 2.0, .0029, 12, 955, .76), (.37, "80", 3.82, 2.1, .0025, 12.5, 925, .97), (.75, "L90S", 7.54, 2.5, .006, 22, 950, 1.93), (1.1, "L90L", 11.1, 2.7, .0077, 26, 945, 2.69),
           (1.5, "100L", 15, 2.7, .0143, 32, 955, 3.7), (2.2, "112M", 21.9, 2.7, .0257, 46, 960, 5.29), (3, "132S", 29.6, 1.9, .0416, 65, 970, 6.93), (4, "132M", 39.4, 2.1, .0492, 70, 970, 9.11),
           (7.5, "160M", 73.9, 2.0, .1404, 118, 970, 15.4), (9.2, "160L", 90.2, 2.3, .1756, 135, 975, 18.2), (11, "160L", 107, 2.8, .1931, 140, 978, 22.8), (15, "180L", 146, 3.1, .297, 185, 980, 29.7),
           (18.5, "200L", 180, 2.4, .351, 215, 980, 36.3), (22, "200L", 214, 2.3, .4212, 225, 980, 43.6)]}
WEG_LONG = {"63": 216, "71": 250, "80": 277, "90S": 305, "90L": 329, "L90S": 335, "L90L": 360, "100L": 376, "L100L": 420, "112M": 394, "132S": 452, "132M": 489, "160M": 598, "160L": 642, "180M": 664,
            "180L": 702, "200L": 767, "132M/L": 515, "225S": 886, "225M": 886, "250S": 965, "250M": 965, "280S": 1071, "280M": 1071, "315S": 1274, "315M": 1274, "315L": 1389, "355M": 1482, "355L": 1482}
# By height: AC, AD, AB, AA, HA; by frame BB. AD and the shaft's height make HD, which the catalogue gives too.
WEG_BODY = {63: (125, 123, 116, 25.5, 7), 71: (141, 131, 132, 28.5, None), 80: (159, 140, 149, 30.5, 8), 90: (179, 149, 164, 37, 9), 100: (206, 159, 188, 40, 10), 112: (226, 192, 220, 40.5, None),
            132: (272, 220, 248, 45.5, 16), 160: (329, 266, 292, 44, 17), 180: (360, 281, 350, 78, 28), 200: (402, 319, 385, 82, 30),
            225: (455, 384, 430, 77, 28), 250: (486, 398, 486, 90, 30), 280: (599, 472, 557, 100, 32), 315: (657, 530, 630, 118, 47), 355: (736, 620, 750, 140, 47)}
WEG_FOOT = {"63": 95, "71": 113.5, "80": 125.5, "100L": 173, "112M": 177, "132S": 187, "160M": 254, "180M": 294, "200L": 370, "225": 412, "250": 467, "280": 517, "315S": 626, "315M": 626, "355": 775}

# Parker SMH, 400 V: speed code, torque code, stall N·m, stall A, rated N·m, rpm, A; by size its peak N·m, kg·m2, kg.
SMH = {"60": [(30, "1,4", 1.4, .95, 1.2, 3000, .81), (45, "1,4", 1.4, 1.37, 1.0, 4500, .98), (60, "1,4", 1.4, 1.73, .8, 6000, .99), (75, "1,4", 1.4, 2.15, .15, 7500, .23)],
       "82": [(30, "03", 3, 1.8, 2.7, 3000, 1.6), (45, "03", 3, 2.7, 2.2, 4500, 2.0), (56, "03", 3, 3.1, 1.6, 5600, 1.7), (60, "03", 3, 3.5, 1.7, 6000, 2.0), (75, "03", 3, 4.4, .6, 7500, .9)],
       "100": [(30, "06", 6, 3.7, 5.0, 3000, 3.1), (45, "06", 6, 5.6, 3.5, 4500, 3.3), (56, "06", 6, 5.9, 2.5, 5600, 2.4), (75, "06", 6, 9.4, .6, 7500, .9)],
       "115": [(20, "10", 10, 4.5, 9.0, 2000, 4.06), (30, "10", 10, 6.0, 8.0, 3000, 4.82), (40, "10", 10, 8.0, 7.6, 4000, 6.05), (56, "10", 10, 10.5, 6.0, 5600, 6.3)],
       "142": [(20, "15", 15, 6.4, 13.0, 2000, 5.5), (30, "15", 15, 9.7, 12.5, 3000, 8.1), (45, "15", 15, 14.4, 10.9, 4500, 10.5), (56, "15", 15, 16.0, 9.2, 5600, 9.8)],
       "170": [(10, "35", 35, 6.8, 31, 1000, 6.1), (20, "35", 35, 13.3, 27, 2000, 10.3), (27, "35", 35, 18, 22, 2700, 11), (30, "35", 35, 20, 19, 3000, None),
               (10, "60", 60, 11.7, 53, 1000, 10.4), (20, "60", 60, 22.6, 44, 2000, 16.6), (30, "60", 60, 35.7, 30, 3000, 17.9)]}
SMH_SIZE = {"60": (4.4, 30e-6, 1.5), "82": (9, 140e-6, 3.6), "100": (18, 336e-6, 4.7), "115": (32, 900e-6, 7.7), "142": (47, 1400e-6, 13), "170 35": (111, 2900e-6, 30), "170 60": (190, 5800e-6, 50)}
SMH_LONG = {"60": 129.5, "82": 159, "100": 191.5, "115": 220, "142": 243, "170 35": 306, "170 60": 409}
# Flange codes: side, centring, its height, circle, hole, thickness.
SMH_FLANGE = {"60": {"5": (70, 60, 2.5, 75, 6, 7), "8": (60, 40, 2.5, 63, 5.5, None)}, "82": {"8": (82, 80, 3.5, 100, 6.5, None)}, "100": {"5": (100, 95, 3.5, 115, 9, 10), "8": (100, 80, 3.5, 100, 7, None)},
              "115": {"9": (115, 95, 3.5, 115, 9, None), "5": (145, 130, 3.5, 165, 11, None)}, "142": {"5": (142, 130, 3.5, 165, 11, None)}, "170": {"5": (205, 180, 4, 215, 14, None)}}
# The shaft each size has first: D, L, key, over it, thread and its depth.
SMH_SHAFT = {"60": (11, 23, 4, 4, 12.5, 4, 10), "82": (14, 30, 5, 5, 16, 5, 12.5), "100": (19, 40, 6, 6, 21.5, 6, 16), "115": (24, 50, 8, 7, 27, 8, 19), "142": (24, 50, 8, 7, 27, 8, 19), "170": (38, 80, 10, 8, 41, 12, 32)}


# The rest of the range: kW, frame, kgf·m, Tl/Tn, kg·m2, kg, rpm, A. The torque in N·m is made from the power and
# the speed, the printed one checks it.
WEG_MORE = {2: """
.12 63 .04 3.5 .0001 6.9 2875 .39|.18 63 .06 3.2 .0002 8 2840 .57|.25 63 .09 2.6 .0002 7.9 2820 .67|.37 71 .13 2.3 .0004 10.5 2835 .89|.55 71 .19 2.4 .0005 11 2835 1.23|.75 80 .26 3.2 .0008 14.1 2860 1.67
1.1 80 .38 3.7 .0009 15 2835 2.4|1.5 90S .51 2.5 .002 21.5 2885 3.17|2.2 90L .74 3.5 .0026 24.5 2885 4.62|3 100L 1 2.4 .0064 35 2915 5.85|4 112M 1.34 2.7 .0081 41 2910 7.87|5.5 132S 1.82 2.3 .018 62 2940 10.6
7.5 132S 2.48 2.6 .0234 70 2940 14.1|9.2 132M 3.05 2.8 .0303 84 2935 16.6|11 160M 3.62 3.1 .0482 115 2960 21|15 160M 4.95 2.8 .0551 120 2950 27.7|18.5 160L 6.09 3.3 .0663 135 2960 34|22 180M 7.24 3.2 .0968 170 2960 39.8
30 200L 9.85 3.2 .1703 235 2965 55.9|37 200L 12.1 3.3 .2368 250 2970 67.9|45 225M 14.8 2.9 .2861 380 2970 80.3|55 250M 18 3 .3736 460 2968 97.9|75 280S 24.6 2 .9386 680 2975 131|90 280M 29.5 2.1 1.1173 710 2976 155
110 315S 36 1.9 1.6629 900 2976 191|132 315M 43.1 2.2 1.9553 950 2980 230|150 315M 49 2.3 2.1809 1050 2979 257|160 315M 52.3 2.2 2.2446 1080 2980 275|185 315M 60.5 2.3 2.4566 1110 2978 317|200 315L 65.4 2.2 2.6799 1200 2980 339
220 315L 71.9 2.4 3.1265 1320 2981 372|250 315L 81.7 2.2 3.5732 1350 2980 418|260 315L 84.8 2.6 3.5732 1370 2985 439|280 315L 91.5 2.5 4.1687 1550 2982 463|315 355L 103 2.6 6.0051 1950 2984 520|330 355L 108 2.3 6.0051 1950 2980 545
355 355L 116 3 6.0051 1950 2988 601""", 4: """
9.2 132M/L 6.12 2.8 .0698 82 1465 17.8|37 225S 24.3 2.8 .5177 365 1485 69.4|45 225M 29.5 2.8 .6733 400 1485 84.1|55 250M 36.1 2.8 1.0498 500 1484 101|75 280S 49.1 2.2 2.0877 630 1487 136|90 280M 58.9 2.5 2.1652 700 1488 168
110 315S 72 2.1 2.8933 950 1489 201|132 315M 86.3 2.5 3.7921 1010 1490 237|150 315M 98.1 2.6 3.7748 1030 1490 272|160 315M 105 2.6 3.9876 1080 1490 287|185 315M 121 2.6 4.4205 1150 1490 335|200 315L 131 2.7 4.752 1300 1490 358
220 315L 144 2.8 5.3046 1340 1490 388|250 315L 164 2.9 5.7466 1430 1488 436|260 315L 170 3 6.4097 1430 1490 454|300 315L 196 3.2 6.5356 1600 1490 523|330 355L 215 2.6 10.7168 1810 1492 589|355 355L 232 2.6 11.5861 1878 1491 635""", 6: """
.12 63 .13 2.1 .0007 7.7 925 .51|.18 71 .19 2.2 .0009 11.5 910 .71|4 132M 4.02 2.1 .0492 70 970 9.11|5.5 132M/L 5.52 2.2 .0755 78 970 12.9|7.5 160M 7.49 2 .1404 118 975 15.4|9.2 160L 9.19 2.4 .1756 135 975 18.4|11 160L 10.9 2.8 .1931 140 978 22.8
15 180L 14.9 3.1 .297 185 980 29.7|18.5 200L 18.4 2.2 .351 215 980 36.4|22 200L 21.9 2.3 .4212 225 980 43.6|30 225M 29.6 2.5 .8194 380 986 58.3|37 250M 36.5 2.5 1.2403 430 987 70.5|45 280S 44.3 2.1 2.3531 640 990 87.6|55 280M 54.2 2 2.6892 665 989 110
75 315S 73.7 2 4.3485 920 991 141|90 315M 88.5 2.2 5.4245 990 991 171|110 315M 108 2.3 6.1478 1040 991 211|132 315M 130 2.6 7.2327 1100 992 256|150 315L 148 2.3 7.9559 1200 990 273|160 315L 157 2.5 6.871 1230 990 294|185 315L 182 2.4 9.2221 1300 990 344
200 355M 196 1.9 10.4196 1620 993 377|220 355M 216 2 12.0174 1710 993 419|250 355M 245 2.4 13.8662 1830 994 496|280 355L 275 2.3 15.0217 1970 993 547|315 355L 309 2 15.0224 2150 993 593"""}
# The whole length of 2 poles and of the slower ones.
WEG_FAST = {"225S": 856, "225M": 856, "315S": 1244, "315M": 1244, "315L": 1353, "355M": 1412, "355L": 1412}
WEG_LA = {63: 5.5, 71: 7, 80: 9, 90: 9, 100: 12.5, 112: 12.5, 132: 12, 160: 18, 250: 20, 280: 20, 315: 22, 355: 22}
# Terminal box by height: the middle of it behind the shaft's shoulder where it does not follow the feet, its size across and along.
WEG_BOX = {63: (None, 98, 108), 160: (None, 190, 198.5), 200: (None, 220, 230), 225: (212, 285, 269), 280: (266, 312, 314), 315: (264, 382, 379)}


def weg_box(frame, along):
    h = height(frame)
    if h not in WEG_BOX:
        return None
    middle, wide, long_ = WEG_BOX[h]
    return round((middle or FEET[frame][2] + along / 2) - long_ / 2, 2), wide, long_


def weg_one(poles, kw, code, torque, start, inertia, mass, rpm, amps):
    frame = code.lstrip("L").split("/")[0]
    h = height(frame)
    ac, ad, ab, aa, ha = WEG_BODY[h]
    length = WEG_FAST[frame] if poles == 2 and frame in WEG_FAST else WEG_LONG[code]
    box = weg_box(frame, FEET[frame][1])
    forms = [feet(frame, length, ac, ad, ab, aa, WEG_FOOT.get(code) or WEG_FOOT.get(str(h)), ha, box, poles), flange(frame, length, ac, ad, WEG_LA.get(h), box, poles)]
    if h in FACE:
        forms.append(face(frame, length, ac, ad, box))
    return induction(f"W22 {kw:g} kW {poles}P {code}", kw, rpm, torque, amps, start, inertia, mass, forms)


def weg():
    rows = [(poles, *row) for poles, some in WEG.items() for row in some]
    for poles, text in WEG_MORE.items():
        for line in text.strip().replace("\n", "|").split("|"):
            kw, code, printed, *rest = line.split()
            start, inertia, mass, rpm, amps = map(float, rest)
            torque = 9549.3 * float(kw) / rpm
            # Printed with two decimals, or three digits.
            assert abs(torque / 9.80665 - float(printed)) < max(0.0101, 0.008 * float(printed)), line
            # What the current carries: efficiency times power factor.
            assert 0.3 < float(kw) * 1000 / (3 ** 0.5 * 400 * amps) < 0.92, line
            rows.append((poles, float(kw), code, float(f"{torque:.3g}" if torque < 1000 else f"{torque:.4g}"), start, inertia, mass, rpm, amps))
    # A power that stands in both: the first one is the one of the whole table in N·m.
    seen, out = set(), []
    for row in sorted(rows, key=lambda r: (r[0], r[1])):
        if row[:3] not in seen:
            seen.add(row[:3])
            out.append(weg_one(*row))
    return [{k: tidy(v) for k, v in m.items()} for m in out]


def tidy(value):
    if isinstance(value, dict):
        return {k: tidy(v) for k, v in value.items()}
    if isinstance(value, list):
        return [tidy(v) for v in value]
    return int(value) if isinstance(value, float) and value == int(value) else value


def span(motors, key):
    values = [m[key] for m in motors]
    return f"{min(values):g} to {max(values):g}"


PACKAGES = [
    ("weg_w22", "WEG", "W22 IE3 motors", weg, "three-phase motors W22 Premium Efficiency IE3, 2, 4 and 6 poles, 0.12 to 355 kW, 400 V 50 Hz, with feet (B3), a flange (B5) or, up to frame 132, a face (B14): power, torque, speed, inertia, mass and current",
     "https://static.weg.net/medias/downloadcenter/h6b/h66/WEG-w22-three-phase-induction-motors-european-market-50025712-brochure-english-web.pdf",
     "Technical catalogue 50025712. Shaft ends, flanges and the feet's holes are those of IEC 60072-1. The peak torque is the one at standstill (Tl). The body is drawn round and no lower than the feet, though its ribs are wider from frame 100 on; the depth of the threads in the face is 1.5 times their size. Motors of the frames S/M and M/L are drawn with the feet's holes of IEC 60072-1 for their power."),
]


def write(path, words):
    path.write_text(json.dumps(words, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main():
    for ident, maker, name, motors, summary, source, note in PACKAGES:
        folder = DRIVES / ident
        folder.mkdir(parents=True, exist_ok=True)
        motors = motors()
        write(folder / "drives.json", dict(format=1, maker=maker, source=source, size_source=source, size_note=note, motors=motors))
        write(folder / "package.json", dict(id=ident, name=name, category="drives", kind="drives", maker=maker, version=VERSION, summary=f"{len(motors)} {summary}",
              facts=[dict(name="Motors", value=len(motors)), dict(name="Rated torque", value=span(motors, "rated_torque"), unit="N·m"), dict(name="Speed", value=span(motors, "rated_speed"), unit="rpm")],
              licence=OWN, source=source, note=note + " Check the values against the maker's current data before ordering."))
        print(ident, len(motors), "motors,", sum(len(m["forms"]) for m in motors), "models")


if __name__ == "__main__":
    main()
