<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# TorusCore (`TorusCore-A4` / `TorusCore-A8`)

Modular PCIe FHFL Dual-Slot AI accelerator carrier built around **Axera A256S (AX8860P SOM)** modules and a **Microchip Switchtec PFX Gen 4** PCIe switch (`PM40028B1-F3EI` baseline, pin-compatible `PM40036B1-F3EI` drop-in upgrade).

## Architecture at a Glance

| Configuration | Modules | RAM (LPDDR5X) | Peak Bandwidth | Compute (FP4) | Inter-Node Fabric |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`TorusCore-A4` (1 card)** | 4x A256S (2+2 sandwich) | 128 / 256 / 512 GB | 1.092 GB/s | 1.024 TOPS | AXLink 1.0 Ring (32 GT/s, 128 Gbps/link) |
| **`TorusCore-A8` (2 cards)** | 8x A256S | 256 / 512 GB / **1 TB** | **2.184 GB/s** | **2.048 TOPS** | 8-node AXLink Ring via `TorusBridge-A8` (MCIO 4i) |

- **Universal motherboard compatibility:** onboard Microchip `PM40028`/`PM40036` PCIe Gen 4 switch supports both legacy non-bifurcated PCIe 3.0 x4/x8 motherboards and modern PCIe Gen 4/5 servers.
- **Zero active muxes at 32 GT/s:** direct `MCIO 4i` top-edge bridge ports (`J_BRIDGE_A` on `PCB-A`, `J_BRIDGE_B` on `PCB-B`) keep every AXLink channel at <= 2 MCIO mates.
- **Zero RTL / custom DRAM HDI NRE:** all LPDDR5X routing, SoC power sequencing, and NPU runtime live on the plug-in A256S modules.

## Repository Contents

- [docs/toruscore_a4_spec.md](docs/toruscore_a4_spec.md): Complete engineering specification (Rev. 1.0 baseline)
- [docs/decisions_a4.md](docs/decisions_a4.md): Architectural decision log
- [docs/gate0_vendor_checklist.md](docs/gate0_vendor_checklist.md): Gate 0 technical verification checklist and vendor inquiries (Axera & Microchip)
- [docs/calc/check_a4.py](docs/calc/check_a4.py): Numerical verification script for memory, pin counts, lanes, clocks, topology, 16 GHz loss, mechanics, power/thermal, and LLM decode estimates
- [prompt_operativo_a4.md](prompt_operativo_a4.md): Operational specification and phase gates for implementation

## Quick Verification

```bash
python3 docs/calc/check_a4.py
```

## Licensing

- `docs/` and root documentation: `CC-BY-SA-4.0`
- `hardware/` (planned): `CERN-OHL-S-2.0`
- `firmware/` (planned): `MIT`
- `software/` (planned): `Apache-2.0`
