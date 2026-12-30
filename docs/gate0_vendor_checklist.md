<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Gate 0: Technical Verification Checklist (Axera, Diodes `DS43471` & 8L Fab)

Nessun congelamento dello schematico o acquisto di PCB deve iniziare prima di aver chiuso i punti bloccanti di questa checklist e i relativi tag `[VERIFY]` in `DESIGN_SPEC.md` e `docs/toruscore_a4_spec.md`.

---

## 1. Axera Semiconductor (A256S / AX8860P SOM)

### Punti Bloccanti da Chiudere

| ID | Tema | Impatto su `TorusCore-A4 / A8` | Stato |
| :---: | :--- | :--- | :---: |
| **AX-1** | **AXLink 1.0 a 8 nodi:** la documentazione pubblica descrive solo sistemi AXLink da 2 e 4 moduli. Un anello da 8 moduli su 2 schede con un ponticello rigido e supportato? | Riguarda solo la proposta `TorusCore-A8` (`D-38`). La singola scheda `A4` a 4 moduli e una configurazione documentata | OPEN (non blocca `A4`) |
| **AX-2** | **`PHY0` come Endpoint PCIe Gen 3 x1 insieme ad AXLink su `PHY1` e `PHY2`:** ogni porta puo essere RC, EP o AXLink, ma l'uso contemporaneo con avvio da eMMC/NOR non e confermato. L'unico avvio EP documentato e x8 e unisce `PHY0` e `PHY1` | **BLOCCANTE** per l'architettura della scheda | OPEN |
| **AX-3** | **Variante 128 GB:** avvio da NOR con sistema operativo da NVMe o da host PCIe (documentato). Lo slot SSD di riferimento e PCIe 5.0: serve conferma che U-Boot carichi il sistema da un NVMe su `PHY3` (PCIe 3.0 x1) | Riguarda solo la variante 128 GB; le versioni 32 e 64 GB hanno eMMC e sono previste per le prime schede | OPEN |
| **AX-4** | **Dati elettrici AXLink 1.0:** modelli IBIS-AMI e S-parameter del modulo, perdita massima di canale a 16 GHz, impedenza e terminazione RX, clock comune o indipendente tra moduli e schede, jitter massimo del REFCLK. Gia pubblico: REFCLK 100 MHz fornito dalla scheda su ogni porta usata, `220 nF` solo lato TX | **BLOCCANTE** per il via libera a 32 GT/s (`F-14`) | OPEN |
| **AX-5** | **Altezze e zoccolo (`F-11`, `F-16`):** quale altezza e giusta per il SoC (`3.97` nello STEP, `2.00 mm` nel disegno) e per le induttanze (`6.95` contro `4.84`, `2.77` contro `1.80 mm`). Conferma dello zoccolo TE `2513069-1`, impronta, uso dei 22 contatti in piu, coppia di serraggio. Conferma delle finestre sotto le memorie (`D-40`). Prezzo, MOQ e tempi di consegna dei moduli | **BLOCCANTE** per ordinare dissipatore e zoccoli | OPEN |

### Richiesta pubblica

Le domande tecniche sono nella richiesta pubblica `AXERA-TECH/a256s-docs#1`, aperta dal 2026-12-28.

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
| **FAB-1** | **Quotazione 5 set (29/12/2026, senza spedizione e IVA):** JLCPCB `NP-175F` TG170 `$382.28`, `S1000-2M` `$491.98`; PCBWay Tg170 `$1,702.33`. Da confermare con il produttore: spessori reali `JLC08161H-3313` con `NP-175F`, tolleranza spessore, smusso `30 deg`, fresatura delle finestre. | Costo e tolleranze PCIe CEM | OPEN (prezzi acquisiti) |
| **FAB-2** | **W/S con `NP-175F` (`Dk 4.1` sui `3313`):** larghezze ricentrate a `0.140 / 0.180 mm` (AXLink, PCIe, clock) e `0.110 / 0.274 mm` (SFP+). Il modello 2D da circa `84.5 Ohm` nei tratti accoppiati (obiettivo `85 Ohm +/-10%`). Serve la conferma del produttore e un coupon TDR + Delta-L. | Bloccante per release Gerber controllati `PCB-A` e `PCB-B` | OPEN |
| **MECH-1** | **Check chiralita X `PCB-B` (prima di Gerber G5):** `PCB-B` specchiata in X (`X_new = 245.0 - X_old`) in `build_pcbs.py`, `route_astar.py` e `build_cooling_solidcraft.py` per il montaggio ribaltato `180 deg` faccia in giu su `M2/M3`. Tasche opposte deep+shallow non sovrapposte (`12.15 mm` core solido). | Chiuso localmente; verifica finale STEP con `AX-5` | **CLOSED (Rev. 1.4)** |
| **THM-1** | **Sign-off 3D CFD coniugato:** validare `R_th,sa = 0.1337 C/W`, `dP = 24.82 mmH2O` (core `44` alette `0.15 mm`, `80 x 176 mm`), `TPS548B28` dual-side `14.5 C/W`, `1x2 SFP+` `T_case`, `PI7C9X3G808GP` in scarico e curva PWM `2x 9GA0412P3J01` / `1x 9BMB12P2S01` importando `hardware/mechanical/toruscore_a4_full_assembly.step.gz`. | Consigliato prima di tooling CNC/skiving produzione | OPEN |
