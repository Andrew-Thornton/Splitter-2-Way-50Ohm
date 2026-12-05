# AGENTS.md

Guidance for AI coding agents working in this repository.

## What this is

A 2-way, 50 Ω resistive (star) splitter PCB. Three 16 Ω 2512 resistors (≈ Z0/3) join one input SMA and two output SMAs through coplanar waveguide on 0.51 mm RO4350B. The board is designed in KiCad 10 and checked with an openEMS FDTD simulation written in Python. It is a work in progress. Most changes adjust the simulation model so it matches the real board more closely.

Use the ideal circuit to sanity-check results: S21 ≈ S31 ≈ −6 dB across the band, and low S11 (the ideal splitter is matched).

## Layout

| Path | Contents |
|---|---|
| `pcb/` | KiCad project (`Resistive Splitter.kicad_pro/.kicad_sch/.kicad_pcb`) and exported Excellon drill files (`-PTH.drl`, `-NPTH.drl`). |
| `sim/pcb_large_sim.py` | Main full-board simulation. CI runs this file. |
| `sim/top_gnd.stl`, `sim/trace_in.stl`, `sim/middle_trace.stl` | Top-layer ground pour, the input trace and the centre (splitting) trace, exported from the KiCad layout. Loaded by the main sim. |
| `sim/CPW_Line.py` | Standalone test of a single CPW line, adapted from the openEMS example. |
| `sim/find_gap.py`, `sim/find_trace_width.py`, `sim/find_via_spacing.py` | Parameter sweeps on that CPW line (gap, centre width, via spacing). Each one runs 9–31 full FDTD simulations. |
| `sim/stl_dimensions.py` | Prints an STL's bounding box. Use it to check export units and placement. |
| `sub/openEMS-Project` | openEMS git submodule, pinned. `setup_venv.sh` builds it. Do not edit it. |
| `setup_venv.sh`, `requirements.txt` | Build openEMS and its Python bindings into `~/opt/openEMS` and create `venv/`. |
| `.github/workflows/run_sim.yml` | CI. Builds openEMS and runs the main sim on every push and PR. |
| `pictures/` | Images used by the README. |

## Setup

Target platform: Ubuntu 24.04. Install the apt packages listed in the README (CI installs the same list).

```bash
git submodule update --init --recursive
./setup_venv.sh            # slow: compiles openEMS from source
source venv/bin/activate
```

- The README has two errors. It says `./setup_venv.sh.sh` and `.venv/`, but the script is `./setup_venv.sh` and it creates `venv/`.
- The script needs `python3.12` on `PATH` and installs openEMS to `~/opt/openEMS`. Build output goes to `sub/openEMS-Project/build_<timestamp>.log`, not to the terminal. Read that log when a build fails.

## Running the simulation

```bash
cd sim                              # required, see below
python ./pcb_large_sim.py           # headless; same as CI
python ./pcb_large_sim.py --plot    # also opens AppCSXCAD and a matplotlib window (needs a display)
python ./pcb_large_sim.py --threads 7   # fix the engine thread count; default 0 = openEMS searches for the fastest
python ./pcb_large_sim.py --oversampling 20   # 5x more E-field frames for ParaView than the default 4 (5x the disk)
```

- **Run from `sim/`.** Output paths are anchored to the script's directory, but the STL files are loaded via `os.getcwd()`. Started from any other directory, the script can't find them.
- `FDTD.Run()` changes the process working directory and does not change it back. Build new paths from `SCRIPT_DIR`, never from `./relative` paths or `os.getcwd()`.
- A full run takes on the order of 20 minutes. Don't start one just to check a small edit. To check geometry only, set `run_sim = 0`: the script then writes the CSXCAD XML and stops before the FDTD run, and `--plot` opens that XML in AppCSXCAD.
- The pass/fail asserts near the end of the script are commented out. They come from the single-line CPW template and expect S21 ≈ 0 dB, so they don't apply to a splitter. Don't re-enable them unchanged.

Outputs (all gitignored):

- `sim/simulation/simulation.xml`: the CSXCAD geometry.
- `sim/pcb_large_sim/`: the openEMS working directory. It holds port data and `efield_efield_*.vtr` dumps of a plane at mid-substrate height, for viewing in ParaView. Each run deletes and recreates it (`cleanup=True`).
- `sim/results/s_parameters.png`: S11, S21 and S31 plot.

## Keeping the simulation in sync with the PCB

Part of the sim model is imported from KiCad and part is hard-coded. After any layout change, check both parts.

**Imported:**

- Holes are parsed from `pcb/Resistive Splitter-PTH.drl`. `ViaDrill` tools become stitching vias and `ComponentDrill` tools become SMA pins. All of them merge into the `GND` metal.
- The top ground, the input trace and the centre trace come from the three STLs.
- After a layout change, re-export the drill file and all three STLs from KiCad.

**Hard-coded in `pcb_large_sim.py`:**

- Board size: 75 × 40 mm.
- Substrate: 0.51 mm thick, εr 3.48, tanδ 0.0031.
- CPW: 620 µm width, 200 µm gap.
- Ports: input at y = 20 mm, outputs at y = 10 mm and y = 30 mm, all inset 500 µm from the board edge (`PORT_SHIFT`).
- Output trace end points: x = 53 mm.
- Resistor pad centres and sizes, body height, and the 16 Ω value.

**Coordinates:**

- The sim's drawing unit is µm. KiCad and its exports use mm.
- KiCad's origin is the board's top-left corner, with y pointing down. The drill file and STLs store y as negative. The sim negates y back (STL scale `[1000, -1000, 1000]`; drill `y_sim = -y_mm * 1000`). As a result, sim (x, y) in µm equals KiCad (x, y) in mm × 1000.
- In z, bottom air runs from 0 to 7000 µm (`air_spacing`) and the substrate from 7000 to 7510 µm. The top copper surface is at 7510 µm.
- The domain has `air_spacing` (7 mm) of air beyond the board on every side, with MUR absorbing boundaries on all six faces. Don't switch to `PML_8` without adding more air: its 8 cells would reach to within ~1 mm of the copper in z.
- Box conductors (ports, traces, pads, bottom ground) are zero-thickness sheets.
- openEMS does not snap metal or excitation boxes to the mesh. A zero-thickness box only exists in the sim if it sits exactly on a mesh line, so keep them at z = 7000 µm (bottom ground) or 7510 µm (top copper). Lumped elements and probes do snap to the nearest line.
- openEMS makes every x-edge inside a lumped resistor box resistive, overriding any metal there, and sets the box's total resistance between its two ends. Each resistor box runs from pad centre to pad centre, so the inner half of each pad is part of the resistor. Keep the top ground out from under the resistor with a no-pour rule area in KiCad. The script prints a `WARNING` when ground sits under a resistor.
- The STLs are 35 µm solids exported at z = 0.51–0.545 mm, which is already the top of the substrate. Translate them by `air_spacing` only. Check placement with `stl_dimensions.py`, or with AppCSXCAD via `--plot`.

## Conventions

- Don't commit generated output: `venv/`, `sim/simulation/`, `sim/pcb_large_sim/`, `sim/results/`, sweep output folders, or `*.vtr`.
- Don't commit `compare/`. It holds local copies of downloaded CI artifacts for comparing design variants, including zips over 100 MB.
- Don't commit KiCad autosave files (`_autosave-*`), backup folders (`*-backups/`) or `*.kicad_prl` files. `pcb/.gitignore` doesn't catch the autosave files.
- Make PCB and schematic changes in KiCad. Don't hand-edit `.kicad_pcb` or `.kicad_sch` text unless asked. The `SMA_CUSTOM` footprint library is not in the repo, but the footprint is embedded in the board file.
- Match the existing sim style: plain top-level scripts, dimensions as µm constants, and `print()` of key values so they appear in CI logs.
- Keep commit messages short and lowercase, matching the existing history.
- There is no test suite or linter. CI is the only automated check.

## CI

`.github/workflows/run_sim.yml` runs on every push and pull request, on ubuntu-24.04. It installs the apt packages, runs `setup_venv.sh`, runs `python3 ./pcb_large_sim.py` in `sim/`, and uploads two artifacts:

- `sim-plots`: `sim/results/*.png`
- `sim-field-dumps`: `sim/pcb_large_sim/*.vtr`

When dependencies change, update the README's apt list and the workflow together. Python packages go in `requirements.txt`.
