#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Unified reproducible builder for TorusCore-A4 Rev. 1.4.

Pipeline:
  1. build_3d_models.py           (22 custom B-Rep .step models in TorusCore_A4.3dshapes/)
  2. build_libraries.py           (KiCad 10 symbols, 22 custom footprints + 3D links)
  3. build_schematics.py          (7 PCB-A + 5 PCB-B hierarchical sheets, 0 ERC)
  4. build_pcbs.py --phase place  (8L PCIe CEM x16 collision-free placement)
  5. route_astar.py               (0.10 mm 6-layer C++17 A* router + zone pour)
  6. kicad-cli pcb export step    (full 3D STEP boards incl. all components & connectors)
  7. build_cooling_solidcraft.py  (SolidCraft v0.47.0 cooling + full system assembly)
"""

import pathlib
import subprocess
import sys

SCRIPTS = pathlib.Path(__file__).resolve().parent
HW_DIR = SCRIPTS.parent


def main() -> None:
    steps = [
        [sys.executable, str(SCRIPTS / "build_3d_models.py")],
        [sys.executable, str(SCRIPTS / "build_libraries.py")],
        [sys.executable, str(SCRIPTS / "build_schematics.py")],
        [sys.executable, str(SCRIPTS / "build_pcbs.py"), "--phase", "place"],
        [sys.executable, str(SCRIPTS / "route_astar.py")],
        [
            "kicad-cli", "pcb", "export", "step", "--subst-models", "--force",
            "-o", str(HW_DIR / "TorusCore_A4_Base" / "TorusCore_A4_Base.step"),
            str(HW_DIR / "TorusCore_A4_Base" / "TorusCore_A4_Base.kicad_pcb"),
        ],
        [
            "kicad-cli", "pcb", "export", "step", "--subst-models", "--force",
            "-o", str(HW_DIR / "TorusCore_A4_Mezz" / "TorusCore_A4_Mezz.step"),
            str(HW_DIR / "TorusCore_A4_Mezz" / "TorusCore_A4_Mezz.kicad_pcb"),
        ],
        [sys.executable, str(SCRIPTS / "build_cooling_solidcraft.py"), "--mode", "both"],
    ]
    for cmd in steps:
        print(f"=== Running {' '.join(cmd)} ===")
        subprocess.run(cmd, check=True)
    print("TorusCore-A4 Rev. 1.4 full build complete.")


if __name__ == "__main__":
    main()
