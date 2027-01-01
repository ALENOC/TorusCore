<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../README.md) / Firmware

# Firmware

This is the program of the controller `U_MCU` (STM32G030C8T6). It turns the 12 V branches on and off, runs the fans, reads the temperatures and stops the card when something is wrong. **The card must not run without it.** It is made for boards of revision 1.8: the first files of revision 1.7 use other pins (`D-53`).

> [!IMPORTANT]
> The firmware is complete and tested on a PC and in an emulator. **It has never run on a real card**, because no card exists yet. The limits marked "bench" in [board.h](src/board.h) must be confirmed on the first boards. Fabrication remains on hold.

- **[src/control.c](src/control.c):** all decisions: start sequence, limits, faults, fan speed, commands.
- **[cooling_guard.h](cooling_guard.h):** last judge: no power without cooling.
- **[src/bus.c](src/bus.c):** I2C1: exhaust sensor, SFP+ control, data of the modules.
- **[src/hal.c](src/hal.c), [src/main.c](src/main.c):** pins, timers, watchdog, main loop of 10 ms.
- **[src/board.h](src/board.h):** all limits, times and addresses in one place.
- **[tools/torusctl.py](tools/torusctl.py):** reads the card and sends commands through `J_SWD`.
- **[tools/torus_agent.py](tools/torus_agent.py):** runs on each module and sends its temperature.
- **[test/](test):** model of the card with simulated faults, emulator.

## Build and test

You need `arm-none-eabi-gcc`, `make`, a C compiler and Python 3. No ST library is used.

```sh
cd firmware
make            # build/torus_a4.elf, .bin and .hex, about 10 KB
make test       # 94 cases with simulated faults, 400 random runs, tools
pip install unicorn
make emulate    # runs the real image with a model of the chip and of the card
```

## Write it into the controller

Do this **before the 12 V cable is connected for the first time**. `J_SWD` has 3.3 V, SWDIO, SWCLK and ground, in this order. The 3.3 V come from the PCIe slot. The tool uses OpenOCD and an ST-Link probe, `--interface` selects another probe.

```sh
python3 tools/torusctl.py flash build/torus_a4.elf
python3 tools/torusctl.py status
```

**Do not stop the program with a debugger while the modules run.** The watchdog keeps running, resets the controller after 0.5 s and both 12 V branches go off.

If the controller does not start after the first programming, switch the PC off and on once. An empty chip starts its boot loader until then.

## Lights

| Light | Meaning |
| :--- | :--- |
| Heartbeat, slow (1 s on, 1 s off) | The modules run |
| Heartbeat, fast | Start in progress |
| Heartbeat, one short flash every 2 s | Modules off |
| Bridge | Bridge and PCB-B are connected |
| Fault, 1 to 12 flashes, then a pause | See the table |

| Flashes | Cause, detail in `torusctl.py status` |
| ---: | :--- |
| 1 | No 12 V cable, or a cable below 300 W. The card starts by itself when a good one arrives. |
| 2 | The cable changed while the card was running. Detail: new code |
| 3 | Slot or standby supply. Detail: 1 slot 12 V, 2 supply of the PCIe switch, 3 standby supply |
| 4 | Supply on PCB-A. Detail: missing: 1 eFuse, 2 3.3 V, 4 and 8 the two 5 V. 128: already on before the start |
| 5 | Supply on PCB-B. Detail: the same |
| 6 | Fan. Detail: 1 fan 0, 2 fan 1, 3 both |
| 7 | Temperature. Detail: 0 to 3 module, 4 exhaust, 5 board |
| 8 | Sensor. Detail: 1 exhaust or blocked I2C bus, 2 board, 3 SFP+ control chip |
| 9 | More than the power limit. |
| 10 | The controller restarted while the modules were running. Detail: reset flags |
| 11 | Bridge removed. |
| 12 | More than 150 W without data from a module. |

After a fault both 12 V branches stay off, also after a restart of the controller. **Switch the PC off, remove the cause, switch it on again.** Or use `torusctl.py clear` and then `torusctl.py start`. The PCIe switch keeps running after a fault of the modules.

## Cooling guard

No branch gets power without a permit from [cooling_step](cooling_guard.h). It needs both fans at speed before the modules start. When a fan, a supply, a sensor or a temperature fails, it takes the permit away and does not give it back. The permit alone is not enough: cable, power and reset times are checked too.

**Temperature limits (`D-71`).** At 80 °C on a main chip or memory the card asks for less load, at 83 °C it stops. These values are made for chips without a lid and for the new [heatsink](../docs/heatsink.md). They come from the heat model and are not measured yet. See [all limits and their reasons](../docs/thermal_cooling_design_a4.md#temperature-limits-in-the-firmware).

## Data between the modules and the controller

The controller reads each module over I2C0. The module answers at address `0x64` like a small memory of 256 bytes. Linux has a driver for this. Set it up on each module, then start the agent:

```sh
echo slave-24c02 0x1064 > /sys/bus/i2c/devices/i2c-0/new_device
python3 torus_agent.py
```

The kernel needs `CONFIG_I2C_SLAVE_EEPROM` and an I2C driver with target mode. **This is not verified yet on the A256S.** Without this data the fans stay at full speed and the card stops above 150 W.

**Module to card**, 16 bytes at `0x00`, twice per second. Numbers are little-endian.

| Byte | Content |
| ---: | :--- |
| 0, 1 | `T`, version 1 |
| 2 | Counter, changes with every record |
| 3 | Bit 0: the PC has set up the full power of the cable |
| 4, 5 | Case temperature in 0.1 °C |
| 6, 7 | Memory temperature in 0.1 °C, `0x8000` = not available |
| 8, 9 | Power in 0.1 W |
| 10 to 14 | 0 |
| 15 | CRC-8, polynomial `0x07` |

**"Case temperature" is the surface of the main chip.** Its sensors are inside and show more: about 3 to 6 °C at 50 W, an estimate. The agent sends their value without a correction. This is the safe side: the fans run faster and the card asks for less load earlier. If the room air is above 35 °C, measure the difference and correct it, for example with `--offset -4`.

**Card to module**, 24 bytes at `0x40`.

| Byte | Content |
| ---: | :--- |
| 0, 1 | `C`, version 1 |
| 2 | Counter |
| 3 | Bits: 0 slow down, 1 full fan speed, 2 module data missing, 3 PC ready, 4 bridge fitted, 5 PCB-B on, 6 hot kit |
| 4, 5 | State, fault |
| 6 to 9 | Power limit in W, power in 0.1 W |
| 10 to 13 | Exhaust and board temperature in 0.1 °C |
| 14 to 17 | Speed of both fans |
| 18 | Fan setting in % |
| 19, 20 | SFP+ ports: bit 7 port in use, bit 3 no light, bit 2 empty, bit 0 fault |
| 21 | Number of the module |
| 23 | CRC-8 |

**When bit 0 is set, the software must reduce the load.** The agent can start a program for this with `--hook`. If the load does not fall, the card stops.

A cable that allows less than 275 W at the start runs only PCB-A. PCB-B follows when the software reports that the PC has set up the full power (byte 3).

## Not included

- Operation with fans outside the card.
- Reading of the optical modules (temperature, light).
- A list of old faults: only the last one is kept.

## Licence: MIT

Everything in this folder, apart from this page, is under the [MIT licence](LICENSE). In plain words:

- **You may** use, copy, change, publish and sell the firmware, alone or inside a closed product.
- **You must** keep the copyright line and the licence text in all copies.
- **No warranty.** You use it at your own risk.

Put this at the top of every new source file:

```c
// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
```

Libraries from others, for example the ST drivers, keep their own licence. Put each one in its own folder together with its licence text. Do not add GPL code, because it would change the terms for the whole firmware image.
