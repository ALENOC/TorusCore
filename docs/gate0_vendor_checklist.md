<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Gate 0: Technical Verification Checklist (Axera, Diodes `DS43471` & 8L Fab)

Nessun congelamento dello schematico o acquisto di PCB deve iniziare prima di aver chiuso i punti bloccanti di questa checklist e i relativi tag `[VERIFY]` in `DESIGN_SPEC.md` e `docs/toruscore_a4_spec.md`.

---

## 1. Axera Semiconductor (A256S / AX8860P SOM)

### Punti Bloccanti da Chiudere

| ID | Tema | Impatto su `TorusCore-A4 / A8` | Stato |
| :---: | :--- | :--- | :---: |
| **AX-1** | **AXLink 1.0 a 8 nodi (Ring / multi-hop):** l'SDK attuale (`AXCL` / `ax-llm` / `vLLM`) supporta 1 dominio AXLink continuo da **8 moduli A256S** (Ring chiuso via cavi MCIO 4i tra 2 schede), o il limite corrente e 4 moduli per dominio? | Determina se `TorusCore-A8` gira in `TP=8` nativo su AXLink o in `2x TP=4 + PP=2` via PCIe | OPEN |
| **AX-2** | **Co-esistenza `PHY0` (PCIe Gen 3 x1 EP) + `PHY1/PHY2` (AXLink x4):** avviando da eMMC/NOR/NVMe, possiamo configurare `PHY0` come **PCIe Endpoint x1 (Gen 3)** verso lo switch `PI7C9X3G808GPCHFCEX` mantenendo **`PHY1` e `PHY2` entrambi attivi come AXLink 1.0 x4**? | Bloccante per l'architettura Ring su 4/8 nodi | OPEN |
| **AX-3** | **Boot variante 128 GB su `PHY3` (PCIe 3.0 x1):** la variante 128 GB monta QSPI NOR 16 MB senza eMMC. BootROM / U-Boot supportano il boot Linux da un SSD NVMe connesso sul SerDes condiviso **`PHY3` (`PCIe 3.0 x1`)**, oppure il boot NVMe richiede una porta `PCIe 5.0`? | Determina l'uso degli slot M.2 2230 su `PHY3` | OPEN |
| **AX-4** | **Requisiti di clock AXLink 1.0 & RX termination:** AXLink 1.0 tra moduli sulla stessa scheda e tra 2 schede richiede un **common 100 MHz REFCLK**, oppure supporta **per-PHY independent REFCLK / SRIS** (necessario per lo split clock domain `<= 80 fs` su host PCIe 3.0 datati)? Confermare terminazione interna RX (`85` vs `100 Ohm`), perdita canale dB @ 16 GHz e modelli IBIS-AMI. | Determina lo split clock domain e il margine SI su 8L `S1000-2M` vs `FR408HR` | OPEN |
| **AX-5** | **Socket LPCAMM2 644-pin & Commerciale (`F-11` CRITICAL):** **HOLD acquisto `Amphenol CMM5C1001001A` / `TE 2513067-1` (`1.00 mm` altezza)!** Verifica online `JEDEC JESD318 / SO-032 / MO-357`: tutti i socket LPCAMM2 644-pin standard hanno altezza accoppiata **`1.00 mm`** (passo `1.00 x 1.38 mm`, `1 A/pin`, `500 VDC`, `25` cicli, coppia `0.18 +/- 0.015 N*m`; `CMM5CP001` cover, `CMM5BP002` backplate; i socket `1.85..7.50 mm` online sono **DDR5 CAMM2**, non LPCAMM2). Le LPDDR5X bottom A256S sporgono `1.13 mm` (`-0.13 mm` clash; **vietate tasche fresate sull'8L**, `D-15`). Richiedere ad Axera nello STEP ufficiale `3D_8860SOM_3106B_202612181730.step.zip` il MPN esatto dell'interposer **`>= 1.69 mm`**, coordinate X/Y `VSYS_5V0` vs `PHY2` e prezzo/MOQ/lead-time A256S. | **BLOCCANTE** per acquisto socket, meccanica Z e routing `L6` | OPEN (`F-11`) |


---

## 2. Microchip Technology (`PM40028` / `PM40036`) - **CLOSED / SUPERSEDED BY `D-12`**

| ID | Tema | Stato |
| :---: | :--- | :---: |
| **MC-1..MC-5** | NDA portal, ball map `753-BBGA`, power rails, ChipLink Flash, eval board `PM40028`/`PM40036` | **CLOSED / N/A (`D-12`: migrato a `PI7C9X3G808GPCHFCEX` zero-NDA)** |

---

## 3. Diodes Incorporated (`PI7C9X3G808GPCHFCEX`, Datasheet Pubblico `DS43471 Rev 7-2`)

| ID | Tema | Impatto su `TorusCore-A4` | Stato |
| :---: | :--- | :--- | :---: |
| **DI-1** | **Ingestion ball map 196-HFCBGA (`15 x 15 mm`) da `DS43471` PDF (`F-12`):** estratti 196/196 ball in `hardware/libraries/pi7c9x3g808gp_pinout_verified.json`. | Footprint & simbolo KiCad 10 generati e verificati (`0` ERC) | **CLOSED (Rev. 1.4)** |
| **DI-2** | **Dimensionamento VRM `0.95 V` core e `1.8 V` I/O:** verificata Tabella 12-13 p. 310 (`0.95 V`: `3.70 A WC @ 125 C <= 6 A` `TPS566238PRQF`; `1.8 V`: `0.26 A WC <= 1 A` `TLV75718PDRV`) e Tabella 13-1 p. 311 (`theta_JA = 9.38 C/W` w/ HS). | Chiuso in `docs/calc/check_a4.py` e `docs/calc/thermal_a4.py` | **CLOSED (Rev. 1.4)** |
| **DI-3** | **Configurazione Strapping / I2C / SPI / JTAG & REFCLK:** mapping porte e `PCA9306DCU` + `2N7002` `1.8 V` level shift (`D-19`). | Implementato su `02_Switch_PI7C9X3G808GP.kicad_sch` | **CLOSED (Rev. 1.4)** |

---

## 4. PCB Fab House & Mechanical / Thermal Pre-G5 Checks

| ID | Tema | Impatto su Costo, SI & Meccanica | Stato |
| :---: | :--- | :--- | :---: |
| **FAB-1** | **Quotazione istantanea 5 set JLCPCB / PCBWay:** verificare prezzo, tolleranza spessore (`+/-8%` prod vs `+/-10%` std), cutback bevel `30 deg` (`~1.10 mm`) e fee backdrill su **Tier A (`S1000-2M`, proto-only)** e **Tier B (`FR408HR`/`TU-872SLK`, prod mandatory)**. | Conferma risparmio `-75/-85%` e toll. PCIe CEM | OPEN |
| **FAB-2** | **Calcolo W/S 2D field-solver separato per Tier A (`Dk ~4.25`) e Tier B (`Dk ~3.68`):** larghezze/spaziature esatte `85 Ohm +/-10%` (`L3`/`L6`), `90 Ohm`, `50 Ohm` (Tier B richiede nuovi Gerber `W ~0.145..0.155 mm`!). | Bloccante per release Gerber controllati `PCB-A` e `PCB-B` | OPEN |
| **MECH-1** | **Check chiralita X `PCB-B` (prima di Gerber G5):** `PCB-B` specchiata in X (`X_new = 245.0 - X_old`) in `build_pcbs.py`, `route_astar.py` e `build_cooling_solidcraft.py` per il montaggio ribaltato `180 deg` faccia in giu su `M2/M3`. Tasche opposte deep+shallow non sovrapposte (`12.15 mm` core solido). | Chiuso localmente; verifica finale STEP con `AX-5` | **CLOSED (Rev. 1.4)** |
| **THM-1** | **Sign-off 3D CFD coniugato:** validare `R_th,sa = 0.1351 C/W`, `dP = 22.77 mmH2O` (core `42` alette `0.15 mm`, `80 x 176 mm`), `TPS548B28` dual-side `14.5 C/W`, `1x2 SFP+` `T_case`, `PI7C9X3G808GP` in scarico e curva PWM `2x 9GA0412P3J01` / `1x 9BMB12P2S01` importando `hardware/mechanical/toruscore_a4_full_assembly.step`. | Consigliato prima di tooling CNC/skiving produzione | OPEN |
