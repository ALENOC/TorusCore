<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/logo/banner-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/assets/logo/banner-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo/banner-wide-dark.svg">
    <img src="docs/assets/logo/banner-wide-light.svg" width="100%" alt="TorusCore. Four AI modules, 512 GB of LPDDR5X memory, one PCIe card.">
  </picture>
</p>

<p align="center">
  <a href="#project-status"><img src="docs/assets/badges/status.svg" height="28" alt="Status: design stage"></a>
  <a href="docs/decisions_a4.md"><img src="docs/assets/badges/revision.svg" height="28" alt="Revision 1.8"></a>
  <a href="hardware/README.md"><img src="docs/assets/badges/kicad.svg" height="28" alt="KiCad 10"></a>
  <a href="LICENSES/CERN-OHL-S-2.0.txt"><img src="docs/assets/badges/hardware.svg" height="28" alt="Hardware licence: CERN-OHL-S-2.0"></a>
  <a href="firmware/LICENSE"><img src="docs/assets/badges/firmware.svg" height="28" alt="Firmware licence: MIT"></a>
  <a href="software/LICENSE"><img src="docs/assets/badges/software.svg" height="28" alt="Software licence: Apache-2.0"></a>
  <a href="LICENSES/CC-BY-SA-4.0.txt"><img src="docs/assets/badges/docs.svg" height="28" alt="Documents licence: CC BY-SA 4.0"></a>
</p>

<p align="center">
  <b>English</b> ·
  <a href="docs/i18n/README.it.md">Italiano</a> ·
  <a href="docs/i18n/README.es.md">Español</a> ·
  <a href="docs/i18n/README.fr.md">Français</a> ·
  <a href="docs/i18n/README.de.md">Deutsch</a> ·
  <a href="docs/i18n/README.pt-BR.md">Português</a> ·
  <a href="docs/i18n/README.ru.md">Русский</a> ·
  <a href="docs/i18n/README.zh-CN.md">简体中文</a> ·
  <a href="docs/i18n/README.ja.md">日本語</a> ·
  <a href="docs/i18n/README.ko.md">한국어</a> ·
  <a href="docs/i18n/README.hi.md">हिन्दी</a> ·
  <a href="docs/i18n/README.ar.md">العربية</a>
</p>

> [!WARNING]
> **Prototype never built. Do not order or build the boards.** Design stage, revision 1.8. All boards are routed, but no card exists. Every figure on these pages is a calculation, not a measurement, and the pictures are computer drawings. See [Project status](#project-status).

TorusCore is an open hardware carrier card that runs large language models on a normal PC. It holds four [Axera A256S modules](https://www.axera-tech.com/en/product/3296.html), links them in a ring and cools them inside the space of a standard dual-slot PCIe card.

<p align="center">
  <a href="#the-card">Card</a> &nbsp;·&nbsp;
  <a href="#the-boards">Boards</a> &nbsp;·&nbsp;
  <a href="#cooling">Cooling</a> &nbsp;·&nbsp;
  <a href="#heatsink">Heatsink</a> &nbsp;·&nbsp;
  <a href="docs/simulations/README.md">Simulations</a> &nbsp;·&nbsp;
  <a href="#project-status">Status</a> &nbsp;·&nbsp;
  <a href="#help-the-project">Help</a> &nbsp;·&nbsp;
  <a href="#documents">Documents</a>
</p>

<p><img src="docs/assets/renders/card-front.webp" width="100%" alt="Complete TorusCore-A4 card with heatsink, duct, two fans and the bridge on the top edge"></p>

## The card

| | One card | Two cards |
| :--- | :---: | :---: |
| AI modules | 4 | 8 |
| LPDDR5X memory, up to | 512&nbsp;GB | 2&nbsp;x 512&nbsp;GB |
| Modules that one model can use | 4 | 4 per card |
| Bandwidth, GB/s | 1,092 | 2,184 |
| Compute, TOPS (FP4) | 1,024 | 2,048 |
| Heat at nominal load | 234&nbsp;W | 468&nbsp;W |

LPDDR5X is the low-power type of DDR5 memory. Memory, bandwidth and compute are peak values from the module data sheet. The largest memory needs modules with 128&nbsp;GB. These modules have no built-in storage, so the first cards are planned with 32 or 64&nbsp;GB modules, up to 256&nbsp;GB per card.

**Nominal load** means that every module works at its highest continuous power, 50&nbsp;W. The other parts of the card add 34&nbsp;W.

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/charts/blocks-dark.svg">
  <img src="docs/assets/charts/blocks-light.svg" width="100%" alt="Block diagram: four modules in a ring, a PCIe switch to the PC slot, SFP+ and USB-C">
</picture>
</p>

- **Little data goes through the PC slot.** The modules exchange the heavy data directly, over the ring on the card. The PC only sends the question and receives the text of the answer, which is very little data. That is why one PCIe 3.0 x4 link, about 3.5 GB/s, is enough. Its speed matters mainly while a model is loaded, and the modules can also load it from their own SSDs.
- **Fits common PCs.** The card has a full-size PCIe connector but uses only four lanes. A switch on the card shares them between the modules, so the motherboard does not have to split the slot.
- **Fast ring.** The modules exchange data over AXLink at 32 GT/s and do not load the PC slot.
- **Own storage.** Every module has an M.2 2230 SSD slot.
- **Own network.** Two SFP+ ports give 10 Gb/s links to other machines. Modules M0 and M1 use either their SSD or their SFP+ port, not both at once.
- **Low-cost boards.** All carriers use the same 8-layer stack. Parts and bare boards cost about $396 per card. The sockets of the bridge add about $39. Modules, cooling and the bare bridge board are not included.

> [!NOTE]
> **Parts may change over time.** TorusCore has one goal: a platform for AI inference at the lowest possible price, built with parts that you can really buy. Prices and stock move with the market, so later revisions may replace some parts with cheaper or easier to find ones. A replacement must keep the function and pass the same checks. The [parts list](docs/bom_carrier_a4.md) shows the current choice and its price date.

## In a PC

<p><img src="docs/assets/renders/pc-one-card.webp" width="100%" alt="Open PC with one TorusCore card, power supply, motherboard, memory and cables"></p>

One card takes two slots of a normal ATX case. It needs its own power cable from the power supply.

### Two cards

<p><img src="docs/assets/renders/pc-two-cards.webp" width="100%" alt="Open PC with two TorusCore cards, power supply, motherboard, memory and cables"></p>

Two cards sit in neighbouring slots. Each one has its own bridge, its own ring of four modules and its own power cable. The PC shares the requests between the two cards. The pictures show the two cards joined by the proposed A8 bridge, see the note below.

> [!NOTE]
> **TorusCore-A8 is a proposal, pending Axera approval.** One tall bridge would join the two cards into a single ring of eight modules. The public Axera documents describe only systems of two and four modules, so do not build this bridge before Axera confirms the larger ring. The carrier boards are already prepared for it.

<p align="center">
  <a href="docs/assets/renders/pc-cards.webp"><img src="docs/assets/renders/pc-cards.webp" width="400" alt="The two cards joined by the proposed A8 bridge, close view"></a>
  <a href="docs/assets/renders/pc-rear.webp"><img src="docs/assets/renders/pc-rear.webp" width="400" alt="Back of the PC with the two ventilated brackets"></a>
</p>

## The boards

Two carrier boards face each other with the heatsink between them. A third, small board joins them.

### Carriers

<p><img src="docs/assets/renders/pcb-a-assembled.webp" width="100%" alt="PCB-A with its parts, without modules"></p>

**PCB-A, lower board.** 312 x 111 mm, 469 parts. Places for modules M0 and M1, PCIe edge and switch, 12 V input, SFP+, USB-C.

<p><img src="docs/assets/renders/pcb-b-assembled.webp" width="100%" alt="PCB-B with its parts, without modules"></p>

**PCB-B, upper board.** 245 x 98 mm, 190 parts. Places for modules M2 and M3 and two M.2 drives. It is mounted face down.

### Modules

<p><img src="docs/assets/renders/module-mounting.webp" width="100%" alt="Two modules above PCB-A with their press-on connector, standoffs and screws"></p>

Every module is held by five M2.5 screws in threaded standoffs. The connector between module and carrier is pressed, not soldered: the carrier has only gold pads, so a module can be replaced.

### Bridge

<p align="center">
  <a href="docs/assets/renders/bridge-a4.webp"><img src="docs/assets/renders/bridge-a4.webp" width="400" alt="Bridge for one card with eight sockets"></a>
  <a href="docs/assets/renders/bridge-a8.webp"><img src="docs/assets/renders/bridge-a8.webp" width="400" alt="Bridge for two cards with sixteen sockets"></a>
</p>

The bridge replaces cables between the boards. It pushes onto gold contacts that sit in small recesses of the top edge. The short version joins the two boards of one card. The tall version joins two cards and is a proposal, pending Axera approval. [How the bridge works](docs/bridges.md).

### Bare boards

<p align="center">
  <a href="docs/assets/renders/pcb-a-bare-top.webp"><img src="docs/assets/renders/pcb-a-bare-top.webp" width="400" alt="PCB-A bare board, top side"></a>
  <a href="docs/assets/renders/pcb-a-bare-bottom.webp"><img src="docs/assets/renders/pcb-a-bare-bottom.webp" width="400" alt="PCB-A bare board, bottom side"></a>
  <a href="docs/assets/renders/pcb-b-bare-top.webp"><img src="docs/assets/renders/pcb-b-bare-top.webp" width="400" alt="PCB-B bare board, top side"></a>
  <a href="docs/assets/renders/pcb-b-bare-bottom.webp"><img src="docs/assets/renders/pcb-b-bare-bottom.webp" width="400" alt="PCB-B bare board, bottom side"></a>
</p>

Top and bottom of PCB-A, then of PCB-B. The openings make room for the memory chips under the modules. Select a picture to enlarge it.

## Cooling

<p><img src="docs/assets/renders/flow-3d.webp" width="100%" alt="Animation of the air: it enters at the fans, warms up in the heatsink and leaves through the grille of the bracket"></p>

Two 40 mm fans push air through a sealed duct. A copper [heatsink](#heatsink) touches all four modules at once, two from below and two from above. The air leaves the PC through the grille of the bracket. The animation shows a [3D flow calculation](docs/simulations/airflow.md) with the covers hidden. The colour is the air temperature.

<p><img src="docs/assets/renders/card-exploded.webp" width="100%" alt="Exploded view of the card"></p>

From top to bottom: backplate, PCB-B, heatsink with duct and fans, PCB-A, backplate. The bridge is on the top edge.

<p align="center">
  <a href="docs/assets/renders/card-bracket.webp"><img src="docs/assets/renders/card-bracket.webp" width="400" alt="Card seen from the bracket side"></a>
  <a href="docs/assets/renders/bracket-grille.webp"><img src="docs/assets/renders/bracket-grille.webp" width="400" alt="Bracket with grille, SFP+ and USB-C openings"></a>
  <a href="docs/assets/renders/card-fans.webp"><img src="docs/assets/renders/card-fans.webp" width="400" alt="Card seen from the fan side"></a>
  <a href="docs/assets/renders/heatsink-fins.webp"><img src="docs/assets/renders/heatsink-fins.webp" width="400" alt="Heatsink fins with the upper plate hidden"></a>
</p>

The pictures come from the project CAD files. The printed logo is drawn for illustration.

## Heatsink

<p><img src="docs/assets/renders/heatsink.webp" width="100%" alt="The heatsink alone: two copper plates with flat heat pipes, raised copper for chips and memory, aluminium fins between the plates"></p>

The main chips of the modules have no lid: the heatsink touches the bare silicon, only 12.8 x 10.0 mm. So it has **raised copper** where the heat is made: a block on each main chip and a bar on every two memory chips. **Heat pipes**, closed copper tubes with a little water inside, carry the heat along the card. Thin aluminium fins give it to the air.

<p><img src="docs/assets/renders/heatsink-parts.webp" width="100%" alt="The parts of the heatsink pulled apart"></p>

| Part | Qty | Size in mm |
| :--- | ---: | ---: |
| Flat heat pipes | 8 | 2.0 x 8.3 x 174 |
| Copper blocks for the main chips | 4 | 24 x 24 x 1.0 |
| Copper bars for the memory | 8 | 12 x 40 x 1.0 |
| Aluminium fins | 54 | 0.2 thick |
| Complete heatsink, 567 g | 1 | 176 x 80 x 19 |

- **Made for a low price.** It needs only common parts, one soldering step and one milling pass on each side, so small workshops can offer it too.
- **The heat pipes stay firmly in place.** They are soldered over their whole length, between the fins on one side and the copper bars and blocks on the other. In the calculation a shock of 50 g loads the solder with at most 1.0 MPa. At 100 °C it holds 15.6 MPa. A sample must confirm this.
- **Files for the maker:** [drawing (PDF)](hardware/mechanical/toruscore_a4_heatsink_drawing.pdf) and [3D model (STEP)](hardware/mechanical/toruscore_a4_heatsink.step).

> [!WARNING]
> **Do not order it yet, not even as a sample.** The height of the main chip is still open: Axera must confirm it, or a real module must be measured.

The [heatsink page](docs/heatsink.md) has all parts, tolerances, temperatures and what to ask a maker.

## Simulations

| Check | Result | Limit |
| :--- | ---: | ---: |
| Chip temperature, 215 W, 35 °C air | 77.8&nbsp;°C | 80&nbsp;°C |
| Hottest air at the fans, quiet kit with 215 W / hot kit with 200 W | 35 / 45&nbsp;°C | - |
| Fan noise while a model answers | 44&nbsp;dBA | 38&nbsp;dBA |
| Smallest eye of the 32 fast lanes | 56.7&nbsp;mV<br>0.53&nbsp;UI | at least 15&nbsp;mV<br>0.30&nbsp;UI |
| Loss of the worst 32 GT/s lane, one card, nominal | 26.2&nbsp;dB | 28&nbsp;dB |
| The same lane, worst-case board material | 29.0&nbsp;dB | 28&nbsp;dB |
| Largest voltage drop | 2.4% | 5% |
| Board rule errors (DRC and ERC) | 0 | 0 |
| Clashes between parts in 3D | 0 | 0 |

**Nominal** and **worst case** describe the board material. Nominal is a typical lot of the standard laminate. Worst case is a lot of the same laminate with 20% more loss. This is an assumption of the project, not a measured value ([exact meaning](docs/simulations/signal-integrity.md#what-nominal-and-worst-case-mean)).

No independent review has been done yet. Two lines of the table are over their target. The first is the noise: the small bare chips, the SSDs and the PCIe switch need more air than planned. The second is the loss: with worst-case material 4 of the 16 lanes between PCB-A and PCB-B lose more than 28 dB. Their eyes stay open in the model. In the proposed ring of two cards one lane is over the target also with nominal values. At 10 Gb/s all copper paths of the two SFP+ ports are under the 8.2 dB limit in the model, with the standard laminate. [Fast signals](docs/simulations/signal-integrity.md) explains the reasons and the options.

### Fast lanes

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/charts/eye-diagram-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/assets/charts/eye-diagram-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/charts/eye-diagram-dark.svg">
  <img src="docs/assets/charts/eye-diagram-light.svg" width="100%" alt="Eye diagrams of the weakest lane on one board and of the weakest lane through the bridge. Both eyes are larger than the red test eye.">
</picture>
</p>

The modules exchange data over 32 lanes, each at 32 GT/s. The picture shows the two weakest ones in the model. The empty area in the middle is the **eye**: there the receiver can tell a 1 from a 0. The red diamond is the smallest eye with which a receiver of PCIe 5.0, a public standard with the same speed, must still work. All 32 lanes have a larger eye. [How to read an eye diagram](docs/simulations/signal-integrity.md#eye-diagrams-of-the-32-lanes).

### Temperature and noise

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/charts/operating-points-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/assets/charts/operating-points-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/charts/operating-points-dark.svg">
  <img src="docs/assets/charts/operating-points-light.svg" width="100%" alt="Chip and memory temperature and fan noise in six operating conditions">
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

- **Height of the main chip.** The public Axera documents give 2.00, 2.44 and 3.97 mm. The heatsink depends on this value.
- **Module connector and screws.** Axera must confirm the part number, the land pattern and the way the module is fixed.
- **32 GT/s links.** The bridge adds loss. The signal must be checked with the electrical models of Axera and of the socket maker, and the proposed two-card ring needs a better material or shorter traces.
- **Clock outputs of the PCIe switch.** The public data sheet does not say if they need resistors to ground. Diodes must answer before fabrication, because the answer can change the boards.
- **Airflow and temperature.** The margins are small. They need a measurement on a sample.
- **Board maker.** The stack, the impedance and the gold contacts need confirmation and a test coupon.
- **Controller firmware.** It is written and passes its tests on a PC and in an emulator, but it has never run on a card. Its temperature limits come from the heat model and must be confirmed with measurements.

The full list is in [docs/status.md](docs/status.md). The questions for Axera are in [docs/gate0_vendor_checklist.md](docs/gate0_vendor_checklist.md).

## Help the project

This project is made by one person, part time. Every help is useful, and **independent reviews are very welcome**: schematics, boards, power, fast signals, cooling, mechanics or text.

If you find something to correct, please [open an issue](https://github.com/ALENOC/TorusCore/issues/new/choose) and choose the form that fits. The forms ask for the place of the error and for a source, so each report can be checked quickly:

| Form | Use it for |
| :--- | :--- |
| Design error | A mistake in schematics, boards, parts list or mechanics |
| Independent review | The result of a review, also when everything is correct |
| Simulation or calculation | A number or a model that does not look right |
| Document or translation | A wrong, unclear or badly translated text |
| Proposal | An idea for a change |

[CONTRIBUTING.md](CONTRIBUTING.md) has the few rules to follow.

## Documents

- [DESIGN_SPEC.md](DESIGN_SPEC.md): master specification, decisions and findings
- [docs/simulations](docs/simulations/README.md): all simulation results
- [docs/bridges.md](docs/bridges.md): bridge boards for one and two cards
- [docs/toruscore_a4_spec.md](docs/toruscore_a4_spec.md): how the card works, expected speed
- [docs/heatsink.md](docs/heatsink.md): heatsink: parts, drawing, how to have it made
- [docs/thermal_cooling_design_a4.md](docs/thermal_cooling_design_a4.md): cooling design
- [docs/bom_carrier_a4.md](docs/bom_carrier_a4.md): parts list and cost
- [docs/mcu_pinout_a4.md](docs/mcu_pinout_a4.md): controller: pins, start and protection
- [docs/decisions_a4.md](docs/decisions_a4.md): design choices and revisions
- [hardware](hardware/README.md): KiCad 10 projects, 3D models and CAD
- [firmware](firmware/README.md): firmware of the controller, tests and service tool
- [LICENSING.md](LICENSING.md): licences in detail

<details>
<summary><b>Main parts</b></summary>

| Function | Part |
| :--- | :--- |
| AI module | Axera A256S (AX8860P) |
| PCIe switch | Diodes PI7C9X3G808GP |
| Controller | STM32G030C8T6 |
| Clocks | LMK6H, 2x PI6CB33802, PI6CB33402 |
| Module supply | 4x TPS548B28, 5 V |
| Bridge sockets | TE 2327679-1 |
| Fans | 2x San Ace 40 9GA0412P3J01 |
| Boards | 8 layers (bridge 10), NP-175F, black, ENIG |

</details>

<details>
<summary><b>Repeat the checks</b></summary>

```bash
python3 docs/calc/check_a4.py
python3 docs/calc/check_bridge17.py
python3 docs/calc/lane_coupling.py --boards
python3 hardware/scripts/build_bom.py --check
python3 docs/calc/check_docs.py
python3 docs/calc/thermal_a4.py
python3 docs/calc/thermal_sim_a4.py
python3 docs/calc/heatsink_a4.py
for f in TorusCore_A4_Base TorusCore_A4_Mezz TorusBridge_A4 TorusBridge_A8; do
  kicad-cli sch erc --severity-all --exit-code-violations hardware/$f/$f.kicad_sch
  kicad-cli pcb drc --refill-zones --severity-all --schematic-parity --exit-code-violations hardware/$f/$f.kicad_pcb
done
```

The boards need KiCad 10. The other tests are listed on each simulation page.

</details>

## Licensing

TorusCore is open hardware. You may use, change, build and sell it. If you share a changed version of the hardware or of the documents, you must publish your changes under the same licence.

| Content | Licence |
| :--- | :--- |
| Hardware | [CERN-OHL-S-2.0](LICENSES/CERN-OHL-S-2.0.txt) |
| Firmware | [MIT](firmware/LICENSE) |
| Software | [Apache-2.0](software/LICENSE) |
| Documents, logo and pictures | [CC-BY-SA-4.0](LICENSES/CC-BY-SA-4.0.txt) |
| Axera module 3D model | [MIT](LICENSES/MIT.txt), copyright Axera |

[LICENSING.md](LICENSING.md) explains what you may do, what you must do and which material comes from others.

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

<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/logo/designed-in-italy-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/assets/logo/designed-in-italy-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo/designed-in-italy-wide-dark.svg">
    <img src="docs/assets/logo/designed-in-italy-wide-light.svg" width="100%" alt="Designed in Italy">
  </picture>
</p>
