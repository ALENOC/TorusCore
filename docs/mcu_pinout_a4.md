<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# TorusCore-A4 Rev. 1.7 controller

The STM32G030C8T6 runs from `+3V3_STBY`. The table lists the connections on PCB-A. The [firmware](../firmware/README.md) follows the rules on this page. It is tested on a PC and in an emulator, not yet on a card. Bench tests are open. **G6 FAB HOLD.**

## 1. Pin map

All 41 general-purpose pins are assigned. The other seven pins provide power, ground, reset and SWD. Compare the [pin list](../hardware/libraries/stm32g030c8t6_pinout_verified.json) with `U_MCU` on [PCB-A](../hardware/TorusCore_A4_Base/TorusCore_A4_Base.kicad_pcb) after each hardware change. ST DS12991 Rev 6 shows the package in figure 6 and table 12.

| Pin | LQFP-48 name | PCB net | Pin | LQFP-48 name | PCB net |
| ---: | :--- | :--- | ---: | :--- | :--- |
| 1 | `PC13` | `LED_HEARTBEAT` | 25 | `PB13` | `FLT_SLOT_N` |
| 2 | `PC14-OSC32_IN` | `FAN0_TACH` | 26 | `PB14` | `SENSE0_12V2X6` |
| 3 | `PC15-OSC32_OUT` | `LED_BRIDGE` | 27 | `PB15` | `SENSE1_12V2X6` |
| 4 | `VBAT` | `+3V3_STBY` | 28 | `PA8` | `EFUSE_A_EN` |
| 5 | `VREF+` | `+3V3_STBY` | 29 | `PA9` | `FAN0_PWM` |
| 6 | `VDD/VDDA` | `+3V3_STBY` | 30 | `PC6` | `J_BRIDGE_A_PRSNT_N` |
| 7 | `VSS/VSSA` | `GND` | 31 | `PC7` | `EFUSE_B_EN` |
| 8 | `PF0-OSC_IN` | `LED_FAULT` | 32 | `PA10` | `J_BRIDGE_B_PRSNT_N` |
| 9 | `PF1-OSC_OUT` | `FAN1_TACH` | 33 | `PA11` | `SW_PERST_N_DRV` |
| 10 | `NRST` | `MCU_NRST` | 34 | `PA12` | `MUX_SEL0` |
| 11 | `PA0` | `IMON_A_ADC` | 35 | `PA13` | `SWDIO` |
| 12 | `PA1` | `IMON_B_ADC` | 36 | `PA14-BOOT0` | `SWCLK` |
| 13 | `PA2` | `MCU_UART2_TX` | 37 | `PA15` | `MUX_SEL1` |
| 14 | `PA3` | `MCU_UART2_RX` | 38 | `PD0` | `MCU_SOM_RST_0` |
| 15 | `PA4` | `PG_5V0_M0` | 39 | `PD1` | `MCU_SOM_RST_1` |
| 16 | `PA5` | `PG_5V0_M1` | 40 | `PD2` | `MCU_SOM_RST_2` |
| 17 | `PA6` | `PG_5V0_M2` | 41 | `PD3` | `MCU_SOM_RST_3` |
| 18 | `PA7` | `PG_5V0_M3` | 42 | `PB3` | `SOM_BOOT_MODE4_0` |
| 19 | `PB0` | `TEMP_BOARD_ADC` | 43 | `PB4` | `SOM_BOOT_MODE4_1` |
| 20 | `PB1` | `PG_3V3_A` | 44 | `PB5` | `SOM_BOOT_MODE4_2` |
| 21 | `PB2` | `PG_3V3_B` | 45 | `PB6` | `SOM_BOOT_MODE4_3` |
| 22 | `PB10` | `PG_SW_0V95` | 46 | `PB7` | `FAN1_PWM` |
| 23 | `PB11` | `PG_EFUSE_A` | 47 | `PB8` | `I2C1_SCL` |
| 24 | `PB12` | `PG_EFUSE_B` | 48 | `PB9` | `I2C1_SDA` |

Use the internal oscillator so the oscillator pins remain available as GPIO. Drive PC13 and PC15 through the fitted MOSFETs. Keep SWD available. Use open-drain outputs for the SOM boot straps and reset requests. Each MCU reset request feeds separate SOM and M.2 buffers. Do not pull SOM straps up to the standby supply.

- **Program the controller through `J_SWD` before the 12 V cable is connected for the first time.** An empty controller starts the boot loader of ST, which drives PA9 and PA10. For this reason the two eFuse enables are on PA8 and PC7 since 2026-12-31. Both eFuses then stay off, but no protection works.
- Run I2C1 at 100 kHz.
- Keep PA2 as an input while the selected module has no power.
- Without PCB-B, enable the internal pull-downs on PA6, PA7 and PB2. These power-good signals come from PCB-B.

## 2. Cable limits and startup

The table uses **SENSE0, SENSE1** order (PB14, PB15). Sample both bits in one GPIOB input register read. Each has a 10 kOhm pull-up to `+3V3_STBY`. A grounded input reads 0. Check the physical contact order against the connector drawing before applying load.

| SENSE0 | SENSE1 | PB14, PB15 | Initial limit | Sustained limit after software configuration | Card policy |
| :--- | :--- | :--- | ---: | ---: | :--- |
| Open | Open | 1, 1 | 0 W | 0 W | Inhibit |
| Shorted to SENSE1 | Shorted to SENSE0 | 1, 1 | 100 W | 150 W | Inhibit |
| Ground | Open | 0, 1 | 150 W | 300 W | Eligible |
| Open | Ground | 1, 0 | 225 W | 450 W | Eligible |
| Ground | Ground | 0, 0 | 375 W | 600 W | Eligible |

The limits follow [Intel, document 613768, table 3-6, p. 27](https://cdrdv2-public.intel.com/613768/613768_2.11.pdf#page=27). With both inputs pulled high, the controller cannot distinguish the two inhibit cases. Neither may enable either eFuse. The project requires at least a 300 W cable and retains its own 300 W ceiling even with a larger cable.

Eligibility alone does not permit full load. Use the lower of the card limit and the applicable connector limit, including both branches and the fans. The [power model](simulations/power-integrity.md) predicts about 20.6 A at 12 V, or 247 W, at full load. This exceeds both the 150 W and 225 W initial limits. Until the host configuration handshake and startup load envelope are verified, keep any stage that could exceed the initial limit disabled. A timer or a power-good signal cannot authorize the higher limit.

1. **Standby.** Drive both enables low, assert switch and SOM resets, and request full fan speed. Reject unstable or ineligible cable readings. Latch a fault if the code changes while running.
2. **Switch.** Require `FLT_SLOT_N` high and `PG_SW_0V95` high. The former reports a fault when low. There is no separate 1.8 V power-good input. Verify the 1.8 V ramp during bring-up. Hold switch reset for at least 100 ms after rails stabilize. The host can keep reset asserted through the wired reset circuit after PA11 releases it.
3. **Branch A.** Check the power budget before enabling A. Wait for `PG_EFUSE_A`, `PG_5V0_M0`, `PG_5V0_M1` and `PG_3V3_A`. Allow fan spin-up with a bounded timeout. Require valid pulses on **both** tachometers in fan mode before releasing the SOMs. Hold reset for at least 100 ms after power is good: each request also drives the `PERST#` of one M.2 socket.
4. **Branch B.** Require the full power budget, stable A power and verified cooling. Wait at least 50 ms from enabling A before enabling B. Require `PG_EFUSE_B`, `PG_5V0_M2`, `PG_5V0_M3` and `PG_3V3_B` before releasing M2 and M3 after the same reset delay. Leave B off for standalone PCB-A tests.
5. **Run.** Monitor both current inputs, board temperature, exhaust temperature (`U_TEMP_EXH`, I2C1 address `0x48`), SOM temperatures, bridge presence, rail status and cable state. Apply a timeout to each wait. Validate startup and fault timeouts on hardware before release.

## 3. Cooling interlock

PA9 and PB7 drive separate inverting BSS138 stages at 25 kHz. A low gate releases the header PWM line and requests full speed from a powered fan. Measure fan 0 on PC14 and fan 1 on PF1. Verify the pin functions, PWM frequency, polarity and tachometer pulse rates on the bench. In fan mode keep at least 35% duty at the header with the quiet kit and 26% with the hot kit and request full speed above 72 C at the thermal test point. Stop the load before the 80 C limit, with margin for measurement error and shutdown delay.

Both fans share `+12V_AUX_A` through `U_EFUSE_FAN`. Tripping the fan eFuse cuts B through the interlock but can leave A on. A single stalled fan leaves the shared supply high. A blocked grille can leave both tachometers active. Enforce [memory limits](simulations/thermal.md#check-the-memory-before-choosing-a-fan-speed) even with valid tachometers. During MCU reset the gate pull-downs request full speed, but the 47 kOhm enable pull-downs turn both main eFuses off. **A PWM command cannot keep an unpowered fan running.**

- In fan mode, inhibit B until both tachometers are valid. On loss of A power, either tachometer, or required cooling telemetry, disable B immediately, assert resets, shut down A and latch the fault. Apply the same shutdown on a cable fault, rail failure or thermal trip. Do not restart automatically.
- If the system uses external airflow, require independent proof of adequate airflow and a shutdown path on loss of flow. Missing tachometer pulses must never select this mode automatically.
- Two hardware paths work without the controller. Without `+12V_FAN`, `Q_ILK1` and `Q_ILK2` hold the enable of B low. When the exhaust sensor `U_TEMP_EXH` reaches 80 C, its open-drain output holds the enable of A low. The fans then lose their supply, so B turns off too. A 1 kOhm resistor between each MCU output and its eFuse lets these paths win.
- The sensor releases A again at 75 C. The firmware must latch the fault and drive both enables low, otherwise the card restarts by itself. Do not change the default limits and polarity of the sensor to less safe values.
- Enable the independent watchdog of the STM32. A reset leaves both enables low through the 47 kOhm resistors.
- Verify by fault injection before release: loss of A, a tripped fan eFuse, each stalled fan, MCU reset and a frozen control loop. Record both enables, fan voltage, tachometers, rail decay and peak temperature.

### Module telemetry

`U_I2C_MUX_SOM_A` (`0x71`, channel 0 = M0, channel 1 = M1) and `U_I2C_MUX_SOM_B` (`0x72`, channel 0 = M3, channel 1 = M2) connect I2C0 of the modules to I2C1. The SFP+ switch stays at `0x70`. The three switches answer only while the 3.3 V supply of their board is on. All channels are off after power-up. Open one channel at a time, only while the module has power, and close it before the module loses power. The controller is the bus master, the software on the module must answer as a target at address `0x64`, with the [records of the firmware page](../firmware/README.md#data-between-the-modules-and-the-controller). A module that holds the bus low blocks I2C1 while its channel is open: use a timeout and a bus clear.

### SFP+ control

`U_EXP_SFP` (`PCA9535PW`, I2C1 address `0x21`) reads the cages and drives their control pins.

| Pins | Signal | Rule |
| :--- | :--- | :--- |
| P00 to P05 | Port 0: `TX_FLT`, `TX_DIS`, `MOD_ABS`, `RX_LOS`, `RS0`, `RS1` | Drive `TX_DIS` low to switch a laser on |
| P10 to P15 | The same signals of port 1 | `RS0` and `RS1` high for 10 Gb/s |
| P06, P07 | `MUX_SFP0_SEL`, `MUX_SFP1_SEL` | Low = M.2 socket, high = SFP+ |
| P16, P17 | Not used | Set as outputs, low |

Keep `MUX_SFP0_SEL`, `MUX_SFP1_SEL`, `TX_DIS`, `RS0` and `RS1` low while `+3V3_A` is off, and clear them when branch A trips. A high level would feed current into chips without a supply. The [retimer](sfp1_retimer.md) of port 1 gives no status to the controller.

## 4. Recovery mux

| `MUX_SEL[1:0]` | Selected SOM | `BOOT_MODE4` (`N33`) | `SYS_RSTN` (`L34`) | Purpose |
| :---: | :---: | :---: | :---: | :--- |
| `00` | `M0` (`PCB-A`) | Pulse LOW across reset | Pulse LOW `20 ms` | USB-C recovery flash |
| `01` | `M1` (`PCB-A`) | Pulse LOW across reset | Pulse LOW `20 ms` | USB-C recovery flash |
| `10` | `M2` (`PCB-B`) | Pulse LOW across reset | Pulse LOW `20 ms` | USB-C recovery flash |
| `11` | `M3` (`PCB-B`) | Pulse LOW across reset | Pulse LOW `20 ms` | USB-C recovery flash |

The USB-C port carries only the USB 2.0 recovery connection. UART0 of the modules reaches the controller only.
