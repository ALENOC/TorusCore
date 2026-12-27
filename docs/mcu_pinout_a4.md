<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# TorusCore-A4 Rev. 1.4: `STM32G030C8T6` (`LQFP-48`) Control & Pinout Spec

- **MCU:** STMicroelectronics **`STM32G030C8T6`** (`LQFP-48`, `7.0 x 7.0 mm`, ARM Cortex-M0+, 64 KB Flash, 8 KB RAM, **`41` usable GPIOs** keeping dedicated `SWDIO`/`SWCLK`/`NRST`).
- **Primary Datasheet:** ST **`DS12991 Rev 6`** (Figure 6 p. 30, Table 12 pp. 31-34). **ALL 48 LQFP-48 pins verified (`F-10` CLOSED)**; machine-readable source: `hardware/libraries/stm32g030c8t6_pinout_verified.json`.
- **Supply Domain:** **`+3V3_STBY`** (from PCIe slot `+3V3_AUX` / regulated `+12V_SLOT`), strictly outside the PCIe/AXLink data path.

---

## 1. Functional GPIO Allocation Matrix (`39 / 41` Used, `2` Spares, Verified `DS12991 Rev 6`)

| Signal Group | Count | Direction / Type | Assigned Pins / Notes | LQFP-48 Pin # (Verified) |
| :--- | :---: | :--- | :--- | :--- |
| **`PC13` Constraint** | 1 | Output -> N-MOSFET gate (`<= 3 mA`) | `LED_HEARTBEAT` via `Q_LED_HB` (`2N7002`) | **Pin 1** (`PC13`) |
| **Fan `TACH`** | 1 | Input | `FAN_TACH` | **Pin 2** (`PC14`) |
| **Status LEDs (`BRIDGE`, `FAULT`)** | 2 | Push-pull output | `LED_BRIDGE` (`PC15`), `LED_FAULT` (`PF0`) | **Pins 3, 8** (`PC15`, `PF0`) |
| **Power / GND** | 4 | Supply | `VBAT=4`, `VREF+=5`, `VDD/VDDA=6`, `VSS/VSSA=7` | **Pins 4-7** |
| **Spare GPIO 0** | 1 | Reserved | `SPARE_GPIO0` | **Pin 9** (`PF1`) |
| **Reset** | 1 | Active-low input | `MCU_NRST` (10 kOhm PU + 100 nF) | **Pin 10** (`NRST`) |
| **`IMON_A`, `IMON_B`** | 2 | Analog `ADC_IN0`, `ADC_IN1` | From `TPS259850RQPR` `IMON` outputs | **Pins 11, 12** (`PA0, PA1`) |
| **MCU Debug UART (`TX/RX`)** | 2 | `USART2` | `MCU_UART2_TX/RX` -> `SN74CB3Q3253` mux | **Pins 13, 14** (`PA2, PA3`) |
| **Power `PGOOD` (`5V0_M0..M3`)** | 4 | Input (10 kOhm PU) | 4x `TPS548B28RWWR` `PGOOD` | **Pins 15-18** (`PA4..PA7`) |
| **`TEMP_BOARD_ADC`** | 1 | Analog `ADC_IN8` | Local 10 kOhm NTC divider | **Pin 19** (`PB0`) |
| **Power `PGOOD` (`3V3_A/B`, `SW_0V95`)** | 3 | Input (10 kOhm PU) | `TPS566238PRQF` `PG` outputs | **Pins 20-22** (`PB1, PB2, PB10`) |
| **eFuse `PGOOD` (`A/B/SLOT`)** | 3 | Input | `TPS259850` `PG` + `TPS259621` `FLT` | **Pins 23-25** (`PB11..PB13`) |
| **`12V-2x6` `SENSE0/1`** | 2 | Input (P1 safety) | Pulled up `10 kOhm` to `+3V3_STBY`; read BEFORE enabling eFuses | **Pins 26, 27** (`PB14, PB15`) |
| **Fan `PWM`** | 1 | Out (`10 kOhm` fail-safe PU) | Forces 100% fan speed if MCU resets | **Pin 28** (`PA8`) |
| **eFuse Enable (`A/B`)** | 2 | Output | `EFUSE_A_EN` (`PA9`), `EFUSE_B_EN` (`PA10`) | **Pins 29, 32** (`PA9, PA10`) |
| **`J_BRIDGE_A/B_PRSNT_N`** | 2 | Input | Detects `TorusLoop-A4` vs `TorusBridge-A8` | **Pins 30, 31** (`PC6, PC7`) |
| **`SW_PERST_N_DRV`** | 1 | Out -> `Q_PERST` (`2N7002`) | Open-drain to `1.8 V` `PI7C9X3G808GP` `PERST_L` (`D-19`) | **Pin 33** (`PA11`) |
| **USB 2.0 + UART 4:1 Mux `SEL[1:0]`** | 2 | Push-pull output | Shared select for `M0..M3` | **Pins 34, 37** (`PA12, PA15`) |
| **SWD Debug** | 2 | Dedicated debug | `SWDIO` (`PA13`), `SWCLK` (`PA14-BOOT0`, 10k PD) | **Pins 35, 36** (`PA13, PA14`) |
| **`SOM_SYS_RSTN[0..3]`** | 4 | Open-drain output | Drives A256S `L34` (`VDDIO_1V8` `P28` ref only!) | **Pins 38-41** (`PD0..PD3`) |
| **`SOM_BOOT_MODE4[0..3]`** | 4 | Open-drain output | Drives A256S `N33` (`VDDIO_1V8` `P28` ref only!) | **Pins 42-45** (`PB3..PB6`) |
| **Spare GPIO 1** | 1 | Reserved | `SPARE_GPIO1` | **Pin 46** (`PB7`) |
| **`I2C1` (Shared Mgmt Bus)** | 2 | Open-drain I2C | `PCA9306` (`1.8 V` switch) + `TCA9543A` + `TCA9535` (dual SFP+) + `J_MGMT_INT` | **Pins 47, 48** (`PB8, PB9`) |

*(Exact accounting: `39` used + `2` spares = **`41` usable GPIOs**, excluding dedicated `NRST`, `SWDIO`, `SWCLK`, and `4` supply/ground pins. Note: `DS12991` p. 34 Note 3 bonds `PA0/PA1/PA2` to `NRST` ONLY on SO8N, NOT on LQFP-48.)*

---

## 2. Power-Up & P1 Safety State Machine

```text
[S0: STBY] (3.3V_STBY ON, EFUSE_A/B=OFF, SW_PERST_N=LOW, FAN=100%)
   |
   +--> Read 12V-2x6 (SENSE0, SENSE1) [10 kOhm PU to 3.3V_STBY]:
   |      (1,1) = No cable / <150W -> STAY IN S0, LED_FAULT=BLINK (P1 INHIBIT!)
   |      (0,1) = 150W cable       -> STAY IN S0, LED_FAULT=BLINK (P1 INHIBIT!)
   |      (1,0) = 300W cable       -> PROCEED
   |      (0,0) = 450W/600W cable  -> PROCEED
   v
[S1: SWITCH_UP]
   - Verify +12V_SLOT TPS259621 PG == HIGH
   - Verify PI7C9X3G808GP 0.95 V & 1.8 V VRMs monotonic PG == HIGH
   - Release SW_PERST_N after >= 100 ms (T_PVPERL) + host PERST# released
   v
[S2: EFUSE_A_ON]
   - Assert EFUSE_A_EN = HIGH (TPS259850RQPR soft-start >= 10 ms)
   - Wait 50 ms stagger; check PG_A == HIGH & 5V0_M0/M1/3V3_A PG == HIGH
   - Hold SOM_SYS_RSTN[0..1] LOW 20 ms -> release (open-drain)
   v
[S3: EFUSE_B_ON]
   - Assert EFUSE_B_EN = HIGH (soft-start >= 10 ms)
   - Check PG_B == HIGH & 5V0_M2/M3/3V3_B PG == HIGH
   - Hold SOM_SYS_RSTN[2..3] LOW 20 ms -> release (open-drain)
   v
[S4: RUN / MONITOR]
   - Poll IMON_A/B ADC, TEMP_BOARD_ADC, SOM I2C1 thermals, J_BRIDGE PRSNT_N
   - Adjust FAN PWM closed-loop (floor 35%, 100% if T_TTP > 72 C or any fault)
   - Any eFuse fault / over-temp > 85 C -> latch fault LED, log over UART, fan 100%
```

---

## 3. Recovery Mux Truth Table (`M0..M3`)

| `MUX_SEL[1:0]` | Selected SOM | `BOOT_MODE4` (`N33`) | `SYS_RSTN` (`L34`) | Purpose |
| :---: | :---: | :---: | :---: | :--- |
| `00` | `M0` (`PCB-A`) | Pulse LOW across reset | Pulse LOW `20 ms` | USB-C / UART0 recovery flash |
| `01` | `M1` (`PCB-A`) | Pulse LOW across reset | Pulse LOW `20 ms` | USB-C / UART0 recovery flash |
| `10` | `M2` (`PCB-B`) | Pulse LOW across reset | Pulse LOW `20 ms` | USB-C / UART0 recovery flash |
| `11` | `M3` (`PCB-B`) | Pulse LOW across reset | Pulse LOW `20 ms` | USB-C / UART0 recovery flash |
