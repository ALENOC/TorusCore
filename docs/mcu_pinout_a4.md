<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# TorusCore-A4 Rev. 1.3.1: `STM32G030C8T6` (`LQFP-48`) Control & Pinout Spec

- **MCU:** STMicroelectronics **`STM32G030C8T6`** (`LQFP-48`, `7.0 x 7.0 mm`, ARM Cortex-M0+, 64 KB Flash, 8 KB RAM, **`41` usable GPIOs** keeping dedicated `SWDIO`/`SWCLK`/`NRST`).
- **Primary Datasheet:** ST **`DS12991`** (STM32G030x6/x8). Pin numbers marked `[VERIFY DS12991 Table 13]` must be read from the official PDF before KiCad footprint/symbol freeze; verified pin numbers are cited explicitly.
- **Supply Domain:** **`3.3V_STBY`** (from PCIe slot `+3V3_AUX` / regulated `+12V_SLOT`), strictly outside the PCIe/AXLink data path.

---

## 1. Functional GPIO Allocation Matrix (`39 / 41` Used, `2` Spares)

| Signal Group | Count | Direction / Type | Assigned Pins / Notes | LQFP-48 Pin # |
| :--- | :---: | :--- | :--- | :--- |
| **`PC13` Constraint** | 1 | Input / Low-I LED (`<= 3 mA`) | `LED_HEARTBEAT` via high-Z MOSFET gate (or `SENSE_SPARE`) | **Pin 1** (`PC13`, verified) |
| **Reset** | 1 | Active-low input | `NRST` (10 kOhm PU + 100 nF + test pad) | **Pin 10** (`NRST`, verified) |
| **`IMON_A`, `IMON_B`** | 2 | Analog `ADC_IN0`, `ADC_IN1` | From `TPS259850RQPR` `IMON` outputs (`PCB-A`, `PCB-B`) | **Pins 11, 12** (`PA0, PA1`, verified) |
| **`TEMP_BOARD_ADC`** | 1 | Analog `ADC_IN8` | Local NTC divider near `PoL_M0..M3` / exhaust | **Pin 13** (`PB0`, verified) |
| **SWD Debug** | 2 | Dedicated debug | `SWDIO` (`PA13`), `SWCLK` (`PA14-BOOT0`, keep 10 kOhm PD for normal boot) | **Pins 35, 36** (`PA13, PA14`, verified) |
| **`12V-2x6` `SENSE0/1`** | 2 | Input (P1 safety) | Pulled up `10 kOhm` to `3.3V_STBY`; read BEFORE enabling eFuses | `[VERIFY DS12991 Table 13]` |
| **eFuse Control (`EFUSE_A/B_EN`, `PG_A/B/SLOT`)** | 5 | 2x OD/Out + 3x Input | `TPS259850` `EN`/`PG` (`PCB-A`, `PCB-B`) + `TPS259621` `PG` | `[VERIFY DS12991 Table 13]` |
| **Power `PGOOD` (`5V0_M0..M3`, `3V3_A/B`, `SW_PG`)** | 7 | Input (10 kOhm PU) | 4x `MP8796` `PG`, 2x `TPS566238` `PG`, 1x `PI7C9X3G808GP` VRM `PG` | `[VERIFY DS12991 Table 13]` |
| **`SOM_SYS_RSTN[0..3]`** | 4 | Open-drain output | Drives A256S `L34` (`SYS_RSTN`, `VDDIO_1V8` `P28` ref only!) | `[VERIFY DS12991 Table 13]` |
| **`SOM_BOOT_MODE4[0..3]`** | 4 | Open-drain output | Drives A256S `N33` (`BOOT_MODE4`, low at reset = USB/UART recovery) | `[VERIFY DS12991 Table 13]` |
| **`SW_PERST_N`** | 1 | Open-drain output | Holds `PI7C9X3G808GP` `PERST_L` low `>= 100 ms` after `SW_PG` + `CLK` | `[VERIFY DS12991 Table 13]` |
| **USB 2.0 + UART 4:1 Mux `SEL[1:0]`** | 2 | Push-pull output | Shared select selects the same SOM (`M0..M3`) on both USB-C and UART0 muxes | `[VERIFY DS12991 Table 13]` |
| **`J_BRIDGE_A/B_PRSNT_N`** | 2 | Input (10 kOhm PU) | Detects `TorusLoop-A4` (1 card) vs `TorusBridge-A8` (2 cards) | `[VERIFY DS12991 Table 13]` |
| **`I2C1` (Shared Mgmt Bus)** | 2 | Open-drain I2C | `PI7C9X3G808GP` (`5.1 kOhm` PU) + SOMs via `VDDIO_G3` (`P27`) isolator/level-shifter | `[VERIFY DS12991 Table 13]` |
| **Fan `PWM` + `TACH`** | 2 | 1x Out + 1x Input | **100% fail-safe:** external `10 kOhm` pull-up on PWM net forces full speed if MCU resets/faults | `[VERIFY DS12991 Table 13]` |
| **MCU Debug UART (`TX/RX`)** | 2 | `USART` | Exposed on internal 3-pin debug header + status console | `[VERIFY DS12991 Table 13]` |
| **Status LEDs (`FAULT`, `BRIDGE`)** | 2 | Push-pull output | Red fault / Green 8-node bridge active (plus `LED_HEARTBEAT` on `PC13`) | `[VERIFY DS12991 Table 13]` |
| **Spare GPIOs** | 2 | Reserved | Test points for lab bring-up | `[VERIFY DS12991 Table 13]` |

*(Exact accounting: `1 (PC13) + 2 (IMON) + 1 (TEMP) + 2 (SENSE) + 5 (eFuse) + 7 (PGOOD) + 4 (RST) + 4 (BOOT) + 1 (SW_PERST) + 2 (MUX_SEL) + 2 (PRSNT) + 2 (I2C1) + 2 (FAN) + 2 (UART) + 2 (LEDs) = 39` used + `2` spares = **`41` usable GPIOs**, excluding dedicated `NRST`, `SWDIO`, `SWCLK`.)*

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
