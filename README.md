<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# TorusCore (`TorusCore-A4` / `TorusCore-A8`)

Modular PCIe FHFL Dual-Slot AI accelerator carrier built around **Axera A256S (AX8860P SOM)** modules, a **zero-NDA Diodes `PI7C9X3G808GPCHFCEX`** PCIe 3.1 Gen 3 switch (`DS43471`), and a **lowest-cost unified 8-layer PCB stack-up** (`JLC08161H-3313` class) shared by both `PCB-A` and `PCB-B`.

## Architecture at a Glance

| Configuration | Modules | RAM (LPDDR5X) | Peak Bandwidth | Compute (FP4) | Inter-Node Fabric |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`TorusCore-A4` (1 card)** | 4x A256S (2+2 sandwich) | 128 / 256 / 512 GB | 1.092 GB/s | 1.024 TOPS | AXLink 1.0 Ring (32 GT/s, 128 Gbps/link) |
| **`TorusCore-A8` (2 cards)** | 8x A256S | 256 / 512 GB / **1 TB** | **2.184 GB/s** | **2.048 TOPS** | 8-node AXLink Ring via `TorusBridge-A8` (MCIO 4i) |

- **Universal motherboard compatibility (zero NDA, low cost):** onboard Diodes Inc. `PI7C9X3G808GPCHFCEX` (`x4` up + `4x x1` down, `196-HFCBGA 15 x 15 mm`, `2.9 W` typ, public datasheet `DS43471`, ~$50-$55 in stock) works on both legacy non-bifurcated PCIe 3.0 x4 motherboards (e.g., Gigabyte Z370P D3) and modern PCIe Gen 4/5 servers. **Zero inference penalty** on AXLink 32 GT/s (`< 0.2%` decode / `< 1.5%` prefill in `PP=2` fallback).
- **Zero active muxes at 32 GT/s:** direct `MCIO 4i` top-edge bridge ports (`J_BRIDGE_A` on `PCB-A`, `J_BRIDGE_B` on `PCB-B`) keep every AXLink channel at `<= 2` MCIO mates and `<= 60 mm` total PCB trace.
- **Minimized bare-PCB cost:** unified **8-layer `JLC08161H-3313`** stack-up (`1 oz` outer / `0.5 oz` inner, **FREE POFV VIPPO Type VII**, ENIG + `30 deg` bevel rev-1, **100% zero-backdrill target** via planar `L6` `PHY1`, southern `L8 1 oz` `+12V_AUX` busbar; Tier A `S1000-2M` **Rev-1 proto-only** / Tier B `FR408HR`/`TU-872SLK` **prod. mandatory w/ W/S retune**).
- **Dual optical `SFP+` (`10GbE 10GBASE-R`) + ALL `4x M.2 2230 NVMe` preserved (`D-21`):** `1x2` ganged RA `SFP+` cage (`J_SFP01`) in Slot 1 shares `M0/M1 PHY3` with `J_M2_0/1` via `2x TI TMUXHS4212RKS` muxes, while `J_M2_2/3` stay dedicated on `PCB-B` (zero impact on AXLink 32 GT/s).
- **Locked carrier electronics BOM (`~$340.57/card` Tier A incl. bare 8L PCBs, Rev. 1.4):** see [docs/bom_carrier_a4.md](docs/bom_carrier_a4.md) and [hardware/bom_toruscore_a4_rev1_4.csv](hardware/bom_toruscore_a4_rev1_4.csv) (`STM32G030C8T6`, `AK7HAF1 + 2x PI6CB33802ZLIEX`, 6x Amphenol `G97R21312HR` RA MCIO 4i, `TPS548B28RWWR` + `SRP1038A`/`SRP7028A`, `TPS259850RQPR` + `SMDJ14A`, `TPS566238PRQF`, `T530X337M010AHE006`, `1x2 SFP+` + `2x TMUXHS4212RKS`, `$0.80` switch heatsink).
- **Complete Dual-Slot cooling, quiet PWM simulation & full SolidCraft CAD (`D-22, D-23, D-24, D-25`):** central `17.80 mm` C1100 Cu vapor-chamber + `42`-fin `0.15 mm` zipper/skived core (`80.0 x 176.0 mm`, `s_fin = 1.80 mm`, `R_th,sa = 0.1351 C/W`, `dP = 22.77 mmH2O`, `T_TTP = 76.5 C @ 215 W / 45 C` Mode A), quiet `STM32G030C8T6` `25 kHz` PWM control on **`2x San Ace 40 9GA0412P3J01`** (`40x40x28 mm`, `27.7 dBA` idle / `37.1 dBA` decode / `43.6..46.6 dBA` full AI) or **`1x San Ace B97 9BMB12P2S01`** (`97x97x33 mm` blower), **`100%` 3D STEP coverage** (`295/295` total / `278/278` BOM subset `PCB-A`, `164/164` total / `151/151` BOM subset `PCB-B`), exact **PCI-SIG PCIe CEM Rev. 4.0/5.0/5.1 x16** edge connector, **both PCBs 100% routed (`0/0/0` DRC, `0` ERC, `L2=0`, `L7=0`), `kisi` SI/PI/EMI verified** (`PCB-A` Cu loss `-71.5%`, `+12V_AUX_A` `-85.9%`, `+0V95_SW` `-83.3%`; `PCB-B` Cu loss `-32.9%`, `via_warnings: 0`), and full **SolidCraft v0.47.0** CAD (`toruscore_a4_cooling.sc` `0` clashes; `toruscore_a4_full_assembly.sc` tracks 8 `0.049 mm^3` `Al_Backplate_B <-> C_0201` micro-clashes for Rev. 1.5; **G6 fabrication HOLD** maintained). See [docs/thermal_cooling_design_a4.md](docs/thermal_cooling_design_a4.md), [docs/calc/thermal_a4.py](docs/calc/thermal_a4.py), [docs/calc/thermal_sim_a4.py](docs/calc/thermal_sim_a4.py), and [hardware/mechanical/toruscore_a4_full_assembly.sc](hardware/mechanical/toruscore_a4_full_assembly.sc).
- **LPCAMM2 644-pin (`AX-5` HOLD):** online `JEDEC JESD318 / SO-032` check confirms `CMM5C1001001A`/`2513067-1` are `1.00 mm` height (taller `1.85..7.50 mm` sockets are DDR5 CAMM2). Do not purchase until Axera STEP confirms the **`>= 1.69 mm`** interposer MPN clearing `1.13 mm` bottom LPDDR5X (`D-15`: no milled 8L pockets!).
- **Zero RTL / custom DRAM HDI NRE:** all LPDDR5X routing, SoC power sequencing, and NPU runtime live on the plug-in A256S modules.

## Repository Contents

- [DESIGN_SPEC.md](DESIGN_SPEC.md): Living master engineering specification (Rev. 1.4, `D-01..D-25`, `F-01..F-12`, EMC Control Plan, `kisi` summary & G6 HOLD)
- [docs/thermal_cooling_design_a4.md](docs/thermal_cooling_design_a4.md): Complete Dual-Slot thermal, quiet PWM, thermodynamic simulation & SolidCraft assembly spec (`D-22..D-24`)
- [docs/bom_carrier_a4.md](docs/bom_carrier_a4.md): Cost-minimized Rev. 1.4 carrier electronics BOM (`$340.57/card` Tier A incl. bare 8L PCBs, exact verified MPNs) + [hardware/bom_toruscore_a4_rev1_4.csv](hardware/bom_toruscore_a4_rev1_4.csv)
- [docs/mcu_pinout_a4.md](docs/mcu_pinout_a4.md): `STM32G030C8T6` (`LQFP-48`, `DS12991 Rev 6`) GPIO allocation, P1 `12V-2x6` power-up state machine, and 4-SOM recovery mux spec
- [docs/toruscore_a4_spec.md](docs/toruscore_a4_spec.md): System architecture specification (Rev. 1.3)
- [docs/decisions_a4.md](docs/decisions_a4.md): Architectural decision log (Rev. 1.4)
- [docs/gate0_vendor_checklist.md](docs/gate0_vendor_checklist.md): Gate 0 technical verification checklist (Axera, public `DS43471`, 8L fab quotes, `MECH-1` / `THM-1`)
- [docs/calc/check_a4.py](docs/calc/check_a4.py): Numerical verification script (memory, LPCAMM2, `PI7C9X3G808GP`, `PI6CB33802`, `SFP+`, topology, 16 GHz loss, DC drops, PDN, BOM, LLM decode)
- [docs/calc/thermal_a4.py](docs/calc/thermal_a4.py): Isothermal `eps-NTU` thermal, 42-fin sweep, Mode A/B1/B2 airflow, altitude, junction budget & Z-stack verification script
- [docs/calc/thermal_sim_a4.py](docs/calc/thermal_sim_a4.py): Coupled 6-fan PQ/impedance, 50-CV 1D axial solver, `900 s` transient + quiet PWM hysteresis simulation & chart generator
- [hardware/](hardware/README.md): KiCad 10 hardware (`TorusCore_A4_Base` + `TorusCore_A4_Mezz`, 100% routed, `0/0/0` DRC, `0` ERC, `kisi` verified, 100% 3D STEP) and SolidCraft v0.47.0 CAD (`toruscore_a4_cooling` + `toruscore_a4_full_assembly`)
- [prompt_operativo_a4.md](prompt_operativo_a4.md): Operational specification and phase gates for implementation

## Quick Verification

```bash
python3 docs/calc/check_a4.py
python3 docs/calc/thermal_a4.py
python3 docs/calc/thermal_sim_a4.py
kicad-cli sch erc --severity-all --exit-code-violations hardware/TorusCore_A4_Base/TorusCore_A4_Base.kicad_sch
kicad-cli sch erc --severity-all --exit-code-violations hardware/TorusCore_A4_Mezz/TorusCore_A4_Mezz.kicad_sch
kicad-cli pcb drc --severity-all --format json --output /tmp/pcba_drc.json hardware/TorusCore_A4_Base/TorusCore_A4_Base.kicad_pcb
kicad-cli pcb drc --severity-all --format json --output /tmp/pcbb_drc.json hardware/TorusCore_A4_Mezz/TorusCore_A4_Mezz.kicad_pcb
```

## Licensing

- `docs/` and root documentation: `CC-BY-SA-4.0`
- `hardware/`: `CERN-OHL-S-2.0`
- `firmware/` (planned): `MIT`
- `software/` (planned): `Apache-2.0`
