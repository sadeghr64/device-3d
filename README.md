# Device-3D — Interactive Offline 3D Engineering & Photo-to-3D Toolkit + Agent Skill

[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen.svg)](#requirements)
[![Offline PBR + GLB 2.0](https://img.shields.io/badge/output-PBR%20HTML%20%2B%20GLB%20%2B%20OBJ%20%2B%20STL-orange.svg)](#key-features)
[![Live 3D Gallery](https://img.shields.io/badge/Live%20Demos-GitHub%20Pages-00bfa5.svg)](https://sadeghr64.github.io/device-3d/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Device-3D (`v4.0`)** is an open-source **AI Agent Skill** and **zero-dependency Python 3D builder** that generates photorealistic, single-file **offline interactive PBR 3D HTML viewers**, standard binary **glTF 2.0 (`.glb`)** models (for Blender, PowerPoint, Windows 3D Viewer, Unity & Unreal), **PNG / 6-view catalog sheets**, **OBJ**, and **STL** for industrial equipment, mechanical assemblies, buildings, and photo-to-3D conversions.

> **Live Interactive 3D Gallery (GitHub Pages):** [https://sadeghr64.github.io/device-3d/](https://sadeghr64.github.io/device-3d/)  
> Persian documentation is also available inside the skill package at [device-3d/README.md](device-3d/README.md).

---

## Key Features

### Interactive Offline PBR 3D Studio Viewer (`v4.0`)
- **7 Display Modes**:
  1. **Solid** — Full opaque shading with ACES Filmic tone mapping
  2. **Glass** — Physical clearcoat transparent shells & walls revealing internal assemblies
  3. **X-Ray** — Translucent ghost view with selected-part highlighting
  4. **Exploded View** — Adjustable spread slider + automatic play/pause animation
  5. **Section Cut** — **Half cut**, **3/4 industrial cutaway**, and **slice** along `X / Y / Z` with flip toggle
  6. **Wireframe** — Technical mesh inspection
  7. **Clay** — Sculptural studio clay mode for pure geometry review
- **True PBR Real-Time Rendering (`MeshPhysicalMaterial` + GPU PMREM)**:
  - **Physically-based metallic/roughness & clearcoat shading**, GPU-prefiltered studio IBL reflections, **ACES Filmic tone mapping**, 4-point lighting, **2048×2048 PCF soft shadows**, and a grounded **studio floor disc**
  - **14 Procedural Tri-Channel PBR Textures (`Albedo + Bump + Roughness`)**: `steel`, `painted`, `insulation`, `grating`, `ceramic`, `concrete`, `tile`, `raised`, `plaster`, `metal`, `rack`, `foliage`, `asphalt`, `wood`
  - **3 Lighting Environments**: Dark Technical Studio, Daylight, and Warm Industrial Showroom
  - **3D Point-to-Point Measurement Ruler (`M`)**: Click any two surface points to measure exact Euclidean distance + `ΔX / ΔY / ΔZ` in millimeters
  - Smooth animated camera transitions, keyboard shortcuts (`1–7`, `M`, `R`, `F`, `Space`), 3D part callouts, and 360° turntable spin
- **Built-in Offline Exporters (In-Browser & Python CLI)**:
  - **Binary glTF 2.0 (`.glb`)** with PBR materials, named part nodes, vertex colors & meter scaling — opens directly in **PowerPoint, Blender, Windows 3D Viewer, Unity & Unreal**
  - Current view **PNG** & **2×3 Multi-View Catalog Sheet (PNG)** with title & overall bounding dimensions (`mm`)
  - Grouped **Wavefront OBJ** (`.obj`) and **Binary STL** (`.stl`) reflecting current motion & explode state
- **Reference Photo Comparator**:
  - Embed reference photos offline (`refImages`) and compare them side-by-side (picture-in-picture) or as a semi-transparent overlay directly on top of the 3D model

### Photo-to-3D CLI Toolkit (`device-3d/scripts/photo_to_3d.py`)
- `inspect --grid` — Extract image dimensions, real dominant `#RRGGBB` palette, subject bounding box, symmetry score, and a calibrated 10×10 percentage grid overlay
- `relief --color / --invert` — Convert any photo into a watertight **full-color 3D bas-relief** (`mesh.colors`) or **lithophane** ready for 3D printing (`.stl`)
- `lathe` — Automatically trace a side-view silhouette of a symmetric object (bottle, vase, insulator, nozzle, shaft) into a revolved 3D `lathe` model
- `extrude` — Trace 2D outer contours of logos, gaskets, or flat brackets into beveled 3D plates
- `layers` — Separate multi-color emblems or maps into multi-level explodable 3D layers

### Parametric Engineering Builder & Verification (`device-3d/scripts/build.py`)
- **Rich Primitives**: `box` (rounded), `cylinder` / cone, `ring` / sector, `sphere`, `torus`, `plate` (with circular `holes`, polygonal `cutouts`, and `bevel`), `lathe`, `helix` (springs/coils), `loft` (smooth cross-section transitions), `path` (pipes/cables), and `mesh` (with per-vertex `colors`)
- **Mechanical Assembly Assertions**: Validates coaxial clearances & engagement depths (`fits`) and exact 3D contact anchors (`joints`) down to sub-millimeter tolerances
- **Standard Parts Library (`device-3d/scripts/geom_helpers.py`)**: `flange`, `hex_bolt`, `hex_nut`, `bearing`, `spur_gear`, `spring`, `cooling_fins`, `loft_rect_to_circle`, `wall_with_openings`, `radial_array`, `linear_array`
- **Transparent Evidence Provenance**: Every part carries an explicit evidence level (`documented`, `analogous`, `inferred`, or `concept`) linked to numbered `sources` and `specs`

---

## Live Offline Demos (Included)

Clone or download the repository and open any of these self-contained files directly in your browser (WebGL 2):

| Demo | File | Highlights |
|---|---|---|
| **DN50 PN16 Industrial Ball Valve** | [`device-3d/examples/ready/valve.html`](device-3d/examples/ready/valve.html) | EN 1092-1 flanges, `lathe` body/ball, `helix` spring, 90° quarter-turn animation, 3/4 cutaway |
| **Brushless Outrunner Motor** | [`device-3d/examples/ready/motor.html`](device-3d/examples/ready/motor.html) | 12-tooth stator, 14-pole rotor, exploded view, rotating shaft/can assembly |
| **Electronic Desktop Module** | [`device-3d/examples/ready/module.html`](device-3d/examples/ready/module.html) | Coaxial connector/panel/PCB fit verification, sliding plug animation |

---

## Installation & Download

### Option 1: Clone with Git (Recommended)
```bash
git clone https://github.com/sadeghr64/device-3d.git
cd device-3d
```

### Option 2: Download ZIP
Click **Code → Download ZIP** on GitHub and extract the archive anywhere on your machine.

### Option 3: Install as an AI Agent Skill
Use the included installer script to copy the `device-3d` skill into any project's `.agents/skills/` directory (compatible with Antigravity and Agent Skills harnesses):

**Windows (PowerShell):**
```powershell
.\install.ps1 -TargetDir "C:\path\to\your\project"
```

**macOS / Linux:**
```bash
chmod +x install.sh
./install.sh /path/to/your/project
```

Or open the cloned repository directly — [`.agents/skills.json`](.agents/skills.json) automatically registers `device-3d/SKILL.md`.

---

## Quick Start (CLI)

### Requirements
- **Python 3.9+** (standard library only — zero `pip` packages needed for building 3D HTML viewers)
- For `photo_to_3d.py`: works out of the box on **Windows** (uses built-in `.NET System.Drawing`) or with `pip install pillow` on **macOS / Linux**
- Any modern browser with **WebGL 2** to view generated HTML files

### 1. Validate, Build Offline PBR HTML, and Export Standard GLB (glTF 2.0)
```bash
# Validate scene geometry, fits, and joints only
python3 device-3d/scripts/build.py device-3d/examples/module.json

# Build a standalone offline PBR HTML viewer
python3 device-3d/scripts/build.py device-3d/examples/module.json work/module.html

# Export directly to binary glTF 2.0 (.glb) for Blender / PowerPoint / Windows 3D Viewer
python3 device-3d/scripts/export_glb.py device-3d/examples/module.json work/module.glb

# Generate and build the parametric industrial ball valve (HTML + GLB)
python3 device-3d/examples/valve.py work/valve.json
python3 device-3d/scripts/build.py work/valve.json work/valve.html
python3 device-3d/scripts/export_glb.py work/valve.json work/valve.glb
```
*(On Windows, replace `python3` with `py -3` if needed.)*

### 2. Convert a Photo to 3D
```bash
# Inspect image palette, dimensions, symmetry, and export a 10x10 reference grid
python3 device-3d/scripts/photo_to_3d.py inspect photo.jpg --grid work/grid.png

# Full-color watertight 3D bas-relief
python3 device-3d/scripts/photo_to_3d.py relief photo.jpg work/relief.json --width 140 --depth 12 --grid 72 --color --embed-ref
python3 device-3d/scripts/build.py work/relief.json work/relief.html

# Revolved 3D lathe from a symmetric object silhouette
python3 device-3d/scripts/photo_to_3d.py lathe bottle.png work/bottle.json --height 220 --embed-ref
python3 device-3d/scripts/build.py work/bottle.json work/bottle.html

# Beveled 3D extrusion from a logo or flat part silhouette
python3 device-3d/scripts/photo_to_3d.py extrude logo.png work/logo.json --width 120 --thick 10 --bevel 1.5 --embed-ref
python3 device-3d/scripts/build.py work/logo.json work/logo.html

# Explodable multi-layer 3D model from a graphic/emblem
python3 device-3d/scripts/photo_to_3d.py layers emblem.png work/layers.json --levels 4 --embed-ref
python3 device-3d/scripts/build.py work/layers.json work/layers.html
```

### 3. Run Unit Tests
```bash
python3 -B device-3d/scripts/test_build.py -v
```

---

## Repository Structure

```text
device-3d/
├── README.md                       # Official international documentation (English)
├── LICENSE                         # MIT License + third-party asset notices
├── CONTRIBUTING.md                 # Contribution guidelines
├── install.sh / install.ps1        # Skill installer scripts (macOS/Linux & Windows)
├── .agents/skills.json             # Auto-discovery manifest for Agent Skills harnesses
├── .github/workflows/ci.yml        # Automated cross-platform CI tests
└── device-3d/                      # Self-contained Agent Skill package
    ├── SKILL.md                    # Main AI agent procedure & engineering rules
    ├── README.md                   # Persian guide
    ├── assets/                     # Offline viewer template, engine.js, Vazirmatn font, licenses
    ├── examples/                   # Parametric & JSON scenes + ready-to-open offline HTMLs
    ├── references/                 # Scene schema (v2.5/v3), research protocol, photo-to-3D guide
    └── scripts/                    # build.py, photo_to_3d.py, geom_helpers.py, test_build.py, check.cjs
```

---

## License & Third-Party Notices

- Project source code and documentation are released under the **MIT License** — see [LICENSE](LICENSE).
- Bundled third-party assets inside `device-3d/assets/`:
  - **Three.js** (`engine.js`) — MIT License ([`THREE-LICENSE.txt`](device-3d/assets/THREE-LICENSE.txt))
  - **Vazirmatn Font** (`Vazirmatn.ttf`) — SIL Open Font License 1.1 ([`VAZIR-LICENSE.txt`](device-3d/assets/VAZIR-LICENSE.txt))

---

## Disclaimer

Generated 3D models are designed for structural understanding, engineering communication, visualization, and interactive presentation. They do **not** replace certified manufacturer Mechanical GA drawings, finite-element analysis, or production tolerance specifications.
