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
| **AX-5** | **Socket LPCAMM2 644-pin & Commerciale (`F-11` CRITICAL):** **HOLD acquisto `CMM5C1001001A` / `2513067-1` (`1.00 mm` altezza)!** Le LPDDR5X Bottom A256S sporgono `1.13 mm` (`-0.13 mm` clash; **vietate tasche fresate sull'8L**, `D-15`). Confermare nello STEP ufficiale `3D_8860SOM_3106B_202612181730.step.zip` il socket alto **`1.69 mm`**, le coordinate X/Y di `VSYS_5V0` vs `PHY2` (per `L6` planare zero-BD) e prezzo/MOQ/lead-time A256S (32/64/128 GB). | **BLOCCANTE** per acquisto socket, meccanica Z e routing `L6` | OPEN (`F-11`) |


---

## 2. Microchip Technology (`PM40028` / `PM40036`) - **CLOSED / SUPERSEDED BY `D-12`**

| ID | Tema | Stato |
| :---: | :--- | :---: |
| **MC-1..MC-5** | NDA portal, ball map `753-BBGA`, power rails, ChipLink Flash, eval board `PM40028`/`PM40036` | **CLOSED / N/A (`D-12`: migrato a `PI7C9X3G808GPCHFCEX` zero-NDA)** |

---

## 3. Diodes Incorporated (`PI7C9X3G808GPCHFCEX`, Datasheet Pubblico `DS43471`)

| ID | Tema | Impatto su `TorusCore-A4` | Stato |
| :---: | :--- | :--- | :---: |
| **DI-1** | **Ingestion ball map 196-HFCBGA (`15 x 15 mm`) da `DS43471` PDF (`F-12` CRITICAL):** estrazione esatta pinout, **pitch (`0.80 mm` -> dog-bone obbligatorio vs `1.00 mm` -> POFV OK)**, land pattern e polarita AC-cap TX/RX per `x4` up + `4x x1` down. | **BLOCCANTE** per simbolo/footprint KiCad `PCB-A` | OPEN (`F-12`) |
| **DI-2** | **Dimensionamento VRM `0.95 V` core e `1.8 V` I/O:** correnti max, tolleranze, sequenza di accensione e condensatori di disaccoppiamento sotto BGA (`<= 0.55 mm`). | Bloccante per `01_Power_12V_Aux_Slot.kicad_sch` | OPEN |
| **DI-3** | **Configurazione Strapping / I2C / SPI / JTAG & REFCLK:** verificare mapping porte (`x4` up + `4x x1` down), supporti SRNS/SRIS e buffer clock Gen 3 integrato. | Bloccante per `02_Switch_PI7C9X3G808GP.kicad_sch` | OPEN |

---

## 4. PCB Fab House (Unified 8-Layer `JLC08161H-3313` Low-Cost Verification)

| ID | Tema | Impatto su Costo & SI | Stato |
| :---: | :--- | :--- | :---: |
| **FAB-1** | **Quotazione istantanea 5 set JLCPCB / PCBWay:** verificare prezzo, tolleranza spessore (`+/-8%` prod vs `+/-10%` std), cutback bevel `30 deg` (`~1.10 mm`) e fee backdrill su **Tier A (`S1000-2M`, proto-only)** e **Tier B (`FR408HR`/`TU-872SLK`, prod mandatory)**. | Conferma risparmio `-75/-85%` e toll. PCIe CEM | OPEN |
| **FAB-2** | **Calcolo W/S 2D field-solver separato per Tier A (`Dk ~4.25`) e Tier B (`Dk ~3.68`):** larghezze/spaziature esatte `85 Ohm +/-10%` (`L3`/`L6`), `90 Ohm`, `50 Ohm` (Tier B richiede nuovi Gerber `W ~0.145..0.155 mm`!). | Bloccante per layout controllato `PCB-A` e `PCB-B` | OPEN |
