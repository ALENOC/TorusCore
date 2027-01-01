<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../README.md) / How the card works

# How the card works

This page describes the whole system: the modules, the two data paths, power, clocks, start and software. The exact rules for the boards are in the [design specification](../DESIGN_SPEC.md), the reasons for the choices on the page [design choices](decisions_a4.md).

> [!IMPORTANT]
> The card is a design. Nothing has been built or measured, and fabrication is on hold (`G6 FAB HOLD`). The [status page](status.md) lists what is open.

**On this page:** [in short](#in-short) · [boards](#the-boards) · [modules](#the-modules) · [PC slot](#the-way-to-the-pc) · [ring](#the-ring-between-the-modules) · [speed](#expected-speed) · [SSD and network](#ssd-network-and-usb) · [power](#power) · [clocks](#clocks) · [start](#start-of-the-card) · [software](#software) · [tests](#order-of-the-tests)

## In short

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/charts/blocks-dark.svg">
  <img src="assets/charts/blocks-light.svg" width="100%" alt="Block diagram: four modules in a ring, a PCIe switch to the PC slot, SFP+ and USB-C">
</picture>
</p>

- **Four small computers on one card.** Each Axera A256S module has its own processor, its own AI unit and up to 128 GB of memory. Each one runs Linux.
- **One model is shared between them.** Every module keeps a part of the model and calculates its part of each step.
- **A fast ring joins the modules.** They exchange their partial results over AXLink, without the PC.
- **The PC only sends the question and reads the answer.** This is very little data, so an older PC is enough.

| | One card | Two cards |
| :--- | ---: | ---: |
| Modules | 4 | 8 |
| Memory, up to | 512&nbsp;GB | 2&nbsp;x 512&nbsp;GB |
| Bandwidth, GB/s | 1,092 | 2,184 |
| TOPS (FP4) | 1,024 | 2,048 |

PCB-A alone, with two modules and up to 256 GB, is only for the first tests. Two cards work as two separate rings of four, and each card runs its own model. One ring of eight modules is a **proposal, pending Axera approval** (`D-38`). All modules of a ring must have the same memory size.

## The boards

- **PCB-A, 312 x 111.15 mm.** Modules `M0` and `M1`, PCIe contact, PCIe switch, 12 V input, controller, SFP+, USB-C and two SSD sockets.
- **PCB-B, 245 x 98 mm.** Modules `M2` and `M3` and two SSD sockets. It is mounted face down above the heatsink.
- **Bridge `TorusBridge_A4`, 200 x 39.64 mm.** Joins the two boards and closes the ring. See [bridge boards](bridges.md).
- **Bridge `TorusBridge_A8`, 200 x 81.28 mm.** The proposal for two cards.

The [heatsink](heatsink.md) has its own page. Fans, duct and bracket are on the page [cooling design](thermal_cooling_design_a4.md).

## The modules

The data come from the public [Axera documentation](https://a256s.readthedocs.io/) of the module.

- **Processor.** Axera `AX8860P`: 16 Arm Cortex-A55 cores up to 1.65 GHz and an AI unit (NPU) with 256 TOPS in FP4.
- **Memory.** 32, 64 or 128 GB of LPDDR5X, 256 bits wide, 273 GB/s.
- **Storage.** Modules with 32 and 64 GB have built-in storage (eMMC) and start from it. Modules with 128 GB have none and are made to start from an SSD. The first cards use 32 or 64 GB.
- **Power.** One supply of 5 V, 50 W continuous. The carrier must be able to give at least 15 A for short peaks.
- **Temperature.** The main chip has no lid. Its surface must stay at or below 80 °C. Inside, the chip slows down at 100 °C.
- **Size.** 78 x 78 mm, five screws, connector with 644 contacts: 82 for 5 V, 453 for ground, 105 for signals, 4 unused.

**The four fast ports of a module**

| Port | Use on the card | Speed |
| :--- | :--- | :--- |
| `PHY0` | PC, through the switch | 1 lane, 8&nbsp;GT/s |
| `PHY1` | Neighbour on the same board | 4 lanes, 32&nbsp;GT/s |
| `PHY2` | Neighbour through the bridge | 4 lanes, 32&nbsp;GT/s |
| `PHY3` | SSD or SFP+ | 1 lane, 8 or 10&nbsp;Gb/s |

**Rules that every carrier must follow**

1. **Capacitors.** The module has none on its fast lanes. Every lane needs 220 nF on the board, on the sending side only. They are close to the module. On the four lanes from `M2` to the bridge they are behind the bridge contacts (`D-67`).
2. **Clock.** The module has no PCIe clock. Every port in use needs 100 MHz from the board.
3. **Pull-up resistors** of module signals go only to the supply pins that the module offers (`VDDIO_1V8`, `VDDIO_G0`, `VDDIO_G3`, `VDDIO_G4`). Otherwise current flows into a module without power and it starts in a wrong mode.
4. **5 V and ground** use all contacts evenly.

The list of all contacts is in [a256s_pinout_verified.json](../hardware/libraries/a256s_pinout_verified.json), made from the Axera table.

## The way to the PC

The card has a full-size PCIe contact but uses four lanes. The switch `PI7C9X3G808GP` of Diodes shares them: four lanes to the PC and one lane to each module.

- **PC side:** PCIe 3.0 with four lanes, about 3.5 GB/s.
- **Each module:** PCIe 3.0 with one lane, about 900 MB/s.
- **Older PCs work too.** The PC sees one switch with four devices. It does not have to divide the slot, which many older PCs cannot do.

What passes here is the question, the answer and, if needed, the model while it is loaded. The heavy data between the modules does not pass here.

## The ring between the modules

The order is **`M0`, `M1`, `M3`, `M2`** and back to `M0`. Each connection has four lanes in each direction, 32 GT/s for each lane, 16 GB/s in each direction. From one module to any other there are at most two steps.

| Connection | Way | Copper |
| :--- | :--- | ---: |
| `M0` and `M1` | PCB-A | 133 to 148&nbsp;mm |
| `M1` and `M3` | Bridge | 93 to 121&nbsp;mm |
| `M3` and `M2` | PCB-B | 125 to 146&nbsp;mm |
| `M2` and `M0` | Bridge | 94 to 120&nbsp;mm |

- **The copper** counts both boards, without the 26 to 36 mm on the bridge.
- **No active chip** is in the ring: no switch and no amplifier.
- **In the model all 32 lanes work,** each with a larger eye than a receiver of PCIe 5.0 needs. See [eye diagrams](simulations/signal-integrity.md#eye-diagrams-of-the-32-lanes).

**Two cards with the A8 bridge (proposal).** The ring would pass through all eight modules: `M0`, `M1` of the first card, `M1`, `M0`, `M2`, `M3` of the second card, `M3`, `M2` of the first card. At most four steps from one module to any other.

## Expected speed

For **one module** Axera publishes these speeds in its [brief](https://www.axera-tech.com/sites/default/files/2026-11/20261126182204_1129.pdf) (page 2, weights with 4 bits, 4,096 tokens in and 1,024 out). A token is a word or a part of a word.

| Model | Reads, tokens/s | Writes, tokens/s |
| :--- | ---: | ---: |
| Qwen3.5-9B | 2,959 | 68.1 |
| Qwen3.8-27B | 1,262 | 35.1 |
| Qwen3.5-35B A3B | 5,276 | 86.8 |

For **one card** there is only an estimate of the writing speed, for one user at a time and weights with 4 bits:

| Model size (active part) | Memory | Tokens/s |
| :--- | ---: | ---: |
| 125 billion (12) | 75&nbsp;GB | 113 |
| 284 billion (20) | 160&nbsp;GB | 70 |
| 552 billion (30) | 310&nbsp;GB | 48 |
| 671 billion (37) | 380&nbsp;GB | 39 |
| 70 billion, all active | 42&nbsp;GB | 21 |
| 405 billion, all active | 230&nbsp;GB | 3.8 |

- **Numbers in brackets.** Many large models use only a part of their weights for each token (mixture of experts). Only this part must be read from memory each time, so they are much faster.
- **How it is calculated.** The time to read the active part from the memory of four modules, at 78% of the peak bandwidth, plus the time for the exchange over the ring (13 GB/s and 1.5 µs for each step). The script is `check_a4.py`, part 9.
- **Calculation and software take extra time.** The target for the first card is at least 85% of these values.
- **Several tokens in one step are not counted.** The first two speeds of Axera are higher than the memory of one module allows with one token in each step (about 60 and 20 tokens/s). So they most likely use a method that writes several tokens at once. The same method could also make the card faster.
- **Two cards** answer twice as many users. With the proposed ring of eight a model could use up to 1 TB.

## SSD, network and USB

- **SSD.** One M.2 2230 socket for each module, PCIe 3.0 with one lane, about 900 MB/s. A module can load its part of the model from here, so the PC does not need much memory.
- **Network.** Two SFP+ ports with 10 Gb/s, for `M0` and `M1`. They share `PHY3` with the SSD: each of the two modules uses either its SSD or its network port. Port 1 has a [retimer](sfp1_retimer.md), because its lane is longer.
- **USB-C.** Service port on the bracket. It can write new software into one module at a time, see [USB-C recovery](mcu_pinout_a4.md#usb-c-recovery).

## Power

- **From the cable.** A 12V-2x6 cable for 300 W or more feeds the modules, the SSDs and the fans. At nominal load, with the fans at full speed, the card takes 247 W (20.6 A), for short moments up to about 31 A.
- **From the slot.** About 6 W for the PCIe switch and its supplies. The two 12 V supplies are never joined.
- **Two branches.** Branch A feeds PCB-A and the fans, branch B feeds PCB-B. Each one has an electronic fuse (eFuse), and B starts 0.5 s after A.
- **5 V next to each module.** One converter of 20 A for each module. 60 A at 5 V over the whole board would cause large losses, so 12 V travels and is converted close to the module.
- **12 V for PCB-B** comes through a short harness with six wires at the top edge.

All values are on the page [power supply](simulations/power-integrity.md).

## Clocks

The card has two groups of 100 MHz clocks that are never joined (`D-08`):

- **From the PC:** the clock of the slot goes to the PCIe switch, which passes it on to `PHY0` of all modules.
- **Own oscillator:** `LMK6HA10000ADLER` with distribution chips on both boards, for AXLink and the SSDs. An older PC may have a clock that is not clean enough for 32 GT/s, so the ring does not depend on it. The jitter is at most 87 fs, the limit of PCIe 5.0 is 150 fs.

## Start of the card

1. The PC starts. The controller and the PCIe switch get power from the slot.
2. The controller checks the 12 V cable and switches branch A on. When both fans turn, `M0` and `M1` start.
3. Branch B follows with `M2` and `M3`.
4. Each module starts Linux from its built-in storage or from its SSD.

The controller also watches temperatures, fans and supplies, and stops the card when something is wrong. See [pins, start and protection](mcu_pinout_a4.md) and the [firmware](../firmware/README.md).

## Software

- **On each module.** Linux (Debian, Ubuntu or Buildroot). For one module Axera publishes [Model Manager](https://github.com/AXERA-TECH/ax-model-manager), which runs models with `llama.cpp` and answers over the usual web interface for language models.
- **For four modules.** The public Axera documentation names [four modules with AXLink and 512 GB](https://github.com/AXERA-TECH/a256s-docs/blob/main/source/01_overview/configurations.md) as a system for models with 552 billion parameters. The software that shares one model over the ring of this card must still be tested (`R-01`).
- **For temperatures.** A small program from this project, [`torus_agent.py`](../firmware/tools/torus_agent.py), runs on each module and sends its temperature to the controller.
- **No own chip design and no own driver** are needed in this project.

**If the ring could not be used,** one model could also be divided in layers between groups of modules, and the PCIe lanes would carry the results. In the calculation this costs less than 0.2% while the answer is written and less than 1.5% while a long question is read.

## Order of the tests

1. **Answers of the suppliers,** see [questions](gate0_vendor_checklist.md).
2. **Development kit of Axera:** memory speed, start of the modules, AXLink between two modules.
3. **PCIe switch** in an older and in a newer PC.
4. **PCB-A with two modules:** supplies under load, all devices found, ring connection without errors for 24 hours.
5. **Complete card:** 24 hours at full load, temperatures, speed with real models.
6. **Two cards** in one PC.

The values that each step must reach are in the [design specification](../DESIGN_SPEC.md#13-when-the-card-works), the risks [there too](../DESIGN_SPEC.md#17-risks).
