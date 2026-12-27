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
- **Locked carrier electronics BOM (`~$335.72/card` Tier A incl. bare 8L PCBs):** see [docs/bom_carrier_a4.md](docs/bom_carrier_a4.md) and [hardware/bom_toruscore_a4_rev1_3.csv](hardware/bom_toruscore_a4_rev1_3.csv) (`STM32G030C8T6`, `AK7HBF1 + 2x RC19008A` `85.9 fs`, 6x Amphenol `G97R21312HR` RA MCIO 4i, `MP8796` + `SRP1038A`/`SRP7028A`, `TPS259850RQPR` + `SMDJ14A`, `TPS566238`, `T530X337M010AHE006`, `$0.80` switch heatsink).
- **LPCAMM2 644-pin (`AX-5` HOLD):** do not purchase `1.00 mm` `CMM5C1001001A`/`2513067-1` until Axera STEP confirms the **`1.69 mm`** tall-profile socket MPN clearing `1.13 mm` bottom LPDDR5X (`D-15`: no milled 8L pockets!).
- **Zero RTL / custom DRAM HDI NRE:** all LPDDR5X routing, SoC power sequencing, and NPU runtime live on the plug-in A256S modules.

## Repository Contents

- [DESIGN_SPEC.md](DESIGN_SPEC.md): Living master engineering specification (Rev. 1.3, 6-specialist `pcb-pm` arbitrated baseline: `D-01..D-18`, `F-01..F-12`, EMC Control Plan)
- [docs/bom_carrier_a4.md](docs/bom_carrier_a4.md): Cost-minimized Rev. 1.3.1 carrier electronics BOM (`$335.72/card` Tier A incl. bare 8L PCBs, exact verified MPNs) + [hardware/bom_toruscore_a4_rev1_3.csv](hardware/bom_toruscore_a4_rev1_3.csv)
- [docs/mcu_pinout_a4.md](docs/mcu_pinout_a4.md): `STM32G030C8T6` (`LQFP-48`, `DS12991`) GPIO allocation, P1 `12V-2x6` power-up state machine, and 4-SOM recovery mux spec
- [docs/toruscore_a4_spec.md](docs/toruscore_a4_spec.md): System architecture specification (Rev. 1.3)
- [docs/decisions_a4.md](docs/decisions_a4.md): Architectural decision log
- [docs/gate0_vendor_checklist.md](docs/gate0_vendor_checklist.md): Gate 0 technical verification checklist (Axera, public `DS43471`, and 8L fab quotes)
- [docs/calc/check_a4.py](docs/calc/check_a4.py): Numerical verification script for memory, LPCAMM2 pins/resistance, `PI7C9X3G808GP` lanes & `PP=2` overhead, clocks/jitter, topology, 16 GHz/4 GHz loss, `L6` stub resonance, `0.5 oz` DC drops, mechanics, power corner (`11.04 V`), PDN, thermal, and LLM decode estimates
- [hardware/](hardware/README.md): KiCad 10 hardware scaffold (unified 8L `TorusCore_A4_Base` `PCB-A` + `TorusCore_A4_Mezz` `PCB-B`, verified 644-pin `Axera_A256S_LPCAMM2` symbol library, `.kicad_dru` rules)
- [prompt_operativo_a4.md](prompt_operativo_a4.md): Operational specification and phase gates for implementation

## Quick Verification

```bash
python3 docs/calc/check_a4.py
kicad-cli pcb drc --format json --output /tmp/pcba_drc.json hardware/TorusCore_A4_Base/TorusCore_A4_Base.kicad_pcb
kicad-cli pcb drc --format json --output /tmp/pcbb_drc.json hardware/TorusCore_A4_Mezz/TorusCore_A4_Mezz.kicad_pcb
```

## Licensing

- `docs/` and root documentation: `CC-BY-SA-4.0`
- `hardware/`: `CERN-OHL-S-2.0`
- `firmware/` (planned): `MIT`
- `software/` (planned): `Apache-2.0`
