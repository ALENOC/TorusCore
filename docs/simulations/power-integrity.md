<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](../../README.md) / [Simulations](README.md) / Power supply

# Power supply

Current through copper loses a little voltage on the way to each chip. This test computes the loss on every supply rail of the routed boards at full load.

## Voltage drop

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/dc-drop-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/dc-drop-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/dc-drop-dark.svg">
  <img src="../assets/charts/dc-drop-light.svg" width="100%" alt="The ten supply rails with the largest voltage drop in percent">
</picture>
</p>

The largest drop is 2.37%, on the 3.3 V rail of PCB-A. It includes the [retimer](../sfp1_retimer.md) with 0.3 A and the 100 MHz oscillator with 0.1 A. The project limit is 5%.

| Rail | Board | Load | Drop |
| :--- | :---: | ---: | ---: |
| `+12V_AUX_A` | A | 11.0&nbsp;A | 178.8&nbsp;mV |
| `+12V_AUX_B` | B | 9.6&nbsp;A | 134.5&nbsp;mV |
| `+3V3_A` | A | 3.4&nbsp;A | 78.3&nbsp;mV |
| `+12V_AUX_B` | A | 9.6&nbsp;A | 30.1&nbsp;mV |
| `+5V0_M3` | B | 10.0&nbsp;A | 26.6&nbsp;mV |
| `+5V0_M1` | A | 10.0&nbsp;A | 19.4&nbsp;mV |
| `+0V95_SW` | A | 2.6&nbsp;A | 12.6&nbsp;mV |

No via carries more than its estimated capacity for a 10 °C rise.

The 12 V rails lose more than in revision 1.6, because the 12 V layer now passes between groups of vias near the bridge contacts. In a few gaps of less than 1 mm the current density is high, up to about 1,210 A/mm² on `+12V_AUX_A`. The copper around these gaps is wide and carries the heat away ([estimate](#current-density-in-narrow-gaps)).

## Power balance

| | PCB-A | PCB-B |
| :--- | ---: | ---: |
| Power in | 251.4&nbsp;W | 115.1&nbsp;W |
| Power to the loads | 241.1&nbsp;W | 106.5&nbsp;W |
| Lost on the board | 10.2&nbsp;W | 8.6&nbsp;W |

PCB-A also feeds PCB-B, so the input of PCB-A is the total of the card. It includes 50 W for each module. The 12 V cable connector carries 20.6 A.

## Current density in narrow gaps

At 1,210 A/mm² a copper neck of 1 mm between two wide areas becomes about 10 °C warmer than its ends. A neck of 0.5 mm becomes about 3 °C warmer. The formula is J² ρ L² / 8k with warm copper and without any help from the board material. The gaps in this layout are shorter than 1 mm, so they are accepted.

## Loss of cooling

Each single fault has at least one way to turn the modules off:

| Fault | What stops the modules |
| :--- | :--- |
| One fan stops | Its tachometer, then the controller |
| Fan supply fails | Hardware turns branch B off. Both tachometers, then the controller, turn A off |
| Grille blocked, fans turn | Module temperatures over I2C, then the controller. The exhaust sensor turns A off at 80 °C in hardware |
| Temperature data missing or old | Exhaust and board: the controller stops the card. Modules: full fan speed, and above 150 W the controller stops the card |
| Controller frozen | Watchdog reset. The enable resistors then turn both branches off |

Two faults together, for example a frozen controller without a working watchdog and a stopped fan, are not covered. The [cooling guard](../../firmware/cooling_guard.h) is the last check of the [firmware](../../firmware/README.md). Its tests simulate each line of this table. The card must not run without it.

On the first boards test each line of the table. Record both eFuse enables, the fan supply, the resets and the memory temperature. The shutdown must come before the hottest part reaches its limit.

## Input protection

When one eFuse opens at 84 A, the energy in the cable raises the 12 V input. The older estimate was 17.3 V at the input with both branches off. A branch that is off does not see this voltage. The converters matter only on the branch that stays on, and there their own capacitors share the energy.

| Branch that stays on | Highest voltage at its converters | Operating limit |
| :--- | ---: | ---: |
| A | 15.1 V | 16 V |
| B | 15.0 V | 16 V |

This is the worst of 16 cases: 0.15 and 0.8 µH of cable, 42 and 84 A, two capacitor and clamp corners, supply 12.6 V. [Data](data/input_transient.csv), script `docs/calc/input_transient.py`. Since 2026-12-31 both main eFuses also have 100 nF at the input. Branch B has 2.2 µF and a Schottky diode at its output, for the moment when it opens under a short circuit. Branch A has no cable behind it and uses a 10 µF capacitor 7 mm away (`D-58`). [TPS548B28, p. 5](https://www.ti.com/lit/ds/symlink/tps548b28.pdf#page=5) gives 16 V as operating limit and 18 V as absolute limit. Fast ringing is not in the model: measure it on the first boards.

## 5 V converters

TI asks for a 1 µF capacitor directly at two pins of each converter, VIN pin 21 and VIN pin 10. Both are now on all four converters, 0.2 to 1.8 mm from the pins (`D-49`, `D-58`). The first layout had only a 22 µF capacitor 2.9 mm away. Check the ringing of the switch node on the first boards.

The output capacitors of each module add up to about 1.8 mF. TI allows so much only if the control loop is measured. **Measure the phase margin of all four converters with the modules fitted: at least 50 degrees.** The empty places `C_FF_M0` to `C_FF_M3` can correct the loop.

The output voltage is 4.83 to 5.16 V in the worst case, with resistors of 1%.

## Load steps on the 5 V supply

When a module starts a heavy calculation, its current rises within microseconds. The capacitors beside the module must supply this current until the converter reacts. The project allows a change of 50 mV for one step. Axera publishes 5.0 V and at least 15 A for this supply, but no tolerance.

The calculation uses the parts that are fitted for each module: five bulk capacitors of 330 µF and 9 mOhm ([Panasonic `6TPF330M9L`](https://jlcpcb.com/partdetail/C403808), `D-62`), four ceramic capacitors of 47 µF and sixteen of 2.2 µF. It compares them with four of the same type, and with four of 6 mOhm, the choice before. Old means twice the resistance and 20% less capacitance. KEMET allows this after its endurance test ([T52X/T530 data sheet, p. 5](https://yageogroup.com/download/datasheet/T521B336M020ATE070#page=5)). Panasonic also allows 20% less capacitance and gives no value for the resistance.

| Bulk capacitors | Step of 10 A | Step of 15 A | Voltage at the module |
| :--- | ---: | ---: | ---: |
| Five of 9 mOhm, new | 33 mV | 50 mV | 4.78 to 5.21 V |
| **Five of 9 mOhm, old** | **49 mV** | 73 mV | 4.75 to 5.24 V |
| Four of 9 mOhm, old | 58 mV | 87 mV | 4.74 to 5.25 V |
| Four of 6 mOhm, old | 47 mV | 71 mV | 4.76 to 5.23 V |

Each value is the worst of six cases: three speeds of the converter loop (30, 50 and 80 kHz) and two rise times of the load (1 and 5 µs). A module takes 10 A at its full continuous power. 15 A is the peak that the supply must deliver.

- **Five capacitors are needed.** With them a step of 10 A stays under 50 mV for the whole life. With four of the same type this is true only for new parts. The highest resistance that still passes is about 9.2 mOhm.
- **The margin is small.** The value is 48.9 mV with ideal connections. With the copper between each capacitor and its vias, measured on the board files, it is 49.6 mV at most. The calculation uses the highest resistance that the data sheets allow, also for the contacts. Typical parts are better. Measure this on the first boards.
- **A step of 15 A can be over 50 mV** when the converter loop is slow or the capacitors are old. The voltage then stays within 5% of 5 V.
- **The impedance limit of 3.33 mOhm is not met at every frequency (`F-25`).** Without the converter, the value at the socket is 1.9 mOhm at 0.2 MHz, 3.3 mOhm at 0.8 MHz and 8.9 mOhm near 3 MHz. With old capacitors it is 3.6 mOhm below 0.5 MHz. The first plan had more ceramic capacitors, but it also reaches 5.0 mOhm. The capacitors inside the module can cover this range, but Axera does not publish them. Ask Axera (`AX-6`) and measure at the test pads `TP_M0_PDN1` to `TP_M3_PDN1` on the first boards.

Data: [load steps](data/pdn_5v.csv), [impedance](data/pdn_5v_impedance.csv), script `docs/calc/pdn_5v.py`. The values of the ceramic capacitors at 5 V and the inductances are estimates. `[MODEL][TO-VERIFY]`

## What the test leaves out

- The voltage drop test is a DC calculation. Fast load steps have their own section above.
- The copper is at room temperature. Warm copper has more resistance.
- Converter efficiencies are data sheet or estimated values.

## Repeat it

```bash
kisi power hardware/TorusCore_A4_Base/TorusCore_A4_Base.kicad_pcb
kisi power hardware/TorusCore_A4_Mezz/TorusCore_A4_Mezz.kicad_pcb
python3 docs/calc/pdn_5v.py > docs/simulations/data/pdn_5v.csv                         # needs numpy
python3 docs/calc/pdn_5v.py --impedance > docs/simulations/data/pdn_5v_impedance.csv
```

Data: [dc_drop.csv](data/dc_drop.csv), [pdn_5v.csv](data/pdn_5v.csv), [pdn_5v_impedance.csv](data/pdn_5v_impedance.csv).

---

Previous: [Fast signals](signal-integrity.md) · Next: [Board and assembly checks](board-checks.md)
