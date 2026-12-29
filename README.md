<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/logo/banner-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/assets/logo/banner-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo/banner-wide-dark.svg">
    <img src="docs/assets/logo/banner-wide-light.svg" width="100%" alt="TorusCore. Four AI modules, 512 GB of memory, one PCIe card.">
  </picture>
</p>

<p align="center">
  <a href="#the-card">Card</a> &nbsp;·&nbsp;
  <a href="#the-boards">Boards</a> &nbsp;·&nbsp;
  <a href="#cooling">Cooling</a> &nbsp;·&nbsp;
  <a href="docs/simulations/README.md">Simulations</a> &nbsp;·&nbsp;
  <a href="#project-status">Status</a> &nbsp;·&nbsp;
  <a href="#documents">Documents</a>
</p>

TorusCore is an open hardware carrier card that runs large language models on a normal PC. It holds four Axera A256S modules, links them in a ring and cools them inside the space of a standard dual-slot PCIe card.

<p><img src="docs/assets/renders/card-front.webp" width="100%" alt="Complete TorusCore-A4 card with heatsink, duct and two fans"></p>

> [!WARNING]
> **Design stage, revision 1.6. Do not order or build it yet.** Both boards are routed, but no card exists. Every figure on these pages is a calculation, not a measurement. See [Project status](#project-status).

## The card

| | One card (A4) | Two cards (A8) |
| :--- | :---: | :---: |
| AI modules | 4 | 8 |
| Memory, up to | 512&nbsp;GB | 1&nbsp;TB |
| Bandwidth, GB/s | 1,092 | 2,184 |
| Compute, TOPS (FP4) | 1,024 | 2,048 |
| Heat at nominal load | 234&nbsp;W | 468&nbsp;W |

The memory is LPDDR5X. Memory, bandwidth and compute are peak values from the module data sheet. The ring of eight modules is not confirmed by Axera yet.

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/charts/blocks-dark.svg">
  <img src="docs/assets/charts/blocks-light.svg" width="100%" alt="Block diagram: four modules in a ring, a PCIe switch to the PC slot, SFP+ and USB-C">
</picture>
</p>

- **Fits common PCs.** The card needs one PCIe 3.0 x4 link. A switch on the card shares it, so the motherboard does not have to split the slot.
- **Fast ring.** The modules exchange data over AXLink at 32 GT/s and do not load the PC slot.
- **Own storage.** Every module has an M.2 2230 SSD slot.
- **Own network.** Two SFP+ ports give 10 Gb/s links to other machines. Modules M0 and M1 use either their SSD or their SFP+ port, not both at once.
- **Low-cost boards.** Both use the same 8-layer stack. Carrier parts and bare boards cost about $378 per card, without the modules and the cooling.

## The boards

Two boards face each other with the heatsink between them.

### Assembled

<p><img src="docs/assets/renders/pcb-a-assembled.webp" width="100%" alt="PCB-A with two modules, connectors and power stages"></p>

**PCB-A, lower board.** 312 x 111 mm, 438 parts. Modules M0 and M1, PCIe edge and switch, 12 V input, SFP+, USB-C.

<p><img src="docs/assets/renders/pcb-b-assembled.webp" width="100%" alt="PCB-B with two modules and two M.2 drives"></p>

**PCB-B, upper board.** 245 x 98 mm, 186 parts. Modules M2 and M3. It is mounted face down.

### Bare

<p align="center">
  <a href="docs/assets/renders/pcb-a-bare-top.webp"><img src="docs/assets/renders/pcb-a-bare-top.webp" width="400" alt="PCB-A bare board, top side"></a>
  <a href="docs/assets/renders/pcb-a-bare-bottom.webp"><img src="docs/assets/renders/pcb-a-bare-bottom.webp" width="400" alt="PCB-A bare board, bottom side"></a>
  <a href="docs/assets/renders/pcb-b-bare-top.webp"><img src="docs/assets/renders/pcb-b-bare-top.webp" width="400" alt="PCB-B bare board, top side"></a>
  <a href="docs/assets/renders/pcb-b-bare-bottom.webp"><img src="docs/assets/renders/pcb-b-bare-bottom.webp" width="400" alt="PCB-B bare board, bottom side"></a>
</p>

Top and bottom of PCB-A, then of PCB-B. The openings make room for the memory chips under the modules. Select a picture to enlarge it.

## Cooling

<p><img src="docs/assets/renders/card-fans.webp" width="100%" alt="Card seen from the fan side"></p>

Two 40 mm fans push air through a sealed duct. A copper heatsink with 44 fins touches all four modules at once, two from below and two from above.

<p><img src="docs/assets/renders/card-exploded.webp" width="100%" alt="Exploded view of the card"></p>

From top to bottom: backplate, PCB-B, heatsink with duct and fans, PCB-A, backplate.

<p align="center">
  <a href="docs/assets/renders/heatsink-fins.webp"><img src="docs/assets/renders/heatsink-fins.webp" width="400" alt="Heatsink fins with the upper plate hidden"></a>
  <a href="docs/assets/renders/card-bracket.webp"><img src="docs/assets/renders/card-bracket.webp" width="400" alt="Card seen from the bracket side"></a>
</p>

The pictures come from the project CAD files. Fan blades and the printed logo are drawn for illustration.

## Simulations

| Check | Result | Limit |
| :--- | ---: | ---: |
| Module temperature, 215 W, 45 °C air | 77.3&nbsp;°C | 80&nbsp;°C |
| Fan noise while a model answers | 37&nbsp;dBA | 38&nbsp;dBA |
| Loss of the worst 32 GT/s lane | 25.9&nbsp;dB | 28&nbsp;dB |
| Largest voltage drop | 1.2% | 5% |
| Board rule errors (DRC and ERC) | 0 | 0 |
| Clashes between parts in 3D | 0 | 0 |

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/charts/operating-points-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/assets/charts/operating-points-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/charts/operating-points-dark.svg">
  <img src="docs/assets/charts/operating-points-light.svg" width="100%" alt="Module temperature and fan noise in six operating conditions">
</picture>
</p>

**All tests, with data and commands:**

- [Temperature and noise](docs/simulations/thermal.md)
- [Airflow in the duct](docs/simulations/airflow.md)
- [Fast signals](docs/simulations/signal-integrity.md)
- [Power supply](docs/simulations/power-integrity.md)
- [Board and assembly checks](docs/simulations/board-checks.md)

## Project status

Routing and 3D assembly are complete. Fabrication is on hold until these points are closed:

- **Module height.** Two Axera documents differ by 1.97 mm. The heatsink depends on this value.
- **Module socket.** Axera must confirm the part number and the land pattern.
- **32 GT/s links.** The loss is inside the limit, but a simple eye test without the module's equaliser does not pass. The vendor models are needed.
- **Airflow.** The duct still needs a 3D simulation and a measurement.
- **Board maker.** The stack and the impedance need confirmation and a test coupon.
- **Land patterns.** Some connectors and power parts are not yet checked against their drawings.

The full list is in [docs/continue_rev16.md](docs/continue_rev16.md). The questions for Axera are in [docs/gate0_vendor_checklist.md](docs/gate0_vendor_checklist.md).

## Documents

- [DESIGN_SPEC.md](DESIGN_SPEC.md): master specification, decisions and findings
- [docs/simulations](docs/simulations/README.md): all simulation results
- [docs/toruscore_a4_spec.md](docs/toruscore_a4_spec.md): system architecture
- [docs/thermal_cooling_design_a4.md](docs/thermal_cooling_design_a4.md): cooling design
- [docs/bom_carrier_a4.md](docs/bom_carrier_a4.md): parts list and cost
- [docs/mcu_pinout_a4.md](docs/mcu_pinout_a4.md): microcontroller pins and power sequence
- [docs/decisions_a4.md](docs/decisions_a4.md): decision log
- [hardware](hardware/README.md): KiCad 10 projects, 3D models and CAD
- [LICENSING.md](LICENSING.md): licences in detail

<details>
<summary><b>Main parts</b></summary>

| Function | Part |
| :--- | :--- |
| AI module | Axera A256S (AX8860P) |
| PCIe switch | Diodes PI7C9X3G808GP |
| Controller | STM32G030C8T6 |
| Clocks | AK7HAF1, 2x PI6CB33802 |
| Module supply | 4x TPS548B28, 5 V |
| Board-to-board links | Amphenol MCIO 4i |
| Fans | 2x San Ace 40 9GA0412P3J01 |
| Boards | 8 layers, NP-175F, ENIG |

</details>

<details>
<summary><b>Repeat the checks</b></summary>

```bash
python3 docs/calc/check_a4.py
python3 docs/calc/thermal_a4.py
python3 docs/calc/thermal_sim_a4.py --no-plots
for b in Base Mezz; do
  f=hardware/TorusCore_A4_$b/TorusCore_A4_$b
  kicad-cli sch erc --severity-all --exit-code-violations $f.kicad_sch
  kicad-cli pcb drc --severity-all --exit-code-violations $f.kicad_pcb
done
```

The boards need KiCad 10. The other tests are listed on each simulation page.

</details>

## Licensing

TorusCore is open hardware. You may use, change, build and sell it. If you share a changed version, you must publish your changes under the same licence.

| Content | Licence |
| :--- | :--- |
| Hardware | [CERN-OHL-S-2.0](LICENSES/CERN-OHL-S-2.0.txt) |
| Documents, logo and pictures | [CC-BY-SA-4.0](LICENSES/CC-BY-SA-4.0.txt) |
| Axera module 3D model | [MIT](LICENSES/MIT.txt), copyright Axera |
| Firmware (planned) | MIT |
| Software (planned) | Apache-2.0 |

[LICENSING.md](LICENSING.md) explains what you may do, what you must do and which material comes from others.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo/designed-in-italy-dark.svg">
    <img src="docs/assets/logo/designed-in-italy-light.svg" width="280" alt="Designed in Italy">
  </picture>
</p>

## Support the project

TorusCore exists only as a design today. The next step is real hardware: making the first boards and buying the four AI modules to test them. This is the most expensive part of the project. If you want to see this card work, a donation of any size helps to pay for the boards and the modules.

<p align="center">
  <a href="https://buymeacoffee.com/alenoc">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo/buy-me-a-coffee-dark.svg">
      <img src="docs/assets/logo/buy-me-a-coffee-light.svg" width="280" alt="Buy me a coffee">
    </picture>
  </a>
</p>
