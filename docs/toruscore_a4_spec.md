<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# TorusCore-A4 / TorusCore-A8 (TCA-4M / TCA-8M): Specifica Ingegneristica Completa, Rev. 1.7

> **Historical document (in Italian).** It explains how the project started. The current values are in [DESIGN_SPEC.md](../DESIGN_SPEC.md) and in the [status page](status.md).

> **`TorusCore-A8` e una proposta, da approvare da Axera (`D-38`):** il software Axera attuale supporta anelli fino a 4 moduli. Tutte le parti di questo documento su 8 moduli, 1 TB per un solo modello e `TorusBridge_A8` descrivono la proposta, non una funzione disponibile.
>
> **Rev. 1.7 (30/12/2026, `D-34`..`D-37`):** i collegamenti tra le schede non usano piu connettori MCIO e cavi. Entrambi i carrier hanno contatti a pettine sul bordo superiore e un ponticello rigido rimovibile: `TorusBridge_A4` per una scheda, `TorusBridge_A8` per due. Descrizione, piedinatura e verifiche: [bridges.md](bridges.md). Le parti di questo documento non citate qui restano storiche dove `DESIGN_SPEC.md` dice altro.

- **Obiettivo, in ordine di priorita:** massima capacita RAM su scheda PCIe standard, massima banda di memoria e potenza di calcolo (prefill + decode), compatibilita universale con schede madri datate (senza PCIe bifurcation, es. PCIe 3.0 x4) e moderne, **switch PCIe economico zero-NDA**, **minimo costo di produzione PCB** (stack-up unificato 8-layer `JLC08161H-3313`) e **BOM carrier `$337.47/scheda`** (`docs/bom_carrier_a4.md`).
- **Architettura:** carrier PCIe FHFL Dual-Slot a sandwich (`PCB-A` + `PCB-B`) per **4 moduli Axera A256S (AX8860P SOM)** con switch PCIe 3.1 Gen 3 zero-NDA **Diodes Inc. `PI7C9X3G808GPCHFCEX`** (`DS43471`) e **Ring AXLink 1.0 a 32 GT/s** apribile su bordo superiore per accoppiare **2 schede insieme fino a 1 TB (`TorusCore-A8`)**.
- **Stato:** baseline **Rev. 1.3** arbitrata dai **6 specialisti `pcb-pm`** (`D-01..D-18`, `pcb-emc` G2/G3 PASS, `pcb-dfm-ipc` G1/G2 PASS, `pcb-power` G1/G3 PASS); **NON rilasciata per fabbricazione PCB** (bloccata su Gate 0 Axera `AX-1..AX-5` incl. altezza socket `1.69 mm`, PDF pubblico `DS43471` `DI-1..DI-3` e quotazione fab 8L `FAB-1..FAB-2`).
- **Master CAD/DRC/Stack-up:** `DESIGN_SPEC.md`. **BOM Carrier:** `docs/bom_carrier_a4.md` e `hardware/bom_toruscore_a4_rev1_3.csv`. **Verifiche numeriche:** `docs/calc/check_a4.py`.
- **Sostituisce:** intera linea FPGA Agilex 5 (Rev. 5.2, 5.3, 6.0), documentazione eliminata.
- **Razionale decisioni:** `docs/decisions_a4.md`. **Verifiche numeriche:** `docs/calc/check_a4.py`. **Verifiche Gate 0:** `docs/gate0_vendor_checklist.md`.
- **Convenzione `[VERIFY]`:** marca ogni parametro da confermare su datasheet primario (`DS43471` pubblico o doc Axera), su scheda di valutazione o in simulazione prima del freeze dello schematico. Chiudere un tag solo citando documento, revisione e pagina (o report di misura).

---

## 1. Architettura di Sistema

Una scheda **`TorusCore-A4`** integra **4 moduli Axera A256S** (`M0..M3`) in un formato **PCIe CEM FHFL Dual-Slot (`312.00 x 111.15 x 34.8 mm`)** mediante una struttura a **sandwich a 2 PCB tutti dal lato primario** (`PCB-A` e `PCB-B`), con dissipatore condiviso al centro.

- **Piano dati Host / Control Plane:** uno switch PCIe 3.1 Gen 3 **Diodes Inc. `PI7C9X3G808GPCHFCEX`** (8 porte / 8 lane: `x4` upstream + `4x x1` downstream, `196-HFCBGA 15 x 15 mm`, `2.9 W` tip., `0.95 V + 1.8 V`, buffer clock Gen 3 integrato, datasheet pubblico **`DS43471`**, **ZERO NDA**, ~$50-$55 in stock su DigiKey) collega lo slot PCIe della scheda madre ai 4 moduli (`PHY0`, `4 x1` downstream). La scheda funziona **plug-and-play su qualsiasi PC o server**, incluse schede madri datate prive di PCIe bifurcation e con slot PCIe 3.0 x4 (es. chipset Intel Z370), **senza penalizzare l'inferenza**.
- **Piano dati Inter-Nodo (Inferenza TP):** i moduli comunicano direttamente tra loro tramite **AXLink 1.0 a 32 GT/s/lane (`128 Gbps` = `16 GB/s` unidirezionali per porta x4)** su `PHY1` e `PHY2`, **senza attraversare lo switch PCIe ne il bus della scheda madre**.
- **Espansione a 1 TB (`TorusCore-A8`):** i contatti a pettine sul bordo superiore (`J_BRIDGE_A` su `PCB-A` e `J_BRIDGE_B` su `PCB-B`) espongono i due capi aperti del Ring. Con 1 scheda il ponticello passivo `TorusBridge_A4` chiude il Ring a 4 nodi; con 2 schede un solo ponticello `TorusBridge_A8` le unisce in un **Ring continuo a 8 nodi (1 TB)**, con **zero mux attivi** sul percorso a 32 GT/s.

### 1.1 Sottoinsiemi Hardware (4 PCB / Assiemi)

| Assieme | Contenuto principale | Dimensioni / Tipo |
| :--- | :--- | :--- |
| **`TorusCore-A4_Base` (`PCB-A`)** | Carrier PCIe principale: edge finger x16, switch zero-NDA **`PI7C9X3G808GPCHFCEX`**, 2x socket LPCAMM2 **`CMM5C1001001A` / `2513067-1`** (`M0, M1`), 2x buck `12 V -> 5 V` (20 A), `12V-2x6` + eFuse, clock tree Gen 5 (XO locale `<= 80 fs`), MCU gestione, 2x M.2 2230 NVMe (`PHY3`), contatti a pettine `J_INT1`, `J_INT2`, `J_BRIDGE_A` e gestione sul bordo superiore | `312.00 x 111.15 x 1.57 mm`, **8-layer unificato `JLC08161H-3313`** |
| **`TorusCore-A4_Mezz` (`PCB-B`)** | Mezzanino sandwich capovolto lato primario: 2x socket LPCAMM2 (`M2, M3`), 2x buck `12 V -> 5 V` (20 A), buffer clock 1:12 Gen 5, 2x M.2 2230 NVMe (`PHY3`), contatti a pettine `J_INT1_B`, `J_INT2_B`, `J_BRIDGE_B` e gestione sul bordo superiore, ingresso potenza `12 V` da `PCB-A` | `245.00 x 99.00 x 1.57 mm`, **8-layer unificato `JLC08161H-3313`** |
| **`TorusBridge_A4`** | Ponticello rigido passivo con 8 prese TE `2327679-1`: unisce `PCB-A` e `PCB-B` (PCIe, AXLink, gestione) e chiude il Ring da 4 nodi | `200 x 39.64 x 1.6 mm`, 10 layer |
| **`TorusBridge_A8`** | Ponticello rigido passivo con 16 prese: unisce due schede complete al passo Dual-Slot di `40.64 mm` e chiude il Ring da 8 nodi. Sostituisce i due ponticelli A4 | `200 x 81.28 x 1.6 mm`, 10 layer |

### 1.2 Configurazioni Supportate

| Configurazione | Moduli A256S | RAM (32 / 64 / 128 GB mod.) | Banda memoria picco | Compute AI (FP4 denso) | TDP tipico / max continuo |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Bring-up `PCB-A` solo** | 2 (`M0, M1`) | 64 / 128 / 256 GB | 546 GB/s | 512 TOPS | ~95 W / ~120 W |
| **`TorusCore-A4` (1 scheda)** | **4 (`M0..M3`)** | **128 / 256 / 512 GB** | **1.092 GB/s** | **1.024 TOPS** | **~185 W / ~220 W** *(inviluppo 235 W)* |
| **`TorusCore-A8` (2 schede)** | **8 (`M0..M7`)** | **256 / 512 GB / 1.024 GB (1 TB)** | **2.184 GB/s** | **2.048 TOPS** | **~370 W / ~440 W** |

Tutti i moduli installati sullo stesso dominio AXLink devono avere la stessa capacita di memoria per mantenere lo sharding uniforme (`TP=2`, `TP=4`, `TP=8`).

### 1.3 Stime di Prestazioni (Analitiche, Calibrate su Benchmark Axera)

Riferimento misurato da Axera su **1 singolo A256S** (`A256S Brief`, p. 2, W4A16, 4096 input / 1024 output):
- `Qwen3.5-9B`: Prefill **2.959 tok/s**, Decode **68.1 tok/s**
- `Qwen3.8-27B`: Prefill **1.262 tok/s**, Decode **35.1 tok/s**
- `Qwen3.5-35B A3B` (MoE): Prefill **5.276 tok/s**, Decode **86.8 tok/s**

Stime analitiche (`batch = 1`, contesto medio 4k-16k, efficienza memoria conservativa 75-80% e scaling multi-chip ~80% su 4 nodi / ~70-75% su 8 nodi, verificate in `docs/calc/check_a4.py`):

| Modello / Classe | Footprint RAM | `TorusCore-A4` (512 GB) Decode / Prefill | `TorusCore-A8` (1 TB) Decode / Prefill |
| :--- | :---: | :---: | :---: |
| MoE ~125B (~12B attivi, W4) | ~75 GB | ~90 - 115 tok/s / ~5.000+ tok/s | ~135 - 170 tok/s / ~8.000+ tok/s |
| MoE ~284B (es. DeepSeek V4-Flash, ~20B attivi, W4) | ~160 GB | ~55 - 70 tok/s / ~4.000 tok/s | ~90 - 115 tok/s / ~7.000 tok/s |
| MoE ~552B (es. DeepSeek V4.1-Flash, ~30B attivi, W4) | ~310 GB | ~38 - 50 tok/s / ~3.000 - 3.800 tok/s | ~65 - 85 tok/s / ~5.500 - 7.000 tok/s |
| MoE ~671B (es. DeepSeek-R1/V3, 37B attivi, W4) | ~380 GB | ~32 - 42 tok/s / ~2.500 - 3.200 tok/s | ~55 - 70 tok/s / ~4.500 - 6.000 tok/s |
| MoE ~671B (37B attivi, **FP8 pieno**) | ~700 GB | non entra | ~32 - 40 tok/s / ~3.500 - 4.500 tok/s |
| MoE ~1T (~36B attivi, W4) | ~560 GB | non entra | ~55 - 70 tok/s / ~4.500 - 6.000 tok/s |
| Denso 70B (W4) | ~42 GB | ~18 - 22 tok/s / ~1.400 - 1.800 tok/s | ~32 - 40 tok/s / ~2.500 - 3.200 tok/s |
| Denso 405B (W4) | ~230 GB | ~3.5 - 4.0 tok/s / ~250 - 350 tok/s | ~6.5 - 7.5 tok/s / ~450 - 600 tok/s |

**Impatto di schede madri datate (es. chipset Z370, slot PCIe 3.0 x4) e switch `PI7C9X3G808GP`:** in inferenza (prefill e decode) il degrado e **0%** su Ring AXLink 1.0 a 32 GT/s. Anche nel piano B (`2x TP=4` su AXLink + `PP=2` via PCIe 3.0 x1/x4 tra due schede), il trasferimento di un vettore di attivazioni (`14 KB`/token FP16) richiede `~16 us` (**`< 0.2%`** del tempo di decode) e in prefill 8k (`117 MB` su `x4` `3.4 GB/s`) richiede `~34 ms` (**`< 1.5%`**). Il solo impatto riguarda il caricamento iniziale dei pesi da disco host (`~3.4 GB/s`), azzerabile usando gli SSD NVMe locali sui moduli (`PHY3`).

---

## 2. Modulo di Calcolo: Axera A256S (AX8860P SOM)

Tutti i parametri seguenti provengono dai documenti primari Axera (`A256S Brief` 2026-11 e repository ufficiale `AXERA-TECH/a256s-docs`, specifica meccanica V1.1 / 3D 2026-12-18).

### 2.1 Specifiche del Modulo

- **SoC:** Axera `AX8860P` (6 nm), 16x ARM Cortex-A55 @ 1.65 GHz, NPU AXNeutron **256 TOPS** (INT4/8/16, FP4/8/16, BF16), video codec 8K H.264/H.265.
- **Memoria:** 256-bit LPDDR5/LPDDR5X fino a 8.533 Mbps (**273.06 GB/s**), capacita **32 GB / 64 GB / 128 GB** (8 package LPDDR5X: 4 Top + 4 Bottom).
- **Storage a bordo modulo:**
  - Varianti **32 GB / 64 GB**: **eMMC 5.1** (64 GB standard, boot di default da eMMC).
  - Variante **128 GB**: **QSPI NOR 16 MB** (nessuna eMMC, pin-muxed; richiede NVMe SSD o boot via PCIe/rete).
- **Interfacce High-Speed sul connettore LPCAMM2 (644 pin):**
  - `PHY0` (`PCIe5-0`): PCIe 5.0 x4 (RC/EP) oppure AXLink 1.0 x4 (32 Gbps/lane). Puo unirsi a `PHY1` in modalita x8 (disabilitando `PCIe5-1`).
  - `PHY1` (`PCIe5-1`): PCIe 5.0 x4 (RC/EP) oppure AXLink 1.0 x4. Non disponibile quando `PCIe5-0` opera in modalita x8.
  - `PHY2` (`PCIe5-2`): PCIe 5.0 x4 (RC/EP) oppure AXLink 1.0 x4.
  - `PHY3` (SerDes condiviso): 1 lane configurabile come **PCIe 3.0 x1 (RC/EP)**, USB 3.0 (5 Gbps) o 10GbE (10GBASE-R/USXGMII/SGMII).
- **Alimentazione:** singolo ingresso **`VSYS_5V0` (5.0 V DC)** su 82 pin + 453 pin `GND`. Potenza continua max **50 W (10 A @ 5 V)**; requisito carrier Axera **>= 15 A @ 5 V per modulo** per picchi NPU e inrush. **Nessun power sequencing richiesto sulla carrier** (gestito internamente dal SOM).
- **Limiti termici:** `T_j` operativa `-40..+125 C`, throttling automatico a `100 C` (4 sensori interni), **temperatura massima piastra termica (TTP) `T_TTPmax <= 80 C`**.
- **Dimensioni meccaniche:** PCB `78.00 x 78.00 x 1.60 mm` (raggi angoli `R3.5`), ingombro corpo `78.06 x 78.00 x 7.57 mm` (componenti Top max `4.84 mm` nella zona VRM alta; SoC `35 x 35 mm` alto `2.00 mm`; LPDDR5X Top `1.14 mm`; LPDDR5X Bottom `1.13 mm`). Il socket LPCAMM2 aggiunge **`1.69 mm`** sotto il PCB del SOM.
- **Fissaggio meccanico (5 fori):** 3 fori superiori (passo sinistra-centro `36.36 mm`, centro-destra `36.36 mm`), 2 fori inferiori (passo `71.00 mm`, a `3.50 mm` dal bordo inferiore), passo verticale superiore-inferiore `62.98 mm`.
- **Connettore LPCAMM2 644-pin (`D-13, D-15`):** 14 bank (`A-H`, `J-N`, `P`) x 46 posizioni = 644 pin (`82 VSYS_5V0`, `453 GND`, `105` segnali/riferimenti, `4 NC`). **ATTENZIONE `AX-5` (HOLD ACQUISTO):** i socket standard JEDEC (`CMM5C1001001A` / `2513067-1`) hanno altezza **`1.00 mm`**, mentre le LPDDR5X Bottom dell'A256S sporgono **`1.13 mm`** (`-0.13 mm` clash!). **VIETATO fresare tasche cieche sull'8L (`P2 VETO`).** Confermare l'MPN del socket alto **`1.69 mm`** nello STEP ufficiale Axera prima dell'acquisto.

### 2.2 Mappa Pin Verificata (Estratto Critico da `a256s-docs/pin_table.md`)

| Gruppo Funzionale | Segnale | Pin LPCAMM2 | Dir / Livello | Uso su `TorusCore-A4` |
| :--- | :--- | :--- | :--- | :--- |
| **PHY0 (Host PCIe x1)** | `RX[0..3]_P/M` | `B16/C16`, `C14/B14`, `B18/C18`, `C20/B20` | `I` Diff | Lane 0 da `PI7C9X3G808GP` TX (lane 1..3 unused) |
| | `TX[0..3]_P/M` | `E14/F14`, `E16/F16`, `F18/E18`, `F20/E20` | `O` Diff | Lane 0 verso `PI7C9X3G808GP` RX (**220 nF su carrier**) |
| | `REFCLK_P/M` | `F22/E22` | `I` Diff | 100 MHz HCSL da clock buffer carrier |
| **PHY1 (AXLink Intra-PCB)** | `RX[0..3]_P/M` | `J20/K20`, `J18/K18`, `J16/K16`, `J14/K14` | `I` Diff | Link diretto `M0<->M1` (`PCB-A`) e `M2<->M3` (`PCB-B`) |
| | `TX[0..3]_P/M` | `N20/M20`, `N18/M18`, `M16/N16`, `M14/N14` | `O` Diff | **220 nF 0201 su carrier** lato TX |
| | `REFCLK_P/M` | `N12/M12` | `I` Diff | 100 MHz HCSL da clock buffer carrier |
| **PHY2 (AXLink Inter-PCB / Bridge)** | `RX[0..3]_P/M` | `J38/K38`, `K40/J40`, `K42/J42`, `J44/K44` | `I` Diff | `M0<->M2` via `J_INT2`; `M1->J_BRIDGE_A`; `M3->J_BRIDGE_B` |
| | `TX[0..3]_P/M` | `M38/N38`, `M40/N40`, `N42/M42`, `N44/M44` | `O` Diff | **220 nF 0201 su carrier** lato TX |
| | `REFCLK_P/M` | `J36/K36` | `I` Diff | 100 MHz HCSL da clock buffer carrier |
| **PHY3 (Boot NVMe x1)** | `RX0_P/M`, `TX0_P/M` | `E41/F41`, `E43/F43` | `I/O` Diff | Slot M.2 2230 NVMe locale (PCIe 3.0 x1, **220 nF** su TX) |
| | `REFCLK_P/M` | `E45/F45` | `I` Diff | 100 MHz HCSL da clock buffer carrier |
| **USB 2.0 (Recovery)** | `USB_DP`, `USB_DM` | `M1`, `L1` | `I/O` 3.3 V | Mux USB 2.0 verso porta debug USB-C sul bracket |
| **Controllo / Reset / Boot** | `SYS_RSTN` | `L34` | `I` 1.8 V (G1) | Open-drain da MCU gestione (pull-up interno 4.7 kOhm) |
| | `GPIO1_A10` (`RST_N_OUT`) | `F39` | `O` 1.8 V (G1) | Reset verso NVMe locale (via level-shifter 1.8->3.3 V) |
| | `BOOTMODE[3:0]` | `L31, M31, N31, L30` | `I` 1.8 V (G1) | Default float (usa 47 kOhm interni), nessun pad sulla carrier (`D-45`) |
| | `BOOT_MODE4` | `N33` | `I` 1.8 V (G1) | Open-drain da MCU (basso al reset = download USB/UART) |
| | `GPIO1_A05`, `GPIO1_A02` | `M34`, `M33` | `I/O` 3.3 V (G0) | Non collegati (`D-45`) |
| **Debug / Gestione** | `UART0_TXD`, `UART0_RXD` | `J24` (`GPIO0_A22`), `N4` (`GPIO0_A23`) | `I/O` 3.3 V (G4) | Console seriale verso MCU gestione / mux debug |
| | `I2C0_SCL`, `I2C0_SDA` | `K26` (`GPIO0_A00`), `K27` (`GPIO0_A01`) | `I/O` 3.3 V (G3) | Pull-up locali a `VDDIO_G3`; collegato a `I2C1` tramite `U_I2C_MUX_SOM_A/B` (`D-43`) |
| **Riferimenti IO (Anti-Backfeed)** | `VDDIO_G4`, `G3`, `1V8`, `G0` | `P26`, `P27`, `P28`, `P29` | `P` Ref Out | **Solo riferimento** per pull-up e lato SOM di level-shifter |

### 2.3 Regole Tassative della Carrier per A256S

1. **AC-Coupling su carrier (solo TX):** il modulo A256S **non** contiene condensatori di disaccoppiamento AC sulle linee `PHY0..PHY3`. Ogni linea `TX` uscente dal modulo deve avere in serie un condensatore **`220 nF` 0201** (`X5R/X7R`, low-ESL, con void sul piano di riferimento sotto i pad) posizionato vicino al connettore. Non duplicare condensatori sul lato `RX` (ci pensa il lato `TX` del peer).
2. **Clock 100 MHz esterno obbligatorio:** il modulo **non** ha oscillatori PCIe interni. Ogni PHY attiva (`PHY0..PHY3`) deve ricevere un clock differenziale 100 MHz HCSL dalla carrier.
3. **Protezione anti-backfeed (`VDDIO_*`):** tutti i resistori di pull-up e il lato SOM dei traslatori di livello devono essere riferiti esclusivamente a `VDDIO_1V8` (`P28`), `VDDIO_G0` (`P29`), `VDDIO_G3` (`P27`) o `VDDIO_G4` (`P26`). Collegarli ai rail 3.3 V / 1.8 V della carrier causerebbe corrente di backfeed attraverso i diodi ESD del SoC durante il power-up, corrompendo il campionamento dei `BOOTMODE`.
4. **Distribuzione 5 V uniforme:** tutti gli **82 pin `VSYS_5V0`** e i **453 pin `GND`** devono essere collegati uniformemente ai piani di potenza/massa della carrier tramite array di via termici/potenza.

---

## 3. Switch PCIe Zero-NDA e Interfaccia Host (`Diodes PI7C9X3G808GPCHFCEX`)

### 3.1 Scelta dello Switch (Zero NDA, Basso Costo, In Stock)

- **Part Number Bloccato (`D-12`):** Diodes Incorporated **`PI7C9X3G808GPCHFCEX`** (PCIe 3.1 Gen 3, 8 porte / 8 lane, package **`196-HFCBGA 15 x 15 mm`**, consumo tipico **`2.9 W` @ `80 C`**, alimentazione **`0.95 V` + `1.8 V`**, buffer clock Gen 3 integrato con supporto CC/SRNS/SRIS, latenza `< 150 ns`, ECC/AER/DPC, `I2C/SMBus/SPI/JTAG`, datasheet pubblico **`DS43471`**, **ZERO NDA**, ~$50-$55, ~460 pz in stock DigiKey). Usare solo il suffisso attivo **`CHFCEX`** (NON l'EOL `BHFCEX`).

### 3.2 Allocazione dei Lane dello Switch (`8 / 8`)

| Porta / Funzione | Lane (`PI7C9X3G808GPCHFCEX`) | Note |
| :--- | :---: | :--- |
| **Upstream Host** (edge finger PCIe x16) | **4** (`Lanes 0..3`, `~3.4..3.5 GB/s`) | Satura al 100% uno slot PCIe 3.0 x4 del chipset |
| **Downstream `M0.PHY0`** (`PCB-A`, diretto) | **1** | PCIe Gen 3 x1 (~900 MB/s) |
| **Downstream `M1.PHY0`** (`PCB-A`, diretto) | **1** | PCIe Gen 3 x1 (~900 MB/s) |
| **Downstream `M2.PHY0`** (`PCB-B`, via `J_INT1`) | **1** | PCIe Gen 3 x1 attraverso il ponticello |
| **Downstream `M3.PHY0`** (`PCB-B`, via `J_INT1`) | **1** | PCIe Gen 3 x1 attraverso il ponticello |
| **Totale lane utilizzati** | **8 / 8** | 0 lane sprecati; M.2 2280 aux opzionale rimosso |

### 3.3 Circuito di Supporto `PI7C9X3G808GP`

- **Configurazione e debug:** interfaccia **`I2C/SMBus/SPI/JTAG`** (`[VERIFY strapping/EEPROM esatti dal PDF pubblico DS43471]`).
- **Alimentazione:** piccoli buck sincroni locali da `+12V_SLOT` per **`0.95 V` core + `1.8 V` I/O** (`~2.9 W` tipici, `~6.0 W` cont / `~9.0 W` pk totali inclusi clock/MCU; protetti da eFuse `2 A / 4 A`, nessun dissipatore alto da 25 mm necessario).
- **Compatibilita con host datati (riferimento test: PC con chipset Z370):**
  - In due slot PCIe 3.0 x4 dal chipset Z370, al passo esatto di `40.64 mm`: lo switch fa training automatico a **PCIe 3.0 x4** ed enumera tutti i 4 moduli A256S senza bifurcation dal BIOS.

---

## 4. Interconnessione Inter-Nodo (AXLink 1.0 Ring + Ponte 1 TB)

### 4.1 Mappa Topologica a 0 Mux Attivi (2 Innesti Max a 32 GT/s)

Per rispettare con ampio margine il budget di insertion loss a **32 GT/s (Nyquist 16 GHz)** senza retimer ne mux attivi, i due capi apribili del Ring escono **direttamente dal proprio PCB** su contatti a pettine sul bordo superiore, che entrano nelle prese del ponticello:

| Link | Endpoint A | Endpoint B | Mezzo fisico | Lunghezza / Innesti |
| :--- | :--- | :--- | :--- | :--- |
| **Intra-A** | `M0.PHY1` (`PCB-A`) | `M1.PHY1` (`PCB-A`) | Tracce dirette su `PCB-A` | ~35-45 mm / 0 mates |
| **Intra-B** | `M2.PHY1` (`PCB-B`) | `M3.PHY1` (`PCB-B`) | Tracce dirette su `PCB-B` | ~35-45 mm / 0 mates |
| **Inter-Piano AXLink** | `M0.PHY2` (`PCB-A`) | `M2.PHY2` (`PCB-B`) | Ponticello, stazione `J_INT2` | ~27..36 mm / 2 innesti |
| **Inter-Piano PCIe** | `PI7C9X3G808GP` (`PCB-A`) | `M2.PHY0`, `M3.PHY0` (`PCB-B`) | Ponticello, stazione `J_INT1` | ~27..36 mm / 2 innesti (Gen 3) |
| **Porta Bridge A** | `M1.PHY2` (`PCB-A`) | `J_BRIDGE_A` (bordo sup. `PCB-A`) | Tracce corte su `PCB-A` | ~25 mm |
| **Porta Bridge B** | `M3.PHY2` (`PCB-B`) | `J_BRIDGE_B` (bordo sup. `PCB-B`) | Tracce corte su `PCB-B` | ~25 mm |

- **Modalita Scheda Singola (`TorusCore-A4`, 4 nodi, fino a 512 GB):**
  - Si innesta **`TorusBridge_A4`**, che unisce anche `J_BRIDGE_A` e `J_BRIDGE_B` con scambio TX->RX.
  - Ciclo chiuso risultante (4 nodi): **`M0 - M1 - M3 - M2 - M0`** (ciclo hamiltoniano esatto, diametro 2 hop).
- **Modalita Doppia Scheda (`TorusCore-A8`, 8 nodi, fino a 1 TB):**
  - Si tolgono i due `TorusBridge_A4` e si innesta un solo **`TorusBridge_A8`** su entrambe le schede (scambio TX->RX):
    - Ponte 1: `J_BRIDGE_A` (Scheda 0) `<->` `J_BRIDGE_A` (Scheda 1) (`M1_c0 <-> M1_c1`)
    - Ponte 2: `J_BRIDGE_B` (Scheda 0) `<->` `J_BRIDGE_B` (Scheda 1) (`M3_c0 <-> M3_c1`)
  - Ciclo chiuso risultante (8 nodi): **`M0_c0 - M1_c0 - M1_c1 - M0_c1 - M2_c1 - M3_c1 - M3_c0 - M2_c0 - M0_c0`** (ciclo hamiltoniano esatto su 8 nodi, diametro 4 hop, banda di bisezione `2 x 16 = 32 GB/s` per direzione tra le due schede).
- **Rilevamento presenza ponte:** i pin `PRSNT_N` / `SB` di `J_BRIDGE_A` e `J_BRIDGE_B` informano l'MCU di gestione se e montato il ponticello A4 (1 scheda) o A8 (2 schede).

> **Nota Rev. 1.6 (`D-30`, `D-31`):** il laminato e ora Nan Ya `NP-175F` e le finestre sotto i SOM sono approvate. Le due fasce Tier A/B e le lunghezze da `60 mm` qui sotto sono storici, come i connettori MCIO e il cavo twinax della tabella: i valori attuali sono in `DESIGN_SPEC.md` 3.1 e 3.3.

### 4.2 Budget di Insertion Loss a 16 GHz (Link Piu Lungo: `M1_c0 <-> M1_c1` e `M3_c0 <-> M3_c1`, 60 mm PCB Totali)

| Tratto | Tier A: `S1000-2M` (Rev-1 Low-Cost) | Tier B: `FR408HR` / `TU-872SLK` (Prod) | Note |
| :--- | :---: | :---: | :--- |
| Package TX + RX (`AX8860P`) | ~7.0 dB | ~7.0 dB | `[VERIFY su modello IBIS-AMI / S-param Axera]` |
| 2x transizioni socket LPCAMM2 | ~3.0 dB | ~3.0 dB | `[VERIFY S21 connettore LPCAMM2 @ 16 GHz]` |
| Tracce PCB carrier (60 mm max totali, `L6` stubless) | **~5.4 dB** (`0.090 dB/mm`) | **~3.6 dB** (`0.060 dB/mm`) | Stack-up 8L unificato `JLC08161H-3313` (`D-14`) |
| 2x accoppiamenti MCIO 4i (SFF-TA-1016) | ~2.4 dB | ~2.4 dB | `~1.2 dB` per mate certificato Gen 5/6 |
| Cavo twinax MCIO 4i (80 mm, 30 AWG) | ~1.4 dB | ~1.4 dB | `~17 dB/m` @ 16 GHz |
| 1x condensatore AC 220 nF 0201 + via | ~1.2 dB | ~1.2 dB | Con void GND ottimizzato |
| **Totale stimato end-to-end** | **~20.4 dB** (**+7.6 dB** vs 28 dB C2C) | **~18.6 dB** (**+9.4 dB** vs 28 dB C2C) | **>= 15.6..17.4 dB** vs 36 dB PCIe 5.0 |

*(Il link PCIe Gen 3 `J_INT1` a `4.0 GHz` Nyquist totalizza `~9.8 dB`, ben sotto il limite di `22 dB`. Ogni link a 32 GT/s nell'intero sistema a 8 nodi ha al massimo **2 connettori MCIO** e **60 mm** di tracce PCB totali.)*

---

## 5. Architettura di Alimentazione

### 5.1 Ingresso e Isolamento Domini

- **Ingresso ausiliario principale (`J_PWR_AUX`):** 1x connettore **`12V-2x6` (PCIe CEM 5.1)**, 300 W continui. **Attenzione P1 (sicurezza):** sul lato scheda `SENSE0` e `SENSE1` sono **ingressi** pilotati dal cavo PSU (tirati su a `3.3V_STBY` con `10 kOhm`, letti da `U_MCU` che abilita gli eFuse solo se e rilevato un cavo `>= 300 W`; mai collegare `SENSE0` fisso a GND). Alternativa meccanica/BOM: 2x Molex 8-pin PCIe (`300 W`).
- **Isolamento rigoroso:** il `+12V_AUX` e il `+12V_SLOT` (edge finger PCIe) **non devono mai essere uniti** (`>= 0.508 mm / 20 mil` tra i due piani su tutti i layer; piano `GND` unificato senza tagli).
  - `+12V_AUX` alimenta i 4 moduli A256S (via buck `12 V -> 5 V`), gli SSD NVMe locali e le ventole (`L1 1 oz + L8 1 oz + L5 0.5 oz = 2.5 oz` paralleli, `20 mm`, `0.20 mOhm`, `6.26 mV @ 31 A` pk, `< 2 C` rise).
  - `+12V_SLOT` (e `3.3V_AUX` dallo slot) alimenta logica carrier (`U_MCU`), clock buffer e switch `PI7C9X3G808GP` (`2.9 W` tip.) via eFuse dedicato `2 A / 4 A` (`~6 W` cont / `~9 W` pk, ampiamente entro il limite slot legacy 25 W).
- **Protezione e soft-start:** due eFuse **`>= 25 A`** (es. `TPS25985` / `TPS25990` / doppio `TPS25982` in parallelo per ramo; un singolo `TPS25982` da 15 A non basta al corner `V_IN,min = 11.04 V` dove il picco tocca `15.88 A`), abilitati in sequenza sfalsata (`50 ms`, soft-start `>= 10 ms`). Aggiungere TVS `15 V` (`SMDJ15A`) + condensatori bulk smorzati (`2x 220..330 uF 25 V` per PCB) per overshoot hot-plug e stabilita Middlebrook (`|Z_out| < 0.378 Ohm`).

### 5.2 Conversione PoL `12 V -> 5.0 V` (4 Canali) e `12 V -> 3.3 V` (2 Canali)

Per rispettare il requisito Axera (**>= 15 A @ 5 V per modulo**, max continuo 10 A = 50 W) evitando cadute ohmiche su piste lunghe a 5 V:
- **1 buck sincrono dedicato `12 V -> 5.0 V` da 20 A** posizionato a `< 10 mm` dagli 82 pin `VSYS_5V0` di **ciascun** socket LPCAMM2 (2 buck su `PCB-A`, 2 buck su `PCB-B`), con interleaving di fase `180 deg` (`M0/M1`, `M2/M3`).
- **2 buck sincroni `12 V -> 3.3 V` da 6 A** (1 su `PCB-A` per 2x M.2 2230 + ventole; 1 su `PCB-B` per 2x M.2 2230 + `U_CLK_B`).
- **Candidati PoL 20 A:** TI **`TPS548B28`** (20 A, 4.5-18 V input) oppure MPS **`MP8796`** / **`MPQ8633B`** `[VERIFY efficienza, interleaving SYNC, ripple < 50 mVpp e risposta al gradino di carico 0->15 A]`.
- **Trasferimento `12 V` da `PCB-A` a `PCB-B` (`J_PWR_INT`):** connettore/cavo **6-pin `>= 25 A`** (`3x +12V, 3x GND`, 16 AWG corto e twistato, es. **Micro-Fit+ 6-pin** `<= 10 mm` Z). Carico `PCB-B` completo (2x A256S + 2x M.2 2230 + `U_CLK_B`): `115.5 W` cont (`10.46 A @ 11.04 V`) / `171.3 W` pk (`15.52 A @ 11.04 V`, SF `61%`).

### 5.3 Budget Elettrico Complessivo (`TorusCore-A4`)

| Carico | Potenza tipica | Potenza max continua | Picco progetto (transient) | Rail |
| :--- | :---: | :---: | :---: | :--- |
| 4x Axera A256S (`4 x 40 W` tip / `50 W` max) | 160 W | 200 W | 300 W (15 A x 4 @ 5 V) | `+12V_AUX` -> 4x `5.0 V` |
| Perdite 4x buck `12 V -> 5 V` (~93% eff.) | 12 W | 15 W | 23 W | `+12V_AUX` |
| 4x M.2 2230 NVMe (`PHY3`) + ventole | 8 W | 12 W | 16 W | `+12V_AUX` -> `3.3 V` |
| `PI7C9X3G808GP` (`2.9 W`) + clock + MCU | 6 W | 6 W | 9 W | `+12V_SLOT` |
| **Totale scheda `TorusCore-A4`** | **~186 W** | **~229..233 W** *(~220 W nom)* | **~348 W (breve)** | `<= 300 W` continuo AUX |

---

## 6. Clock, Reset, Boot e Gestione

### 6.1 Albero di Clock 100 MHz (Domini Separati PCIe Gen 5 Low-Jitter)

Per rispettare il limite di jitter **PCIe Gen 5 (`<= 150 fs RMS`)** su AXLink 32 GT/s anche con schede madri datate PCIe 3.0 (il cui REFCLK puo arrivare a `<= 1000 fs RMS` con SSC):
- **Dominio A (Host Common Clock):** clock 100 MHz HCSL dallo slot PCIe host -> `PI7C9X3G808GP` (buffer Gen 3 integrato) + `M0..M3 PHY0`.
- **Dominio B (Locale AXLink/NVMe):** oscillatore locale 100 MHz ultra-low-jitter **`<= 80 fs RMS`** (es. `SiT9365`/`Si545`) -> `M0..M3 PHY1/2/3` (`[VERIFY supporto REFCLK indipendenti per-PHY / SRIS su AX8860P]`). Jitter in cascata su `PCB-B`: **`92.5 fs RMS <= 150 fs`**.
- **Fanout `PCB-A` (`U_CLK_A`) e `PCB-B` (`U_CLK_B`):** usare **buffer 1:12 `85 Ohm` LP-HCSL** su **entrambe** le schede (riuso BOM + uscite di riserva per misure jitter) con filtri VDD LC smorzati e accoppiamento AC (`100 nF 0402`) sul feed `REFCLK` in `J_INT1` per evitare backfeed cross-domain.

### 6.2 Boot dei Moduli (32/64 GB e 128 GB) e Recovery

- **Varianti 32 GB / 64 GB:** boot diretto da eMMC interna (nessun override necessario sui `BOOTMODE`).
- **Variante 128 GB (senza eMMC, solo 16 MB QSPI NOR):**
  - Ogni modulo dispone di uno slot **M.2 2230 (Key M, PCIe 3.0 x1)** collegato al proprio **`PHY3`** (`PCIE3_USB3_USXGMII`, ~900 MB/s per modulo = ~3.6 GB/s aggregati su A4, ~7.2 GB/s su A8).
  - Questo permette di avviare l'OS locale e conservare i pesi dei modelli direttamente sui moduli senza sacrificare nessuna delle 3 porte PCIe 5.0/AXLink e senza dipendere dalla banda PCIe della scheda madre host. `[VERIFY con Axera che BootROM/U-Boot della variante 128 GB supporti il boot NVMe su PHY3]`.
- **Override Boot Strap:** requisito rimosso (`D-45`). I soli resistori non danno un link x8 funzionante; i moduli usano le impostazioni predefinite.
- **Flashing / Recovery:** l'MCU di gestione puo forzare `BOOT_MODE4` (`N33`) a `0` al rilascio di `SYS_RSTN` (`L34`) e instradare la porta `USB_DP/DM` (`M1/L1`) del modulo selezionato verso la porta **USB-C di servizio sul bracket** (via mux USB 2.0 4:1, es. `TS3USB3000` / `FSUSB74`).

### 6.3 Microcontroller di Gestione (`U_MCU`, es. STM32G0 / RP2040)

- Alimentato da `3.3V_STBY` (dallo slot PCIe), **totalmente fuori dal data path**.
- Funzioni: sequenza di abilitazione eFuse (`PCB-A` poi `PCB-B`), monitoraggio `PGOOD` dei 4 buck 5 V e dello Switchtec, lettura telemetria/temperature via I2C (con isolatori/level-shifter riferiti a `VDDIO_G3`), controllo `SYS_RSTN` e `BOOT_MODE4`, mux `UART0` dei 4 moduli verso l'MCU (la porta USB-C porta solo il recovery USB 2.0), controllo PWM ventole con **fail-safe a 100% di velocita** se l'MCU va in fault o reset, rilevamento `TorusLoop-A4` vs `TorusBridge-A8`.

---

## 7. Meccanica e Termica (PCIe FHFL Dual-Slot Sandwich)

### 7.1 Budget Dimensionale XY (`PCB-A`: `312.00 x 111.15 mm`, `PCB-B`: `245.00 x 99.00 mm`)

- **Asse Y (`111.15 mm`):** `0..12 mm` keep-out finger PCIe x16; `12..90 mm` moduli A256S (`78 mm`, connettore LPCAMM2 in alto); `90..111.15 mm` (`21.15 mm`) per PoL 20 A (`< 10 mm` da `VSYS_5V0`), `J_INT1`, `J_INT2` e `J_BRIDGE_A/B` con keep-out orizzontale **`>= 15.0 mm`** tra nodi SW/induttori buck e contatti a 32 GT/s (P3 EMC > P4 Power).
- **Asse X (`312.00 mm`):**
  - `0.51..25.00 mm` (`Y = 70..105 mm`): zona I/O pulita bracket USB-C + ESD `<= 1 pF` + CM choke `90 Ohm` + `CHASSIS_GND` + `U_MCU` + mux (`>= 45 mm` da `U_CLK_A`).
  - `28.00..63.00 mm`: **`PI7C9X3G808GPCHFCEX` (`15 x 15 mm`, `196-HFCBGA`, `2.9 W`, nessun dissipatore 25 mm)**, `U_CLK_A` + XO locale `<= 80 fs`.
  - `65.00..227.00 mm`: `M0` (`78 mm`) + `6 mm` gap + `M1` (`78 mm`). Contatti a pettine sul bordo superiore, uguali sulle due schede: **`J_INT1` a `X = 77 mm`**, **`J_INT2` a `X = 125.25 mm`**, **`J_BRIDGE` a `X = 195 mm`**, gestione a `X = 244 mm`.
  - `229.00..312.00 mm`: 2x M.2 2230 (fascia bassa; M.2 2280 aux rimosso), `J_PWR_AUX` (`12V-2x6`), dual eFuse `>= 25 A`, `J_PWR_INT` (6-pin `>= 25 A`), `3.3 V 6 A` buck (fascia alta).
- **`PCB-B` (`245.00 x 99.00 mm`):** allineato a `X_global = 63..308 mm`, `Y_global = 11..110 mm` (`>= 1.50 mm` keep-out su `M2`), con **scasso angolare `Z_B4_KO`** (`X_B = 212..245`, `Y_B = 48..99 mm`) per liberare `12V-2x6`, e `J_INT1_B` / `J_INT2_B` affacciati ai corrispondenti su `PCB-A`.

### 7.2 Budget Spessore Z (PCIe CEM Dual-Slot: `34.79 mm` primario / `2.67 mm` secondario)

| Elemento | Spessore (mm) | Note |
| :--- | :---: | :--- |
| Lato secondario `PCB-A` (backplate rigido + viti testa ribassata LPCAMM2) | `<= 2.50` | Rispetta il limite CEM `2.67 mm` (sotto BGA solo `0402/0201 <= 0.55 mm`) |
| `PCB-A` | `1.60` | **`1.57 +/- 0.13 mm`** PCIe CEM sui finger |
| Moduli `M0, M1` fino alla superficie SoC AX8860 (`1.69` socket + `1.60` PCB + `2.00` SoC) | `5.29` | Tasca induttori **`>= 3.80 mm`** (+ liner Kapton) per luce `0.96 mm` sugli induttori `8.13 mm` |
| **Camera dissipatore condiviso centrale** (vapor chamber longitudinale + alette `96 mm`) | **`17.80`** | Margine Z nominale **`1.41 mm`** vs `34.79 mm` CEM (mantiene `10.20 mm` tra le tasche opposte) |
| Moduli `M2, M3` capovolti fino al SoC | `5.29` | Tasca induttori **`>= 3.80 mm`** |
| `PCB-B` | `1.60` | `1.60 +/- 0.13 mm` |
| Stiffener / backplate esterno `PCB-B` + viti LPCAMM2 | `1.80` | Bonding 0V multipunto (6-8 punti tramite finestre sul Kapton) |
| **Totale lato primario** | **`33.38 mm`** | **`1.41 mm` margine sotto `34.79 mm` Dual-Slot CEM (passo `40.64 mm`)** |

- **Keep-out sotto A256S:** ogni A256S ha **4 package LPDDR5X sul lato Bottom** sporgenti `1.13 mm` (entro il gap `1.69 mm` del socket). Sulla carrier sotto l'impronta DRAM del SOM non vanno piazzati componenti alti (solo piano GND + pad termico soffice opzionale verso il PCB).
- **Rigidita meccanica:** il socket LPCAMM2 e a compressione su 5 viti per modulo; entrambi i PCB richiedono **backplate metallici rigidi** (con foglio isolante Kapton/Formex e finestre conduttive ai 6-8 boss di massa per evitare radiatori flottanti EMC).

### 7.3 Budget Termico (`~220 W` Nom / `233 W` Max, `T_TTPmax = 80 C`)

- Considerando preriscaldamento aria seriale (`M1+M3` a monte di `M0+M2`) e salto termico TIM (`+4.1 C` @ 50 W):
  - **Obiettivo dissipatore centrale:** **`R_th,sa <= 0.125 C/W`** (target `<= 0.115 C/W`, `T_amb = 45 C`, `25..30 CFM`, `20..30 mmH2O`) mediante **vapor chamber longitudinale** + alette skived copper larghe `96 mm` -> `T_TTP ~ 74.1 C <= 80 C`.
  - **Switch `PI7C9X3G808GP` (`2.9 W`):** dissipatore passivo low-profile / spreading rame su PCB (nessun dissipatore alto da 25 mm).
  - **Raffreddamento 4x buck 20 A:** gap-pad termico verso estensione coldplate (`R_th,JA,eff <= 12 C/W`, `T_j <= 96 C`).
  - **Altitudine massima:** `2000 m` (derating flusso aria `+25%`).

---

## 8. Stackup PCB Unificato 8-Layer a Costo Minimo (`D-14, D-15, D-17`)

Tutti i dettagli normativi sono bloccati in **`DESIGN_SPEC.md` (Sezioni 2, 3, 4)**:
- **Unico stack-up 8-layer `JLC08161H-3313` condiviso da `PCB-A` e `PCB-B` (`1.574 mm` Cu+diel, PCB 100% piatto senza tasche fresate):** `L1 (1 oz) - L2 (GND1/0.5 oz) - L3 (Gen 3 + REFCLK + patch GND per 0201) - L4 (PWR1 + solid GND) - L5 (PWR2 + solid GND) - L6 (STUBLESS 32 GT/s PHY2 + planare PHY1 TX/RX + guardia 0.50 mm) - L7 (GND2/0.5 oz) - L8 (Bot GND + busbar +12V_AUX 1 oz sud)`.
- **Laminato a due fasce (`D-17`, superato da `D-30`: Nan Ya `NP-175F`):**
  - **Tier A (`S1000-2M` / `IT-180A`, pool standard JLCPCB 8L):** **SOLO prototipi Rev-1 con rischio accettato** (`-20.5 dB` nom / `-21.5 dB` WC @ 16 GHz, `+6.5..+7.5 dB` margine vs 28 dB C2C; `SDD11 = -20.5 dB` linea finita `+/-10%`; coupon VNA Delta-L obbligatorio).
  - **Tier B (`FR408HR` / `TU-872SLK`, `Dk ~ 3.68`):** **OBBLIGATORIO per produzione** (`-18.2..-18.7 dB`, `+9.3..+9.8 dB`). Stessa topologia ma **richiede ricalcolo larghezza piste (`W ~ 0.145..0.155 mm`) e nuovi Gerber**.
- **Busbar `+12V_AUX` rinforzato su `L8` (`1 oz`, `>= 20..30 mm`, `Y = 20..55 mm`):** indispensabile sui `180 mm` (`L5 0.5 oz` da solo fa `202 mV` drop; `L8 + L5` fa `61 mV` pk / `0.43 W` cont lasciando `L5` 100% `GND` sotto `L6`).
- **100% ZERO-BACKDRILL target + patch `0201` su `L3`:** `L6` ha stub naturale `0.250 mm` (`131.9 GHz` caricato); `PHY1` planare su `L6` porta il backdrill a **ZERO su entrambi i PCB**. I condensatori `220 nF 0201` usano void `L2` + **patch `GND` su `L3`** (`h_eff = 0.215 mm`, `~85-88 Ohm`, mai verso `L4`).
- **BOM carrier verificato (`docs/bom_carrier_a4.md`):** **`$337.47/scheda`** (Tier A elettronica + PCB 8L; `$325.35` con alt. P5 `TPS548B28`/`LM5069`), inclusi **`STM32G030C8T6`**, **`AK7HBF1 + 2x RC19008A` (`85.9 fs`)**, **6x MCIO 4i Right-Angle**, **`MP8796` + choke DM**, **`TPS259850RQPR` + `SMDJ14A`**, **`TPS566238` FCCM**, dissipatore switch **`15x15x10 mm` (`$0.80`)**. Alette dissipatore centrale sagomate `<= 78 mm` nelle zone MCIO.

---

## 9. Stack Software e Compatibilita

- **Zero RTL / zero driver kernel custom da scrivere da zero:** i moduli A256S eseguono Linux ARM64 e lo stack ufficiale Axera (`AXCL` host runtime, `ax-llm`, integrazioni **vLLM / SGLang / PyTorch / ONNX**).
- **Gestione di 2 schede (`TorusCore-A8`, 1 TB):**
  - **Modalita primaria (AXLink 8 nodi):** 1 dominio unico `TP=8` sul Ring continuo via `TorusBridge-A8` (`[VERIFY supporto 8 nodi in SDK Axera a Gate 0]`).
  - **Modalita fallback garantita (se AXLink limita a 4 nodi/dominio):** 2 domini indipendenti `TP=4` su AXLink intra-scheda + **`PP=2` (Pipeline Parallelism)** via PCIe tra Scheda 0 e Scheda 1 (`< 0.2%` overhead decode, `< 1.5%` prefill 8k). Funziona fin dal giorno 1 anche su motherboard PCIe 3.0 x4.
- **Host con poca RAM (es. 24 GB su PC di sviluppo):** caricamento pesi mediante streaming a blocchi dal disco host oppure direttamente dagli SSD NVMe locali su `PHY3` dei moduli.

---

## 10. Gate di Verifica e Registro Rischi

Nessun PCB viene mandato in fabbricazione prima di chiudere **G0, G1 e G2**.

| Gate | Condizione di superamento |
| :--- | :--- |
| **G0 Vendor & Fab** | Risposte scritte da Axera (`AX-1..AX-4` + verifica quota STEP LPCAMM2 e prezzo A256S), ingestion PDF pubblico **`DS43471`** (`PI7C9X3G808GPCHFCEX`) e quotazione 8L `JLC08161H-3313` (`FAB-1/FAB-2`). *(`MC-1..MC-5` Microchip chiusi/superati da `D-12`.)* |
| **G1 Eval A256S** | Test su 1-2 devkit Axera A256S: misura banda LPDDR5X, test boot 128 GB, verifica AXLink 1.0 tra 2 (e idealmente 4) moduli, validazione stime decode/prefill |
| **G2 Eval Switch Gen 3** | Test di una scheda eval **`PI7C9X3G808GP`** su un host con chipset Z370 (slot PCIe 3.0 x4) e su un host PCIe Gen 4/5: enumerazione 4 endpoint e misura DMA/P2P |
| **G3 Freeze Schemi & PCB** | ERC/DRC a 0 errori su `PCB-A` e `PCB-B` (8L unificato), tutti i tag `[VERIFY]` chiusi, simulazione SI canali 32 GT/s (IBIS-AMI `S1000-2M` vs `FR408HR`) e termica Dual-Slot a `~220 W`, DFM fab approvato |
| **G4 Bring-Up `PCB-A`** | Avvio `PCB-A` da solo con 2 moduli (`M0, M1`, 256 GB): stabilita 5 V sotto carico 15 A, enumerazione `PI7C9X3G808GP`, AXLink `M0<->M1` error-free 24 h |
| **G5 Prototipo `TorusCore-A4`** | Assieme sandwich completo (`PCB-A` + `PCB-B` + `TorusLoop-A4`, 4 moduli, 512 GB): test termico 24 h (`T_TTP <= 80 C`), benchmark LLM 512 GB |
| **G6 Sistema `TorusCore-A8`** | 2 schede accoppiate con `TorusBridge-A8` (8 moduli, 1 TB) su un host Z370 e su workstation Gen 4/5: validazione 1 TB continuo (Ring 8 nodi o `2x TP=4 + PP=2`) |

### 10.1 Rischi Principali e Mitigazioni

1. **Limite software AXLink 1.0 a 4 nodi per dominio:** mitigato dal piano B integrato (`2x TP=4` intra-scheda + `PP=2` via `PI7C9X3G808GP`), che mantiene `< 0.2%` overhead decode su modelli da 1 TB.
2. **Incompatibilita tra PCIe EP x1/x4 su `PHY0` e AXLink su `PHY1`:** da chiarire tassativamente a G0 prima del layout. Fallback in caso di blocco hardware `PHY0+PHY1`: usare `PHY3` PCIe 3.0 x1 verso `PI7C9X3G808GP` liberando tutte e 3 le porte PCIe 5.0 per un Cubo 3D `Q_3` puro.
3. **Boot della variante 128 GB senza eMMC:** se `PHY3` (PCIe 3.0 x1) non fosse bootabile da BootROM/U-Boot, servirebbe boot da rete/host via QSPI NOR+PCIe oppure variante 64 GB (eMMC) per i prototipi iniziali.
4. **Margine SI 32 GT/s su FR-4 High-Tg (`S1000-2M`):** mitigato dalle tracce corte `<= 60 mm` totali (`-20.4 dB`, `+7.6 dB` margine) + `10 deg` weave + verifica IBIS-AMI pre-G4; opzione drop-in immediata a **Tier B (`FR408HR` / `TU-872SLK`)** sugli stessi Gerber (`+9.4 dB` margine).
5. **Costo dei moduli A256S da 128 GB:** il costo della LPDDR5X domina il BOM finale; la modularita LPCAMM2 (`CMM5C1001001A` / `2513067-1`) permette bring-up con moduli da **32 GB** e upgrade a **128 GB** (512 GB / 1 TB) solo a scheda validata.
