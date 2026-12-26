# ctrl3CAD library

Robots, motors and gearboxes for [ctrl3CAD](https://github.com/ctrl3CAD/ctrl3CAD). The program lists what is here in **Tools > Library to Download**, downloads what you choose and offers newer versions. What was downloaded works without a network.

| Category | What it holds |
| --- | --- |
| `robots` | 70 robots with their kinematics, limits, speeds and shapes: KUKA, ABB, FANUC, Yaskawa, Stäubli, Kawasaki |
| `drives` | Motors and gearboxes with their makers' values, for **Drive Sizing**: Siemens 1FK7, Neugart PLE |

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

Values in `drives.json` are in SI units, with speeds in rpm:

- **Motors:** `name`, `type` (`servo` or `stepper`), `rated_torque`, `stall_torque`, `peak_torque` (N·m), `rated_speed`, `max_speed` (rpm), `inertia` (kg·m²), `mass` (kg), `stall_current` (A). A stepper motor has `holding_torque`.
- **Gearboxes:** `name`, `ratio`, `stages`, `torque` and `peak_torque` at the output (N·m), `efficiency`, `inertia` at the input (kg·m²), `input_speed`, `max_input_speed` (rpm), `backlash` (arcmin), `mass` (kg).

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
