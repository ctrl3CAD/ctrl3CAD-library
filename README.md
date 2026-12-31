# ctrl3CAD library

Robots, motors, gearboxes and aluminium profiles for [ctrl3CAD](https://github.com/ctrl3CAD/ctrl3CAD). The program shows what is here in **Tools > Library to Download**: every product with a 3D model you can turn and a 2D drawing with its main dimensions. It downloads what you choose and offers newer versions. What was downloaded works without a network.

| Category | What it holds |
| --- | --- |
| `robots` | 70 robots with their kinematics, limits, speeds and shapes: KUKA, ABB, FANUC, Yaskawa, Stäubli, Kawasaki |
| `drives` | Motors and gearboxes with their makers' values, for **Drive Sizing**: Siemens 1FK7, Parker NX and SMH, NORD IE3 and geared motors with helical, parallel shaft, helical bevel and worm gears, WEG W22 IE3, Neugart PLE |
| `profiles` | Aluminium profiles with T-slots, for **Structural Member** and **Aluminium Frame**: item, Bosch Rexroth, MiniTec, OpenBuilds V-Slot |

> Values are taken from published data and models of others. Check them against the maker's current data sheet before relying on them.

## A package

A folder `packages/<category>/<id>/` with a `package.json`:

```json
{
 "id": "siemens_1fk7",
 "name": "1FK7 servo motors",
 "category": "drives",
 "kind": "drives",
 "maker": "Siemens",
 "version": "1.0.0",
 "summary": "One line for the list",
 "facts": [{"name": "Rated torque", "value": "0.8 to 8.9", "unit": "N·m"}],
 "licence": "CC0-1.0",
 "source": "https://…",
 "note": "What to keep in mind",
 "preview": "preview.png"
}
```

| Kind | Its file | What is in it |
| --- | --- | --- |
| `robot` | `robot.json` and an STL per link | links, joints with axes, limits and speeds |
| `drives` | `drives.json` | `motors` and `gearboxes` with the page the values come from |
| `profiles` | `profiles.json` | `profiles` with their sizes, section values and the page they come from |

Values in `drives.json` are in SI units, with speeds in rpm:

- **Motors:** `name`, `type` (`servo`, `stepper`, `induction` or `geared`), `power` (kW), `rated_torque`, `stall_torque`, `peak_torque` (N·m), `rated_speed`, `max_speed` (rpm), `inertia` (kg·m²), `mass` (kg), `stall_current`, `rated_current` (A), `brake_torque` (N·m, of a motor with a brake). For an induction motor `peak_torque` is its torque at standstill. A stepper motor has `holding_torque`. The values of a `geared` motor are those of its output shaft, with the `ratio` of its own gears.
- **Gearboxes:** `name`, `ratio`, `stages`, `torque` and `peak_torque` at the output (N·m), `efficiency`, `inertia` at the input (kg·m²), `input_speed`, `max_input_speed` (rpm), `backlash` (arcmin), `mass` (kg).

A motor or gearbox can have `options`, what its maker offers it with: `{"Feedback": "Resolver", "Brake": "with"}`. The program makes a box to choose from out of each name; power, torque, speed, ratio, mounting and brake it takes from the values.

### Sizes of drives

The program makes the model and the drawing of a motor or gearbox itself, from the main dimensions in its `size`. All are in mm, and only what the maker's dimension sheet or a standard (IEC 60072-1) says is written. `size_source` and `size_note` beside the lists say where they come from.

| Key | Dimension |
| --- | --- |
| `flange_square`, `flange_corners`, `flange_thickness` | square flange: across its sides, across its corners, thickness |
| `housing`, `housing_length`, `body_length` | round housing of a gearbox: diameter and length; length without the shaft |
| `pilot`, `pilot_height`, `bolt_circle` | centring diameter and height, circle of the holes |
| `hole`, or `thread` and `thread_depth` | through holes of the flange, or threads in it |
| `hole_count` | how many there are, when not four; they are spread evenly, none on the axes, unless the next two say otherwise |
| `hole_angle`, `hole_step` | where the first stands, degrees from X, and how far the next one is |
| `hole_angles` | or where each of them stands: a list of degrees |
| `shaft`, `shaft_length`, `shaft_thread`, `shaft_thread_depth` | the shaft and the thread in its end |
| `collar`, `collar_length` | the thicker part of the shaft at the flange |
| `key_width`, `key_height`, `key_length`, `key_end`, `key_over` | parallel key: section, length, distance from the shaft's end, height over the shaft |
| `frame` | the body itself: diameter of a round one, side of a square one narrower than its flange |
| `flange_round` | diameter of a round flange (IEC B5), with `pilot`, `bolt_circle`, `hole` and `flange_thickness` |
| `shaft_height`, `foot_across`, `foot_along`, `foot_from_shaft`, `foot_hole` | IEC H, A, B, C and K of a motor with feet |
| `foot_width`, `foot_length`, `foot_pad`, `foot_thickness` | IEC AB, BB, AA and HA |
| `box_height`, `box_width`, `box_length` | terminal box: from the axis to its top (AD), its sides |
| `gear_length`, `gear_width`, `gear_top`, `gear_bottom` | geared motor: the housing of its gears behind the mounting face, its height over and under the axis (with feet it stands on the floor); `frame` is then the motor behind it |
| `motor_drop` | geared motor: how much lower the motor's axis lies |
| `motor_rise` | parallel shafts: how much higher the motor's axis lies; also of bevel and worm gears |
| `gear_from`, `gear_depth` | parallel, bevel and worm gears: from the mounting face to the housing, and its depth along the output |
| `gear_front`, `gear_back` | bevel and worm gears: from the output's axis to the housing's end away from the motor, and to the motor's side |
| `motor_length`, `motor_depth` | the same: the motor's length, and how far its axis lies behind the mounting face; `gear_length` is then from the output's axis to the motor |
| `recess` | how far the shoulder of the shaft, or the end of the hollow one, lies behind the mounting face |
| `bore`, `bore_length` | a hollow shaft; `shaft` is then its outside, `key_width` and `key_over` those of its keyway, `collar_length` how far it stands before the mounting face |
| `arm_hole`, `arm_height`, `arm_from`, `arm_width` | the eye that holds a gearbox on the shaft: its hole, over the output's axis, behind the mounting face, its width |
| `foot_front`, `foot_middle` | feet of bevel and worm gears: from the output's axis to the holes away from the motor; from these to a third pair between |
| `cover`, `cover_length` | the cover of a shrink disc on the hollow shaft, behind the housing; the bore ends under it |
| `flange_side`, `socket`, `socket_depth` | a flange with straight sides (`flange_round` is the same number) and slots over its corners; a centring let into it |
| `side_along`, `side_up`, `side_hole`, `side_ahead`, `side_low`, `side_width`, `side_thickness`, `side_length`, `side_height` | feet at the sides, for a wall: their holes along the output and up, how far the front ones stand before the mounting face and the lower ones under the axis; over both sides; thickness, length and height of a foot |
| `fore_length`, `fore_below`, `fore_above`, `fore_width`, `fore_drop` | gears before the gears: from the housing to the motor, below and over the axis they turn, their width, how much lower the motor stands |
| `fore_side`, `fore_rise`, `fore_front`, `fore_depth` | when these are worm gears the motor lies along the output: from the housing to its axis, how much higher it is, and the fore housing before and behind the middle; `fore_length` is then from the middle to the motor |
| `box_from` | how far the terminal box is behind the mounting face; of a geared motor, whose box stands at the side, behind the gears |
| `foot_end` | from the front edge of the feet to their first holes, where it differs from the other end |

A motor made with several mountings has `forms` instead of `size`: a list of `{"name": "B3", "size": {…}}`. The program shows one product for each. A size that many products share can stand once in `sizes` beside the lists, `{"572.1 80 SP B3": {…}}`; `size` is then its name.

`pilot`, `shaft`, `shaft_length` and `body_length` are needed, for a motor with feet its `frame`, height and holes; without them the product is listed with its values alone. `tools/add_sizes.py` writes the sizes of Siemens and Neugart, `tools/add_motors.py` the package of WEG, `tools/add_parker.py` the variants of the Parker motors and `tools/add_parker_models.py` their models, `tools/add_nord_ie3.py` that of the NORD motors, `tools/add_nord_geared.py` those of the helical geared motors and `tools/add_nord_units.py` those with parallel shafts, bevel and worm gears.

### The maker's own model

A product, or one of its `forms`, can have a `model` beside its `size`: the maker's STEP file, shown and placed instead of the simplified one. The size is still needed: the drawing takes its dimensions from it.

| Key | Meaning |
| --- | --- |
| `file` | a file of the package, `models/….stpz`: a STEP file packed by gzip, or `*.step` |
| `turn` | degrees about X, Y and Z, one after another |
| `shift` | mm along X, Y and Z, after the turn |

After these the mounting face lies at 0, the shaft runs along +Z and the connectors point up along +Y; the terminal box of a geared motor stands at +X. A size in `sizes` can have the `model` too: all products of that size show it.

Every size says in `model_kind` what its 3D model is: `original`, the maker's own, or `generated`, made by the program from the dimensions. `tools/models.py` keeps this and the counts in `package.json`:

```
tools/models.py                          original and generated models of every package
tools/models.py nord_sk572               the sizes of one package with the kind of their model
tools/models.py nord_sk572 "572.1 80 SP B3" motor.step --apply      gives a size the maker's model
tools/models.py --folder DIR --apply      adds a folder of STEP files named by the sizes, 572-1_80_SP_B3.step
tools/make_index.py
```

To add a model it finds how the drive lies in the STEP file (`tools/place_model.py`), compares its lengths with the catalogue and refuses a model that is more than 2 mm off. Sizes in `sizes` with the same dimensions take the model too. The maker has to allow passing its models on; say so in `licence`.

### Stores: where many models lie

A maker's models are large and only a few of them are ever looked at. They lie in a repository of their own for each maker, a *store*, so that this one stays small and a clone of it quick:

| Repository | Holds |
| --- | --- |
| ctrl3CAD-library | the list, values, sizes, options, previews, tools: everything to search and to choose |
| ctrl3CAD-models-parker | Parker's 3D models |

`stores.json` says where each store is, `"store": "parker"` in a `package.json` that the models of the package are there. The file `models/x.stpz` of the package `parker_nx` then lies in the store as `parker_nx/x.stpz`, and beside it `x.glb`, a small view of it for web pages (metres, the shaft along +Z, `KHR_mesh_quantization`).

`tools/make_index.py` looks for the clones of the stores beside this repository (`CTRL3D_STORES` names another folder); of a store that is not there it keeps what the index had. A file in a store is never changed, only added under a new name: an index that somebody still has names it by its SHA-256.

`"models": "on demand"` does the same with models that stay in the package's own folder.

A new store:

1. Make the repository `ctrl3CAD-models-<maker>` with a `LICENSE.txt` that says what the maker allows. Keep it under 1 GB, a file under 100 MB.
2. Add it to `stores.json` and `"store"` to the packages.
3. Put the models in with a tool of their own, as `tools/add_parker_models.py` does: it measures every file and leaves out what does not agree with the catalogue.
4. Run `tools/make_views.py` for the web and `tools/make_index.py`. Push the store first, then this repository.

### Reading it from a web page or another program

Everything is plain JSON and files over https; GitHub allows other pages to read them (`access-control-allow-origin: *`).

1. `https://raw.githubusercontent.com/ctrl3CAD/ctrl3CAD-library/main/index.json`: `stores` and `packages` with their `facts`, `products` and `files`. A file has its `size` and `sha256`; `later` means that it is not needed until its model is looked at.
2. A file is at `packages/<category>/<id>/<path>`, or, with a `store`, at `<store>/<id>/<path without models/>`.
3. `drives.json` of the package has the products. `options` and the values are what to choose by.
4. The view of a product is the `file` of its `model` with `.glb` for `.stpz`.

[web/index.html](web/index.html) does all of this in one page without a server: search, choice of a variant, the model to turn, values and the STEP file. Open it with `?library=https://…/` for another library, with `#parker_nx` for a package.

### Profiles

`profiles.json` has `maker`, `source`, `material` and the `profiles`. Lengths are in mm; `width` runs along x and `height` along y.

| Key | Meaning |
| --- | --- |
| `name`, `number`, `line` | as the maker calls it |
| `width`, `height`, `module` | the outside; the slots stand in the middle of each module |
| `slot`, `screw`, `mouth` | opening of a slot, the screw it is made for, the wider mouth of a V-slot |
| `closed` | sides without a slot: `bottom`, `right`, `top`, `left` |
| `area`, `ix`, `iy`, `it`, `mass` | mm², mm⁴ and kg/m from the maker's catalogue; `ix` is about the horizontal axis |
| `section` | the inside: `lip`, `inner`, `shoulder`, `depth` of the slot, `core` hole, `wall`, `chamber`, `room`, `room_width`, `centre`, `corner` |

The makers publish the outside, the slot and the values, not every wall. `tools/fit_profile.py` finds the inside that gives the published values: mostly within 3 %, at worst 11 % of a second moment. The program calculates with the maker's numbers. The drawn inside is not for checking whether a nut or a connector fits.

`tools/add_profiles.py` holds the makers' tables and writes the packages. It needs `numpy` and `scipy`.

## Adding one

1. Make the folder with its files. Every value needs a public source; leave out what the source does not say.
2. Only add shapes whose licence allows passing them on, and put that licence beside them as `LICENSE.txt`.
3. Run `python3 tools/make_index.py`. It checks everything and writes `index.json` with the size and SHA-256 of every file.
4. When you change a package, raise its version. The program offers an update by the version alone.

`tools/from_robots.py` makes packages of the robots in the program's own sources.

A company can keep a library of its own: a copy of this repository on a server or in a folder, with its address in the environment variable `CTRL3D_LIBRARY`.

## Licences

Robots of Universal Robots are not here: their terms allow the shapes to be downloaded only as part of a software package. They come with the program.

Each package has its own, named in its `package.json` and in its `LICENSE.txt`. The tools are under the GNU LGPL 2.1 or later, as the program. Names of makers and products are trademarks of their owners; none of them has made or approved these packages.
