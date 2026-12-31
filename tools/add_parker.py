#!/usr/bin/env python3
"""Writes the variants of Parker's NX and SMH servo motors: feedback, brake, connection, protection, shaft.

    tools/add_parker.py                     says what there would be
    tools/add_parker.py --apply             writes both packages

It starts from the motors that are in the packages already: one per winding, with a resolver and without
a brake. The codes and what a brake adds are the catalogues' (NX series 2025; 192-061013 for SMH). The
lengths of the NX with other sensors and with a brake are measured on Parker's 3D models, which agree
with the catalogue's lengths within 2 mm. Running it twice changes nothing. A package that changes gets a
new version; run tools/make_index.py after it. Fails, with nothing written, when a size is not known here.
"""
import copy
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from models import DRIVES, save  # noqa: E402

RESOLVER = "Resolver"
FEEDBACK = {"A": RESOLVER, "X": "Incremental encoder", "P": "Hiperface DSL, one turn", "Q": "Hiperface DSL, many turns",
            "R": "Hiperface, one turn", "S": "Hiperface, many turns", "Y": "no sensor"}
# Body length without and with a brake, by the sensor: mm, measured on Parker's models.
LENGTH = {
    "NX310": {"A": (146, 194), "R": (174, 222), "P": (170, 218)},
    "NX420": {"A": (173.7, 224.4), "R": (204.4, 255.1), "P": (198.1, 248.8)},
    "NX430": {"A": (198.7, 249.4), "R": (229.4, 280.1), "P": (223.1, 273.8)},
    "NX620": {"A": (180.5, 234.7), "R": (215.5, 269.7), "P": (208.5, 262.7)},
    "NX630": {"A": (209.5, 263.7), "R": (244.5, 298.7), "P": (237.5, 291.7)},
    "NX820": {"A": (198.9, 263.8), "R": (233.9, 298.8), "P": (226.9, 291.8)},
    "NX840": {"A": (258.9, 323.8), "R": (293.9, 358.8), "P": (286.9, 351.8)},
    "NX860": {"A": (318.9, 383.8), "R": (353.9, 418.8), "P": (346.9, 411.8)},
    "NX860V": {"A": (422.4, 487.3)},
}
# What a brake adds: torque N·m, mass kg, inertia kg·m² (the NX by its table of rotor inertias).
NX_BRAKE = {"NX310": (2, 0.4, 6.8e-6), "NX420": (5, 0.9, 1.8e-5), "NX430": (5, 0.9, 1.8e-5), "NX620": (12, 1.1, 5.4e-5), "NX630": (12, 1.2, 5.4e-5),
            "NX820": (36, 3.5, 5.56e-4), "NX840": (36, 3.5, 5.56e-4), "NX860": (36, 3.5, 5.56e-4), "NX860V": (36, 3.5, 5.56e-4)}
# The same of the SMH, and the length in mm. The catalogue gives none for the 170; Parker's models are equally long.
SMH_BRAKE = {60: (2.2, 0.3, 1.25e-5, 31.5), 82: (4.5, 0.7, 4.3e-5, 43), 100: (9, 0.6, 1.04e-4, 47), 115: (9, 2, 1.0e-4, 45), 142: (22, 3, 2.0e-4, 50), 170: (72, 2.9, 1.6e-3, 0)}
KEY = ("key_width", "key_height", "key_length", "key_end", "key_over")


def smooth(size):
    return {k: v for k, v in size.items() if k not in KEY}


def braked(motor, torque, mass, inertia):
    motor["brake_torque"] = torque
    motor["mass"] = round(motor["mass"] + mass, 3)
    motor["inertia"] = float(f"{motor['inertia'] + inertia:.4g}")


def nx(data):
    # With a resolver, without a brake, IP65, with a key: one per winding.
    base = [m for m in data["motors"] if re.fullmatch(r"NX\d+(E|V)A[A-Z]R(70|90)[01]1", m["name"]) and m.get("options", {"Shaft": "with a key"})["Shaft"] == "with a key"
            and m["name"].endswith("R9001" if "V" in m["name"][:6] else "R7011")]
    out = []
    for m in base:
        code = re.match(r"(NX\d+)(E|V)A([A-Z])", m["name"])
        size = code[1] + ("V" if code[2] == "V" else "")
        fan = size == "NX860V"
        for sensor, feedback in FEEDBACK.items():
            of = {"X": "A", "Y": "A", "Q": "P", "S": "R"}.get(sensor, sensor)
            if of not in LENGTH[size] or (fan and sensor == "Y"):
                continue
            # Parker models cables with a resolver and Hiperface of the NX3 to NX6 only.
            for plug in ("9",) if fan else ("7", "1") if of != "P" and sensor != "Y" and size[2] in "346" else ("7",):
                for brake in "03":
                    for tight in "0" if fan else "01":
                        for key in "01":
                            one = copy.deepcopy(m)
                            one.pop("model_kind", None)
                            one["name"] = f"{code[1]}{code[2]}{sensor}{code[3]}R{plug}{brake}{tight}{key}"
                            one["options"] = {"Brake": "with" if brake == "3" else "without", "Connection": {"7": "connectors", "1": "cables", "9": "terminal box"}[plug],
                                              "Feedback": feedback, "Protection": "IP65" if tight == "1" else "IP44" if fan else "IP64", "Shaft": "with a key" if key == "1" else "smooth", "Size": size}
                            if one["name"] != m["name"]:
                                if one["name"] != m["name"].replace("A", "X", 1):  # Parker has one model for A and X
                                    one.pop("model", None)
                                one["size"]["body_length"] = LENGTH[size][of][brake == "3"]
                                if key == "0":
                                    one["size"] = smooth(one["size"])
                                if brake == "3":
                                    braked(one, *NX_BRAKE[size])
                            out.append(one)
    data["motors"] = out
    data["size_note"] = ("By Parker's order code: NX620E, sensor, winding, R, connection, brake, protection, shaft. NX860V is cooled by a fan. The size is measured on Parker's 3D models and agrees with the "
                         "catalogue, whose lengths are 0.5 to 1.6 mm more; keys to DIN 6885. The length is to the back of the motor: the connectors reach further. The motors with Parker's own 3D model are shown "
                         "with their connectors, the others without.")
    return f"{len(base)} windings of the NX3 to NX8, 400 V, in {len(out)} variants: resolver, Hiperface, Hiperface DSL, incremental or no sensor, with and without a brake, connectors or cables, IP64 or IP65"


def smh(data):
    flat = []
    for m in data["motors"]:
        if "forms" not in m:
            if m["options"]["Brake"] == "without" and "Connection" not in m["options"]:
                flat.append(m)
            continue
        for form in m["forms"]:
            one = {k: v for k, v in m.items() if k != "forms"}
            one["name"] = f"{m['name']} {form['name']}"
            one["size"] = form["size"]
            if form.get("model"):
                one["model"] = form["model"]
            flat.append(one)
    made = {m["name"]: m for m in flat}
    out = []
    for name in dict.fromkeys(re.sub("S$", "", n) for n in made):
        with_key = made.get(name) or made[name + "S"]
        frame, winding, flange, shaft = re.fullmatch(r"SMH(\d+) (\S+ \S+) (\d) (\d+)", name).groups()
        for brake in (False, True):
            for key in (True, False):
                own = name if key else name + "S"
                one = copy.deepcopy(made.get(own, with_key))
                one.pop("model_kind", None)
                if own not in made or brake:
                    one.pop("model", None)
                if not key:
                    one["size"] = smooth(one["size"])
                if brake:
                    torque, mass, inertia, longer = SMH_BRAKE[int(frame)]
                    braked(one, torque, mass, inertia)
                    one["size"]["body_length"] = round(one["size"]["body_length"] + longer, 2)
                one["name"] = own.replace("SMH", "SMHA", 1) if brake else own
                one["options"] = {"Brake": "with" if brake else "without", "Flange": f"{flange} · Ø{one['size']['pilot']:g}", "Shaft": "with a key" if key else "smooth", "Shaft Ø": f"{shaft} mm", "Size": f"SMH{frame}"}
                out.append(one)
    data["motors"] = out
    data["size_note"] = ("By Parker's order code: SMH, A with a brake, size, speed, torque, flange, shaft, S for a shaft without a key. The length is taken from the mounting face to the back with a resolver, the maker's LM, "
                         "and with a brake what the catalogue adds; for the SMH170 it says nothing and Parker's 3D models are equally long. With the SMH60 1,4 N·m's connectors on its back it is 2 mm more. "
                         "A motor with Parker's own 3D model is shown with its connectors, the others without.")
    windings = len({re.match(r"SMHA? ?\S+ \S+ \S+", m["name"].replace("SMHA", "SMH"))[0] for m in out})
    return f"{windings} servo motors SMH60 to SMH170 in {len(out)} variants: flanges and shafts, with a key or smooth, with and without a brake"


def main():
    apply = "--apply" in sys.argv[1:]
    for package, make in (("parker_nx", nx), ("parker_smh", smh)):
        folder = DRIVES / package
        data = json.loads((folder / "drives.json").read_text(encoding="utf-8"))
        summary = make(data)
        # In one order, whatever they were made from.
        last = ("size", "model", "options")
        data["motors"] = [{**{k: v for k, v in m.items() if k not in last}, **{k: m[k] for k in last if k in m}} for m in data["motors"]]
        names = [m["name"] for m in data["motors"]]
        assert len(names) == len(set(names)), "a name is there twice"
        print(f"{package}: {summary}")
        if not apply:
            continue
        words = json.loads((folder / "package.json").read_text(encoding="utf-8"))
        words["summary"] = summary
        words["note"] = data["size_note"] + (" The SMH170 60 N·m is 409 mm long in the catalogue and 440 mm in Parker's 3D models: the names with a connector (2I, IZ) have the models and their length, ask Parker which one holds." if package == "parker_smh" else "") + " Check the values against the maker's current data before ordering."
        for fact in words["facts"]:
            if fact["name"] == "Motors":
                fact["value"] = len(names)
        (folder / "package.json").write_text(json.dumps(words, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        save(folder, data)


if __name__ == "__main__":
    sys.exit(main())
