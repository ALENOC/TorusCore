<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../README.md) / Controller

# Controller: pins, start and protection

The controller `U_MCU` (`STM32G030C8T6`) checks the 12 V cable, switches the two 12 V branches on and off, runs the fans and stops the card when something is wrong. It works from the 3.3 V of the PC slot (`+3V3_STBY`).

> [!IMPORTANT]
> The [firmware](../firmware/README.md) follows the rules on this page. It is tested on a PC and in an emulator, never on a card. Fabrication is on hold (`G6 FAB HOLD`).

**On this page:** [cable and start](#cable-and-start) · [cooling protection](#cooling-protection) · [I2C bus](#i2c-bus) · [USB-C recovery](#usb-c-recovery) · [all pins](#all-pins)

## Before the first start

- **Write the firmware through `J_SWD` before the 12 V cable is connected for the first time.** An empty controller starts the boot loader of ST, which drives the pins `PA9` and `PA10`. The two branches are on other pins (`PA8` and `PC7`), so they stay off. But no protection works without the firmware.
- **Do not change the clock setting.** The controller uses its internal oscillator, because the oscillator pins are used for other signals.

## Cable and start

### What the cable allows

A 12V-2x6 cable shows its power limit with two sense contacts. The controller reads both in the same moment. Each one has a 10 kΩ pull-up resistor: a contact joined to ground reads 0, an open one reads 1.

| `SENSE0`, `SENSE1` | At the start | After setup |
| :--- | ---: | ---: |
| 1, 1 (both open) | 0&nbsp;W | 0&nbsp;W |
| 1, 1 (joined together) | 100&nbsp;W | 150&nbsp;W |
| 0, 1 | 150&nbsp;W | 300&nbsp;W |
| 1, 0 | 225&nbsp;W | 450&nbsp;W |
| 0, 0 | 375&nbsp;W | 600&nbsp;W |

Source: [Intel, document 613768, table 3-6](https://cdrdv2-public.intel.com/613768/613768_2.11.pdf#page=27). "After setup" means that the software of the PC has allowed the full power.

- **With 1, 1 the card does not start.** The controller cannot tell the first two lines apart. The project asks for a cable of 300 W or more.
- **The card never takes more than 300 W,** also with a larger cable. At full load it needs about 247 W (20.6 A).
- **With a cable that allows less than 275 W at the start, only PCB-A runs.** PCB-B follows when the software reports that the PC has allowed the full power.

### Start sequence

1. **Waiting.** Both branches off, switch and modules in reset. The cable reading must be stable. If it changes later, the card stops.
2. **PCIe switch.** Its supplies come from the slot. Its reset ends 100 ms after they are good. The 1.8 V supply has no signal of its own: check it on the first boards.
3. **Branch A, PCB-A.** The controller waits for the eFuse, both 5 V supplies and the 3.3 V. **Both fans must turn** before the reset of `M0` and `M1` ends, at least 100 ms after the supplies are good. Each reset also drives one SSD socket.
4. **Branch B, PCB-B.** At least 50 ms after branch A, in the firmware 500 ms. The same checks, then `M2` and `M3` start. Without the bridge branch B stays off.
5. **Running.** The controller watches both currents, the temperatures of board, exhaust air and modules, the fans, the bridge, the cable and all supplies. Every wait has a time limit.

After a fault both branches go off and stay off. The [firmware page](../firmware/README.md#lights) lists the light signals and how to start again.

## Cooling protection

**In hardware, without the controller**

- **No fan supply:** the transistors `Q_ILK1` and `Q_ILK2` keep branch B off.
- **Exhaust sensor at 90 °C:** `U_TEMP_EXH` turns branch A off. The fans then lose their supply, so branch B goes off too. The sensor allows branch A again at 80 °C. The firmware must therefore store the fault, otherwise the card would start again by itself. The firmware writes both values into the sensor before the modules start. Without it the sensor uses 80 and 75 °C.
- **Controller in reset:** resistors turn both branches off. A 1 kΩ resistor between each output of the controller and its eFuse lets the hardware win.

**In the firmware**

- **One fan stops, a sensor gives no data, a supply fails, or a temperature is too high:** the controller resets the modules, turns both branches off and stores the fault.
- **A module gives no data:** full fan speed, and above 150 W the card stops.
- **Fan speed:** at least 35% with the quiet kit and 26% with the hot kit. Full speed at 78.5 °C on a main chip. At 80 °C the modules are asked to do less, at 83 °C the card stops. See [all limits](thermal_cooling_design_a4.md#temperature-limits-in-the-firmware).
- **Watchdog:** a frozen controller resets itself, and the resistors turn both branches off.

**What to know**

- Each fan has its own control (`PA9`, `PB7`, 25 kHz, through a transistor that inverts the signal) and its own speed signal (`PC14`, `PF1`).
- Both fans share one supply from branch A, through `U_EFUSE_FAN`. A fan without supply cannot run, whatever the controller asks.
- A blocked grille does not stop the fans. Only the temperatures show it, so the [memory limits](simulations/thermal.md#lowest-fan-speed) always count.
- Air from outside, without own fans, needs its own proof of airflow. The firmware does not support this.

**Test on the first boards, with each fault made on purpose:** loss of branch A, open fan eFuse, each fan stopped, controller in reset, controller frozen. Record both enable signals, the fan supply, the fan speeds and the highest temperature.

## I2C bus

`I2C1` runs at 100 kHz. The controller is the master.

| Address | Chip |
| :--- | :--- |
| `0x21` | `U_EXP_SFP`: SFP+ status and control |
| `0x48` | `U_TEMP_EXH`: exhaust temperature |
| `0x64` | Module: temperature and power |
| `0x70` | `U_I2C_MUX_SFP`: data of the SFP+ modules |
| `0x71` | `U_I2C_MUX_SOM_A`: channel 0 = `M0`, 1 = `M1` |
| `0x72` | `U_I2C_MUX_SOM_B`: channel 0 = `M3`, 1 = `M2` |

- **Modules.** Their software answers at `0x64` with the [records of the firmware page](../firmware/README.md#data-between-the-modules-and-the-controller). Open one channel at a time, only while the module has power. A module that holds the bus blocks it as long as its channel is open, so the controller uses a time limit and frees the bus.
- **The three switches (`0x70` to `0x72`)** answer only while the 3.3 V supply of their board is on. After power-up all channels are closed.

**Control pins of the SFP+ ports, on `U_EXP_SFP`**

- **`P00` to `P05`, port 0:** `TX_FLT`, `TX_DIS`, `MOD_ABS`, `RX_LOS`, `RS0`, `RS1`. `TX_DIS` low switches the laser on. `RS0` and `RS1` high select 10 Gb/s.
- **`P10` to `P15`, port 1:** the same signals.
- **`P06`, `P07`:** `MUX_SFP0_SEL`, `MUX_SFP1_SEL`. Low = SSD socket, high = SFP+.
- **`P16`, `P17`:** not used, set as outputs and low.

Keep the selection pins, `TX_DIS`, `RS0` and `RS1` low while `+3V3_A` is off. A high level would feed current into chips without a supply. The [retimer](sfp1_retimer.md) of port 1 gives no status to the controller.

## USB-C recovery

The USB-C port can write new software into one module at a time. `MUX_SEL1` and `MUX_SEL0` select the module: 00 = `M0`, 01 = `M1`, 10 = `M2`, 11 = `M3`.

To start the recovery mode, the controller pulls `BOOT_MODE4` (contact `N33`) low, gives a reset of 20 ms on `SYS_RSTN` (`L34`) and then releases `BOOT_MODE4`.

The port carries only USB 2.0. The UART of the modules goes to the controller, not to the USB-C port.

## All pins

41 pins are signals, the other seven are supply, ground, reset and programming. The names follow the ST data sheet DS12991 Rev 6. A script compares this table with PCB-A (`docs/calc/check_docs.py`).

| Pin | Net |
| :--- | :--- |
| 1, `PC13` | `LED_HEARTBEAT` |
| 2, `PC14-OSC32_IN` | `FAN0_TACH` |
| 3, `PC15-OSC32_OUT` | `LED_BRIDGE` |
| 4, `VBAT` | `+3V3_STBY` |
| 5, `VREF+` | `+3V3_STBY` |
| 6, `VDD/VDDA` | `+3V3_STBY` |
| 7, `VSS/VSSA` | `GND` |
| 8, `PF0-OSC_IN` | `LED_FAULT` |
| 9, `PF1-OSC_OUT` | `FAN1_TACH` |
| 10, `NRST` | `MCU_NRST` |
| 11, `PA0` | `IMON_A_ADC` |
| 12, `PA1` | `IMON_B_ADC` |
| 13, `PA2` | `MCU_UART2_TX` |
| 14, `PA3` | `MCU_UART2_RX` |
| 15, `PA4` | `PG_5V0_M0` |
| 16, `PA5` | `PG_5V0_M1` |
| 17, `PA6` | `PG_5V0_M2` |
| 18, `PA7` | `PG_5V0_M3` |
| 19, `PB0` | `TEMP_BOARD_ADC` |
| 20, `PB1` | `PG_3V3_A` |
| 21, `PB2` | `PG_3V3_B` |
| 22, `PB10` | `PG_SW_0V95` |
| 23, `PB11` | `PG_EFUSE_A` |
| 24, `PB12` | `PG_EFUSE_B` |
| 25, `PB13` | `FLT_SLOT_N` |
| 26, `PB14` | `SENSE0_12V2X6` |
| 27, `PB15` | `SENSE1_12V2X6` |
| 28, `PA8` | `EFUSE_A_EN` |
| 29, `PA9` | `FAN0_PWM` |
| 30, `PC6` | `J_BRIDGE_A_PRSNT_N` |
| 31, `PC7` | `EFUSE_B_EN` |
| 32, `PA10` | `J_BRIDGE_B_PRSNT_N` |
| 33, `PA11` | `SW_PERST_N_DRV` |
| 34, `PA12` | `MUX_SEL0` |
| 35, `PA13` | `SWDIO` |
| 36, `PA14-BOOT0` | `SWCLK` |
| 37, `PA15` | `MUX_SEL1` |
| 38, `PD0` | `MCU_SOM_RST_0` |
| 39, `PD1` | `MCU_SOM_RST_1` |
| 40, `PD2` | `MCU_SOM_RST_2` |
| 41, `PD3` | `MCU_SOM_RST_3` |
| 42, `PB3` | `SOM_BOOT_MODE4_0` |
| 43, `PB4` | `SOM_BOOT_MODE4_1` |
| 44, `PB5` | `SOM_BOOT_MODE4_2` |
| 45, `PB6` | `SOM_BOOT_MODE4_3` |
| 46, `PB7` | `FAN1_PWM` |
| 47, `PB8` | `I2C1_SCL` |
| 48, `PB9` | `I2C1_SDA` |

**Rules for the firmware**

- `PC13` and `PC15` drive their lights through transistors.
- Boot mode and reset signals of the modules are open-drain outputs. Do not pull them up to the 3.3 V of the slot.
- `PA2` stays an input while the selected module has no power.
- Without PCB-B, switch on the internal pull-down resistors of `PA6`, `PA7` and `PB2`. These signals come from PCB-B.
- Keep the programming pins `PA13` and `PA14` free.
