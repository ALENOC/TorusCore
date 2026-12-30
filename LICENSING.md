<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Licensing

Copyright (c) 2026 ALENOC.

TorusCore is open hardware. You may use, study, change, build and sell it. If you pass on a changed version, you must share your changes under the same licence. This page explains the terms in plain words. The licence texts are the binding version.

| Content | Folder | Licence |
| :--- | :--- | :--- |
| Hardware | `hardware/` | [CERN-OHL-S-2.0](LICENSES/CERN-OHL-S-2.0.txt) |
| Documents, pictures, logo, calculation scripts | `docs/` and main folder | [CC-BY-SA-4.0](LICENSES/CC-BY-SA-4.0.txt) |
| Axera module model | one file in `hardware/libraries/` | [MIT](LICENSES/MIT.txt), copyright Axera |
| Firmware | `firmware/` | [MIT](firmware/LICENSE) |
| Software | `software/` | [Apache-2.0](software/LICENSE) |

The firmware and software folders hold their licence and no code yet. The terms already apply to everything that will be added.

## Hardware: CERN-OHL-S-2.0

This is the CERN Open Hardware Licence, version 2, strongly reciprocal. It covers the schematics, boards, symbols, footprints, 3D models, mechanical parts, parts list and the scripts in `hardware/`.

**You may**

- copy and share the design files;
- change them, or use them inside a larger design;
- build the card for yourself or for others, and sell it.

**You must**

- keep the copyright, licence and source notices (section 3.1);
- say what you changed and when, if you share a changed version (section 3.3);
- share a changed version as a whole under CERN-OHL-S-2.0 (section 3.3);
- give the complete design files, or tell people where they are, to everyone who receives a card you made (section 4).

Parts that anyone can buy, such as chips and connectors, are "Available Components". They keep their own terms.

The licence also covers patents. Everyone who shares the design under it grants the patent rights needed to use what they shared. A person who starts a patent lawsuit over the design loses those rights (section 7).

**Notice to keep with the files**

```text
Copyright (c) 2026 ALENOC
This source describes Open Hardware and is licensed under the CERN-OHL-S v2.
You may redistribute and modify this source and make products using it under
the terms of the CERN-OHL-S v2 (https://ohwr.org/cern_ohl_s_v2.txt).
This source is distributed WITHOUT ANY EXPRESS OR IMPLIED WARRANTY, INCLUDING
OF MERCHANTABILITY, SATISFACTORY QUALITY AND FITNESS FOR A PARTICULAR PURPOSE.
Please see the CERN-OHL-S v2 for applicable conditions.
Source location: https://github.com/ALENOC/TorusCore
```

## Documents and pictures: CC-BY-SA-4.0

This is the Creative Commons Attribution-ShareAlike licence. It covers the README, everything in `docs/`, the pictures, the charts, the simulation data, the logo files and the scripts in `docs/`.

**You may** copy, share, translate and change this material, also for commercial use.

**You must**

- name the source and link to the licence;
- say if you changed something;
- share changed versions under the same licence.

A credit line that is enough:

> TorusCore by ALENOC, https://github.com/ALENOC/TorusCore, CC BY-SA 4.0

## Firmware: MIT

This covers the code that runs on the card, in `firmware/`.

**You may** use, copy, change, publish and sell it, also inside a closed product.

**You must** keep the copyright line and the licence text in every copy.

The short licence is on purpose: anyone who builds a card can adapt its controller without further duties. The board files stay under CERN-OHL-S-2.0, so changes to the hardware must still be shared.

## Software: Apache-2.0

This covers the programs that run on the PC, in `software/`.

**You may** use, copy, change, publish and sell it, also inside a closed product.

**You must**

- pass on the licence text and the `NOTICE` file (section 4);
- mark the files you changed (section 4).

Contributors also grant the patent rights needed to use what they added. Who starts a patent lawsuit over the software loses them (section 3).

## Contributions

If you send a change, you agree that it is published under the licence of the folder it goes into. You keep the copyright on your work. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Material from others

| Material | Owner and licence | Where it is used |
| :--- | :--- | :--- |
| 3D model of the A256S module with its connector | Axera, MIT | `Axera_A256S_Official_3106B.step`, unchanged. Also inside the STEP file of the full assembly, and visible in the pictures |
| Pin table of the A256S module | Axera, MIT | `a256s_pinout_verified.json`, footprint and symbol |
| Standard footprints and 3D models | KiCad libraries, CC-BY-SA-4.0 with an exception for designs | Both boards and their STEP files |
| Inter typeface | The Inter Project Authors, SIL OFL 1.1 | Logo and charts, as drawn outlines. No font file is included |

- **Axera.** Axera publishes the model in the releases of [a256s-docs](https://github.com/AXERA-TECH/a256s-docs/releases/tag/hardware-3d-20261218), a repository under the MIT licence. The copyright notice is in the `.license` file next to the model. Keep it when you copy the model.
- **KiCad.** The exception of the [KiCad libraries](https://www.kicad.org/libraries/license/) lets a design use library parts without taking over their licence. The library collections themselves are not included here.
- **Data sheets.** Pin numbers and dimensions were taken from manufacturer documents. The documents are not included.

## Names and logos

The licences above cover the design and the pictures. They do not give trademark rights. Do not use the TorusCore name or logo in a way that suggests that your version is the original or is approved by this project.

Axera, KiCad, PCI Express and all other names belong to their owners. This project is not connected to them.

## No warranty

Everything here is provided as it is, without any warranty. The card has not been built or tested. Anyone who builds it is responsible for electrical safety, heat, radio emissions and the approvals needed in their country.

## How to find the licence of a file

1. Many text files name their licence in the first lines (`SPDX-License-Identifier`).
2. For all other files, [REUSE.toml](REUSE.toml) lists the licence by folder.
3. The full texts are in [LICENSES](LICENSES). The file `LICENSE` repeats the hardware licence, because it is the main one.
