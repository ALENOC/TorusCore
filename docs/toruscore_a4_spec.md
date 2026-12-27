<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# TorusCore-A4 / TorusCore-A8 (TCA-4M / TCA-8M): Specifica Ingegneristica Completa, Rev. 1.0

- **Obiettivo, in ordine di priorita:** massima capacita RAM su scheda PCIe standard, massima banda di memoria e potenza di calcolo (prefill + decode), compatibilita universale con schede madri datate (senza PCIe bifurcation, es. PCIe 3.0 x4) e moderne, basso costo di sviluppo/NRE tramite moduli pre-integrati.
- **Architettura:** carrier PCIe FHFL Dual-Slot a sandwich (`PCB-A` + `PCB-B`) per **4 moduli Axera A256S (AX8860P SOM)** con switch PCIe Gen 4 Microchip (`PM40028` / `PM40036` pin-compatibile) e **Ring AXLink 1.0 a 32 GT/s** apribile su bordo superiore per accoppiare **2 schede insieme fino a 1 TB (`TorusCore-A8`)**.
- **Stato:** baseline di fattibilita per Gate 0 / progettazione preliminare, **NON rilasciata per fabbricazione PCB**.
- **Sostituisce:** intera linea FPGA Agilex 5 (Rev. 5.2, 5.3, 6.0), archiviata in `old/`.
- **Razionale decisioni:** `docs/decisions_a4.md`. **Verifiche numeriche:** `docs/calc/check_a4.py`. **Verifiche vendor Gate 0:** `docs/gate0_vendor_checklist.md`.
- **Convenzione `[VERIFY]`:** marca ogni parametro da confermare su datasheet primario (inclusi documenti sotto NDA Microchip/Axera), su scheda di valutazione o in simulazione prima del freeze dello schematico. Chiudere un tag solo citando documento, revisione e pagina (o report di misura).

---

## 1. Architettura di Sistema

Una scheda **`TorusCore-A4`** integra **4 moduli Axera A256S** (`M0..M3`) in un formato **PCIe CEM FHFL Dual-Slot (`312.00 x 111.15 x 34.8 mm`)** mediante una struttura a **sandwich a 2 PCB tutti dal lato primario** (`PCB-A` e `PCB-B`), con dissipatore condiviso al centro.

- **Piano dati Host / Control Plane:** uno switch PCIe Gen 4 **Microchip Switchtec PFX** (`PM40028B1-F3EI` default 28 lane; drop-in `PM40036B1-F3EI` 36 lane sullo stesso footprint `753-BBGA 29 x 29 mm`) collega lo slot PCIe della scheda madre ai 4 moduli (`PHY0`, `4 x4` downstream). In questo modo la scheda funziona **plug-and-play su qualsiasi PC o server**, incluse schede madri datate prive di PCIe bifurcation e con slot PCIe 3.0 x4 (es. Gigabyte Z370P D3 `PCIEX4_1` / `PCIEX4_2`), senza penalizzare l'inferenza.
- **Piano dati Inter-Nodo (Inferenza TP):** i moduli comunicano direttamente tra loro tramite **AXLink 1.0 a 32 GT/s/lane (`128 Gbps` = `16 GB/s` unidirezionali per porta x4)** su `PHY1` e `PHY2`, **senza attraversare lo switch PCIe ne il bus della scheda madre**.
- **Espansione a 1 TB (`TorusCore-A8`):** due porte `MCIO 4i` sul bordo superiore (`J_BRIDGE_A` su `PCB-A` e `J_BRIDGE_B` su `PCB-B`) espongono i due capi aperti del Ring. Con 1 scheda un jumper passivo (`TorusLoop-A4`) chiude il Ring a 4 nodi; con 2 schede due cavi/bridge passivi (`TorusBridge-A8`) le uniscono in un **Ring continuo a 8 nodi (1 TB)**, con **zero mux attivi** sul percorso a 32 GT/s.

### 1.1 Sottoinsiemi Hardware (4 PCB / Assiemi)

| Assieme | Contenuto principale | Dimensioni / Tipo |
| :--- | :--- | :--- |
| **`TorusCore-A4_Base` (`PCB-A`)** | Carrier PCIe principale: edge finger x16, switch Microchip `PM40028`/`PM40036`, 2x socket LPCAMM2 (`M0, M1`), 2x buck `12 V -> 5 V` (20 A), `12V-2x6` + eFuse, clock tree Gen 5, MCU gestione, 2x M.2 2230 NVMe (`PHY3`), 1x M.2 2280 NVMe opzionale (4 lane libere switch), `J_INT1` (MCIO 8i), `J_INT2` (MCIO 4i), `J_BRIDGE_A` (MCIO 4i) | `312.00 x 111.15 x 1.60 mm`, 10-12 layer ultra-low-loss |
| **`TorusCore-A4_Mezz` (`PCB-B`)** | Mezzanino sandwich capovolto lato primario: 2x socket LPCAMM2 (`M2, M3`), 2x buck `12 V -> 5 V` (20 A), buffer clock 1:8 Gen 5, 2x M.2 2230 NVMe (`PHY3`), `J_INT1_B` (MCIO 8i), `J_INT2_B` (MCIO 4i), `J_BRIDGE_B` (MCIO 4i), ingresso potenza `12 V` da `PCB-A` | `245.00 x 99.00 x 1.60 mm`, 8-10 layer ultra-low-loss |
| **`TorusLoop-A4`** | Jumper passivo corto MCIO 4i (~50 mm) tra `J_BRIDGE_A` e `J_BRIDGE_B` per chiudere il Ring da 4 nodi in configurazione a scheda singola | Cavo twinax 85 Ohm certificato PCIe 5.0 |
| **`TorusBridge-A8`** | Coppia di cavi/bridge passivi MCIO 4i (~60-80 mm, passo Dual-Slot `40.64 mm`) tra Scheda 0 e Scheda 1 (`J_BRIDGE_A0 <-> J_BRIDGE_A1` e `J_BRIDGE_B0 <-> J_BRIDGE_B1`) per chiudere il Ring da 8 nodi | Coppia cavi twinax 85 Ohm certificati PCIe 5.0 (o PCB rigido 4-layer low-loss) |

### 1.2 Configurazioni Supportate

| Configurazione | Moduli A256S | RAM (32 / 64 / 128 GB mod.) | Banda memoria picco | Compute AI (FP4 denso) | TDP tipico / max continuo |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Bring-up `PCB-A` solo** | 2 (`M0, M1`) | 64 / 128 / 256 GB | 546 GB/s | 512 TOPS | ~105 W / ~130 W |
| **`TorusCore-A4` (1 scheda)** | **4 (`M0..M3`)** | **128 / 256 / 512 GB** | **1.092 GB/s** | **1.024 TOPS** | **~195 W / ~235 W** |
| **`TorusCore-A8` (2 schede)** | **8 (`M0..M7`)** | **256 / 512 GB / 1.024 GB (1 TB)** | **2.184 GB/s** | **2.048 TOPS** | **~390 W / ~470 W** |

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

**Impatto di schede madri datate (es. Gigabyte Z370P D3, slot PCIe 3.0 x4):** in inferenza (prefill e decode) il degrado e **< 1%** perche l'All-Reduce avviene interamente su AXLink 1.0 a 32 GT/s. Anche nel piano B (`TP=4` su AXLink + `PP=2` via PCIe 3.0 x4 tra due schede), il trasferimento di un vettore di attivazioni (~16-32 KB/token) richiede ~20-30 us/token. Il solo impatto su host PCIe 3.0 x4 riguarda il caricamento iniziale da disco host (~3.5 GB/s), eliminabile usando gli SSD NVMe locali sui moduli (`PHY3`).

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
- **Connettore LPCAMM2 644-pin:** 14 bank (`A-H`, `J-N`, `P`) x 46 posizioni = 644 pin (`82 VSYS_5V0`, `453 GND`, `105` segnali/riferimenti, `4 NC`: `J26, J28, M30, N30`). `[VERIFY MPN esatto del socket LPCAMM2, footprint CAD e coppia di serraggio viti presso Axera]`.

### 2.2 Mappa Pin Verificata (Estratto Critico da `a256s-docs/pin_table.md`)

| Gruppo Funzionale | Segnale | Pin LPCAMM2 | Dir / Livello | Uso su `TorusCore-A4` |
| :--- | :--- | :--- | :--- | :--- |
| **PHY0 (Host PCIe x4)** | `RX[0..3]_P/M` | `B16/C16`, `C14/B14`, `B18/C18`, `C20/B20` | `I` Diff | Da Switchtec `PM40028` TX (AC-cap lato switch) |
| | `TX[0..3]_P/M` | `E14/F14`, `E16/F16`, `F18/E18`, `F20/E20` | `O` Diff | Verso Switchtec `PM40028` RX (**220 nF su carrier**) |
| | `REFCLK_P/M` | `F22/E22` | `I` Diff | 100 MHz HCSL da clock buffer carrier |
| **PHY1 (AXLink Intra-PCB)** | `RX[0..3]_P/M` | `J20/K20`, `J18/K18`, `J16/K16`, `J14/K14` | `I` Diff | Link diretto `M0<->M1` (`PCB-A`) e `M2<->M3` (`PCB-B`) |
| | `TX[0..3]_P/M` | `N20/M20`, `N18/M18`, `M16/N16`, `M14/N14` | `O` Diff | **220 nF 0201 su carrier** lato TX |
| | `REFCLK_P/M` | `N12/M12` | `I` Diff | 100 MHz HCSL da clock buffer carrier |
| **PHY2 (AXLink Inter-PCB / Bridge)** | `RX[0..3]_P/M` | `J38/K38`, `K40/J40`, `K42/J42`, `J44/K44` | `I` Diff | `M0<->M2` via `J_INT2`; `M1->J_BRIDGE_A`; `M3->J_BRIDGE_B` |
| | `TX[0..3]_P/M` | `M38/N38`, `M40/N40`, `N42/M42`, `N44/M44` | `O` Diff | **220 nF 0201 su carrier** lato TX |
| | `REFCLK_P/M` | `J36/K36` | `I` Diff | 100 MHz HCSL da clock buffer carrier |
| **PHY3 (Boot NVMe x1)** | `RX0_P/M`, `TX0_P/M` | `E41/F41`, `E43/F43` | `I/O` Diff | Slot M.2 2230 NVMe locale (PCIe 3.0 x1, **100-220 nF** su TX) |
| | `REFCLK_P/M` | `E45/F45` | `I` Diff | 100 MHz HCSL da clock buffer carrier |
| **USB 2.0 (Recovery)** | `USB_DP`, `USB_DM` | `M1`, `L1` | `I/O` 3.3 V | Mux USB 2.0 verso porta debug USB-C sul bracket |
| **Controllo / Reset / Boot** | `SYS_RSTN` | `L34` | `I` 1.8 V (G1) | Open-drain da MCU gestione (pull-up interno 4.7 kOhm) |
| | `GPIO1_A10` (`RST_N_OUT`) | `F39` | `O` 1.8 V (G1) | Reset verso NVMe locale (via level-shifter 1.8->3.3 V) |
| | `BOOTMODE[3:0]` | `L31, M31, N31, L30` | `I` 1.8 V (G1) | Default float (usa 47 kOhm interni); pad DNP 4.7 kOhm a `P28`/`GND` |
| | `BOOT_MODE4` | `N33` | `I` 1.8 V (G1) | Open-drain da MCU (basso al reset = download USB/UART) |
| | `GPIO1_A05`, `GPIO1_A02` | `M34`, `M33` | `I/O` 3.3 V (G0) | Pad DNP 4.7 kOhm a `P29`/`GND` per override PCIe EP REFCLK |
| **Debug / Gestione** | `UART0_TXD`, `UART0_RXD` | `J24` (`GPIO0_A22`), `N4` (`GPIO0_A23`) | `I/O` 3.3 V (G4) | Console seriale verso MCU gestione / mux debug |
| | `I2C0_SCL`, `I2C0_SDA` | `K26` (`GPIO0_A00`), `K27` (`GPIO0_A01`) | `I/O` 3.3 V (G3) | Telemetria/gestione verso MCU (via level-shifter/isolatore) |
| **Riferimenti IO (Anti-Backfeed)** | `VDDIO_G4`, `G3`, `1V8`, `G0` | `P26`, `P27`, `P28`, `P29` | `P` Ref Out | **Solo riferimento** per pull-up e lato SOM di level-shifter |

### 2.3 Regole Tassative della Carrier per A256S

1. **AC-Coupling su carrier (solo TX):** il modulo A256S **non** contiene condensatori di disaccoppiamento AC sulle linee `PHY0..PHY3`. Ogni linea `TX` uscente dal modulo deve avere in serie un condensatore **`220 nF` 0201** (`X5R/X7R`, low-ESL, con void sul piano di riferimento sotto i pad) posizionato vicino al connettore. Non duplicare condensatori sul lato `RX` (ci pensa il lato `TX` del peer).
2. **Clock 100 MHz esterno obbligatorio:** il modulo **non** ha oscillatori PCIe interni. Ogni PHY attiva (`PHY0..PHY3`) deve ricevere un clock differenziale 100 MHz HCSL dalla carrier.
3. **Protezione anti-backfeed (`VDDIO_*`):** tutti i resistori di pull-up e il lato SOM dei traslatori di livello devono essere riferiti esclusivamente a `VDDIO_1V8` (`P28`), `VDDIO_G0` (`P29`), `VDDIO_G3` (`P27`) o `VDDIO_G4` (`P26`). Collegarli ai rail 3.3 V / 1.8 V della carrier causerebbe corrente di backfeed attraverso i diodi ESD del SoC durante il power-up, corrompendo il campionamento dei `BOOTMODE`.
4. **Distribuzione 5 V uniforme:** tutti gli **82 pin `VSYS_5V0`** e i **453 pin `GND`** devono essere collegati uniformemente ai piani di potenza/massa della carrier tramite array di via termici/potenza.

---

## 3. Switch PCIe e Interfaccia Host (`Microchip Switchtec PFX Gen 4`)

### 3.1 Scelta dello Switch e Compatibilita Pin-to-Pin

- **Part Number Primario (BOM default):** Microchip **`PM40028B1-F3EI`** (Switchtec PFX 28xG4 Fanout PCIe Gen 4, 28 lane, `753-BBGA 29 x 29 mm`, consumo tipico `< 15 W`, acquistabile a bassi volumi su MicrochipDirect / DigiKey / Mouser).
- **Part Number Upgrade Drop-In (stesso identico PCB):** Microchip **`PM40036B1-F3EI`** (Switchtec PFX 36xG4, 36 lane, stesso package `753-BBGA 29 x 29 mm`, pin-compatibile `[VERIFY ball map esatto sul datasheet NDA Microchip]`).

### 3.2 Allocazione dei Lane dello Switch

Sul PCB vengono sbrogliati tutti i **16 lane** dall'edge finger PCIe allo switch, cosi la stessa scheda accetta senza modifiche sia `PM40028` sia `PM40036`:

| Porta / Funzione | Lane (`PM40028`, 28 lane) | Lane (`PM40036`, 36 lane) | Note |
| :--- | :---: | :---: | :--- |
| **Upstream Host** (edge finger PCIe x16) | **8** (`Lanes 0..7`) | **16** (`Lanes 0..15`) | Negozia automaticamente Gen 4/3/2/1 e x16/x8/x4/x1 |
| **Downstream `M0.PHY0`** (`PCB-A`, diretto) | **4** | **4** | PCIe Gen 4 x4 (~7.8 GB/s) |
| **Downstream `M1.PHY0`** (`PCB-A`, diretto) | **4** | **4** | PCIe Gen 4 x4 (~7.8 GB/s) |
| **Downstream `M2.PHY0`** (`PCB-B`, via `J_INT1`) | **4** | **4** | PCIe Gen 4 x4 su cavo MCIO 8i interno (~70 mm) |
| **Downstream `M3.PHY0`** (`PCB-B`, via `J_INT1`) | **4** | **4** | PCIe Gen 4 x4 su cavo MCIO 8i interno (~70 mm) |
| **Downstream Aux** (M.2 2280 NVMe su `PCB-A`) | **4** | **4** | Opzionale (cache modelli condivisa vista dall'host) |
| **Totale lane utilizzati** | **28 / 28** | **36 / 36** | 0 lane sprecati |

### 3.3 Circuito di Supporto Switchtec

- **Memoria di configurazione:** 1x QSPI NOR Flash dedicata allo switch (`[VERIFY capacita e MPN approvati da Microchip ChipLink, es. 64-128 Mbit 1.8 V]`).
- **Diagnostica:** header interno TWI/UART/JTAG per **Microchip ChipLink** (necessario in bring-up per configurazione partizioni e lettura eye-diagram interni dei SerDes).
- **Alimentazione Switchtec:** regolatori buck locali dedicati da `12 V` (`[VERIFY tensioni esatte, correnti massime e sequenza di accensione dei rail Core/SerDes/IO dal datasheet NDA PM40028/PM40036]`).
- **Compatibilita con host datati (riferimento test: Gigabyte Z370P D3, i9-9900K):**
  - Negli slot **`PCIEX4_1` (slot 4-5)** e **`PCIEX4_2` (slot 6-7)** (PCIe 3.0 x4 dal chipset Z370, passo esatto `40.64 mm`): lo switch fa training automatico a **PCIe 3.0 x4** ed enumera regolarmente tutti i 4 moduli A256S + eventuale NVMe ausiliario, senza richiedere bifurcation dal BIOS.
  - Nello slot **`PCIEX16` (slot 2-3)**: training a PCIe 3.0 x8 (`PM40028`) o x16 (`PM40036`).

---

## 4. Interconnessione Inter-Nodo (AXLink 1.0 Ring + Ponte 1 TB)

### 4.1 Mappa Topologica a 0 Mux Attivi (2 MCIO Mates Max a 32 GT/s)

Per rispettare con ampio margine il budget di insertion loss a **32 GT/s (Nyquist 16 GHz)** senza retimer ne mux attivi, i due capi apribili del Ring escono **direttamente dal proprio PCB** su due connettori **`MCIO 4i` (SFF-TA-1016, 38 pin)** sul bordo superiore:

| Link | Endpoint A | Endpoint B | Mezzo fisico | Lunghezza / Mates MCIO |
| :--- | :--- | :--- | :--- | :--- |
| **Intra-A** | `M0.PHY1` (`PCB-A`) | `M1.PHY1` (`PCB-A`) | Tracce dirette su `PCB-A` | ~35-45 mm / 0 mates |
| **Intra-B** | `M2.PHY1` (`PCB-B`) | `M3.PHY1` (`PCB-B`) | Tracce dirette su `PCB-B` | ~35-45 mm / 0 mates |
| **Inter-Piano AXLink** | `M0.PHY2` (`PCB-A`) | `M2.PHY2` (`PCB-B`) | Cavo interno `J_INT2` (MCIO 4i) | ~70 mm / 2 mates |
| **Inter-Piano PCIe** | Switchtec (`PCB-A`) | `M2.PHY0`, `M3.PHY0` (`PCB-B`) | Cavo interno `J_INT1` (MCIO 8i) | ~70 mm / 2 mates (Gen 4) |
| **Porta Bridge A** | `M1.PHY2` (`PCB-A`) | `J_BRIDGE_A` (bordo sup. `PCB-A`) | Tracce corte su `PCB-A` | ~25 mm |
| **Porta Bridge B** | `M3.PHY2` (`PCB-B`) | `J_BRIDGE_B` (bordo sup. `PCB-B`) | Tracce corte su `PCB-B` | ~25 mm |

- **Modalita Scheda Singola (`TorusCore-A4`, 4 nodi, fino a 512 GB):**
  - Si collega **`TorusLoop-A4`** (cavo/jumper MCIO 4i da ~50 mm con crossover TX->RX) tra `J_BRIDGE_A` e `J_BRIDGE_B`.
  - Ciclo chiuso risultante (4 nodi): **`M0 - M1 - M3 - M2 - M0`** (ciclo hamiltoniano esatto, diametro 2 hop).
- **Modalita Doppia Scheda (`TorusCore-A8`, 8 nodi, fino a 1 TB):**
  - Si rimuove `TorusLoop-A4` da entrambe le schede e si collegano i due cavi **`TorusBridge-A8`** (MCIO 4i ~60-80 mm con crossover TX->RX):
    - Ponte 1: `J_BRIDGE_A` (Scheda 0) `<->` `J_BRIDGE_A` (Scheda 1) (`M1_c0 <-> M1_c1`)
    - Ponte 2: `J_BRIDGE_B` (Scheda 0) `<->` `J_BRIDGE_B` (Scheda 1) (`M3_c0 <-> M3_c1`)
  - Ciclo chiuso risultante (8 nodi): **`M0_c0 - M1_c0 - M1_c1 - M0_c1 - M2_c1 - M3_c1 - M3_c0 - M2_c0 - M0_c0`** (ciclo hamiltoniano esatto su 8 nodi, diametro 4 hop, banda di bisezione `2 x 16 = 32 GB/s` per direzione tra le due schede).
- **Rilevamento presenza ponte:** i pin `PRSNT_N` / `SB` di `J_BRIDGE_A` e `J_BRIDGE_B` informano l'MCU di gestione se e montato il loopback (1 scheda) o il bridge esterno (2 schede).

### 4.2 Budget di Insertion Loss a 16 GHz (Link Piu Lungo: `M1_c0 <-> M1_c1` e `M3_c0 <-> M3_c1`)

| Tratto | Stima perdita @ 16 GHz | Note |
| :--- | :---: | :--- |
| Package TX + RX (`AX8860P`) | ~7.0 dB | `[VERIFY su modello IBIS-AMI / S-param Axera]` |
| 2x transizioni socket LPCAMM2 | ~3.0 dB | `[VERIFY S21 connettore LPCAMM2 @ 16 GHz]` |
| Tracce PCB carrier (2 x 25 mm = 50 mm, ultra-low-loss) | ~4.5 dB | `~0.09 dB/mm` @ 16 GHz (Megtron 6 / TU-872SLK) |
| 2x accoppiamenti MCIO 4i (SFF-TA-1016) | ~2.0 dB | `~1.0 dB` per mate certificato Gen 5/6 |
| Cavo twinax MCIO 4i (70 mm, 30 AWG) | ~1.2 dB | `~17 dB/m` @ 16 GHz |
| 1x condensatore AC 220 nF 0201 + via backdrilled | ~0.8 dB | Con void GND ottimizzato |
| **Totale stimato end-to-end** | **~18.5 dB** | **Margine >= 9.5 dB** vs 28 dB C2C / **>= 17.5 dB** vs 36 dB PCIe 5.0 |

*(Ogni link a 32 GT/s nell'intero sistema a 8 nodi ha al massimo **2 connettori MCIO** e **~120 mm** di lunghezza totale.)*

---

## 5. Architettura di Alimentazione

### 5.1 Ingresso e Isolamento Domini

- **Ingresso ausiliario principale (`J_PWR_AUX`):** 1x connettore **`12V-2x6` (PCIe CEM 5.1)** con codifica sense **300 W** (`SENSE0 = GND`, `SENSE1 = Open` `[VERIFY tabella sense CEM 5.1]`). Alternativa meccanica/BOM: 2x Molex 8-pin PCIe (`300 W`).
- **Isolamento rigoroso:** il `+12V_AUX` e il `+12V_SLOT` (edge finger PCIe) **non devono mai essere uniti**.
  - `+12V_AUX` alimenta i 4 moduli A256S (via buck `12 V -> 5 V`), gli SSD NVMe locali e le ventole.
  - `+12V_SLOT` (e `3.3V_AUX` dallo slot) alimenta la logica di controllo carrier (MCU gestione), i clock buffer e lo switch `PM40028` (`< 20 W` totali, ben sotto il limite 66 W dello slot PCIe x16).
- **Protezione e soft-start:** due eFuse **TI `TPS25982`** (`15 A` / `30 A` class, uno dedicato al ramo `PCB-A` e uno al ramo `PCB-B`, abilitati in sequenza sfalsata dall'MCU con ritardo `50 ms` per limitare l'inrush totale).

### 5.2 Conversione PoL `12 V -> 5.0 V` (4 Canali Indipendenti)

Per rispettare il requisito Axera (**>= 15 A @ 5 V per modulo**, max continuo 10 A = 50 W) evitando cadute ohmiche su piste lunghe a 5 V:
- **1 buck sincrono dedicato `12 V -> 5.0 V` da 20 A** posizionato a `< 10 mm` dagli 82 pin `VSYS_5V0` di **ciascun** socket LPCAMM2 (2 buck su `PCB-A`, 2 buck su `PCB-B`).
- **Candidati PoL:** TI **`TPS548B28`** (20 A, 4.5-18 V input, gia valutato in `old/`) oppure MPS **`MP8796`** / **`MPQ8633B`** `[VERIFY efficienza, ripple < 50 mVpp e risposta al gradino di carico 0->15 A]`.
- **Trasferimento `12 V` da `PCB-A` a `PCB-B` (`J_PWR_INT`):** connettore/cavo di potenza interno dedicato rated `>= 20 A` (carico continuo `PCB-B`: `100 W / 0.93 / 12 V = 9.0 A`; picco `150 W`: `13.4 A`), es. Molex **Mini-Fit Jr. 4-pin** o **Micro-Fit+ 6-pin** (2-3 pin `+12V` + 2-3 pin `GND` `[VERIFY corrente per pin e ingombro Z]`).

### 5.3 Budget Elettrico Complessivo (`TorusCore-A4`)

| Carico | Potenza tipica | Potenza max continua | Picco progetto (transient) | Rail |
| :--- | :---: | :---: | :---: | :--- |
| 4x Axera A256S (`4 x 40 W` tip / `50 W` max) | 160 W | 200 W | 300 W (15 A x 4 @ 5 V) | `+12V_AUX` -> 4x `5.0 V` |
| Perdite 4x buck `12 V -> 5 V` (~93% eff.) | 12 W | 15 W | 23 W | `+12V_AUX` |
| 4x M.2 2230 NVMe (`PHY3`) + ventole | 8 W | 12 W | 16 W | `+12V_AUX` -> `3.3 V` |
| Microchip `PM40028` + clock + MCU + M.2 aux | 15 W | 20 W | 25 W | `+12V_SLOT` |
| **Totale scheda `TorusCore-A4`** | **~195 W** | **~247 W** *(235 W senza NVMe aux)* | **~364 W (breve)** | `<= 300 W` continuo AUX |

---

## 6. Clock, Reset, Boot e Gestione

### 6.1 Albero di Clock 100 MHz (PCIe Gen 5 Low-Jitter)

- **Sorgente:** clock 100 MHz HCSL dallo slot PCIe host (con opzione oscillatore locale 100 MHz `< 100 fs RMS` tipo `SiT9365` selezionabile per modalita SRIS/standalone `[VERIFY requisiti SRIS/Common-Clock di AXLink 1.0]`).
- **Fanout `PCB-A` (`U_CLK_A`):** 1x buffer **1:12 PCIe Gen 5** (jitter additivo `< 25 fs RMS`, es. Renesas **`9DBV12xx`** o Skyworks **`Si53112`** / **`Si53212`** `[VERIFY specifica Gen 5 DB2000Q]`):
  - 1x `PM40028` (Switchtec)
  - 4x `M0` (`PHY0, PHY1, PHY2, PHY3`)
  - 4x `M1` (`PHY0, PHY1, PHY2, PHY3`)
  - 1x M.2 2280 NVMe aux (opzionale)
  - 1x feed differenziale 100 MHz verso `PCB-B` (trasportato sulla coppia REFCLK dedicata di `J_INT1` MCIO 8i)
  - *(1 uscita di riserva / `J_BRIDGE_A` REFCLK opzionale DNP se AXLink inter-scheda richiede common clock)*
  - **Totale usato su `PCB-A`: 11 / 12 uscite.**
- **Fanout `PCB-B` (`U_CLK_B`):** 1x buffer **1:8 PCIe Gen 5** (es. Renesas **`9DBV08xx`** `[VERIFY]`) pilotato dal feed proveniente da `J_INT1`:
  - 4x `M2` (`PHY0, PHY1, PHY2, PHY3`)
  - 4x `M3` (`PHY0, PHY1, PHY2, PHY3`)
  - **Totale usato su `PCB-B`: 8 / 8 uscite.**

### 6.2 Boot dei Moduli (32/64 GB e 128 GB) e Recovery

- **Varianti 32 GB / 64 GB:** boot diretto da eMMC interna (nessun override necessario sui `BOOTMODE`).
- **Variante 128 GB (senza eMMC, solo 16 MB QSPI NOR):**
  - Ogni modulo dispone di uno slot **M.2 2230 (Key M, PCIe 3.0 x1)** collegato al proprio **`PHY3`** (`PCIE3_USB3_USXGMII`, ~900 MB/s per modulo = ~3.6 GB/s aggregati su A4, ~7.2 GB/s su A8).
  - Questo permette di avviare l'OS locale e conservare i pesi dei modelli direttamente sui moduli senza sacrificare nessuna delle 3 porte PCIe 5.0/AXLink e senza dipendere dalla banda PCIe della scheda madre host. `[VERIFY con Axera che BootROM/U-Boot della variante 128 GB supporti il boot NVMe su PHY3]`.
- **Override Boot Strap (predisposizione prototipale):** su ogni modulo prevedere pad **DNP `4.7 kOhm`** su `BOOTMODE0..3` verso `VDDIO_1V8` (`P28`) / `GND` e su `GPIO1_A05/A02` verso `VDDIO_G0` (`P29`) / `GND` per poter testare in laboratorio la modalita `PCIe 5.0 x8 EP` (`1011`).
- **Flashing / Recovery:** l'MCU di gestione puo forzare `BOOT_MODE4` (`N33`) a `0` al rilascio di `SYS_RSTN` (`L34`) e instradare la porta `USB_DP/DM` (`M1/L1`) del modulo selezionato verso la porta **USB-C di servizio sul bracket** (via mux USB 2.0 4:1, es. `TS3USB3000` / `FSUSB74`).

### 6.3 Microcontroller di Gestione (`U_MCU`, es. STM32G0 / RP2040)

- Alimentato da `3.3V_STBY` (dallo slot PCIe), **totalmente fuori dal data path**.
- Funzioni: sequenza di abilitazione eFuse (`PCB-A` poi `PCB-B`), monitoraggio `PGOOD` dei 4 buck 5 V e dello Switchtec, lettura telemetria/temperature via I2C (con isolatori/level-shifter riferiti a `VDDIO_G3`), controllo `SYS_RSTN` e `BOOT_MODE4`, mux `UART0` dei 4 moduli su USB-C seriale di debug, controllo PWM ventole con **fail-safe a 100% di velocita** se l'MCU va in fault o reset, rilevamento `TorusLoop-A4` vs `TorusBridge-A8`.

---

## 7. Meccanica e Termica (PCIe FHFL Dual-Slot Sandwich)

### 7.1 Budget Dimensionale XY (`PCB-A`: `312.00 x 111.15 mm`)

- **Asse Y (`111.15 mm`):**
  - `0.00..12.00 mm`: keep-out edge finger PCIe x16 (lunghezza `89 mm` dal lato bracket).
  - `12.00..90.00 mm`: fascia moduli A256S (`78.00 mm`), orientati con il **connettore LPCAMM2 in alto** (verso `Y = 90 mm`).
  - `90.00..111.15 mm`: **`21.15 mm`** continui sul bordo superiore per i buck `12 V -> 5 V` (a `< 10 mm` dai pin `VSYS_5V0`), i connettori `J_BRIDGE_A` / `J_BRIDGE_B` e il routing AXLink.
- **Asse X (`312.00 mm`):**
  - `0.00..65.00 mm` (lato bracket): Microchip `PM40028`/`PM40036` (`29 x 29 mm`), SPI Flash, `U_CLK_A`, `U_MCU`, mux USB/UART e USB-C debug sul bracket.
  - `65.00..227.00 mm`: `M0` (`78 mm`) + `6 mm` gap + `M1` (`78 mm`) = **`162.00 mm`**.
  - `227.00..312.00 mm` (lato coda, **`85.00 mm`**): `J_PWR_AUX` (`12V-2x6`), 2x `TPS25982`, `J_PWR_INT`, `J_INT1` (MCIO 8i), `J_INT2` (MCIO 4i), M.2 2230/2280 NVMe.
- **`PCB-B` (`245.00 x 99.00 mm`):** copre la zona `X = 65..310 mm`, `Y = 12..111 mm` (nessuna interferenza con lo switch PCIe e l'edge finger di `PCB-A`). Monta `M2, M3` speculari rispetto a `M0, M1`.

### 7.2 Budget Spessore Z (PCIe CEM Dual-Slot: `34.79 mm` primario / `2.67 mm` secondario)

| Elemento | Spessore (mm) | Note |
| :--- | :---: | :--- |
| Lato secondario `PCB-A` (backplate rigido + viti testa ribassata LPCAMM2) | `<= 2.50` | Rispetta il limite CEM `2.67 mm` |
| `PCB-A` | `1.60` | |
| Moduli `M0, M1` fino alla superficie SoC AX8860 (`1.69` socket + `1.60` PCB + `2.00` SoC) | `5.29` | Induttori VRM in fascia alta a `8.13 mm` (tasca da `3 mm` nel coldplate) |
| **Camera dissipatore condiviso centrale** (2 coldplate + vapor chamber / alette) | **`~19.00`** | Spazio disponibile in Dual-Slot CEM (`34.79 mm`) |
| Moduli `M2, M3` capovolti fino al SoC | `5.29` | Tasca da `3 mm` nella fascia alta per induttori `8.13 mm` |
| `PCB-B` | `1.60` | |
| Stiffener / backplate esterno `PCB-B` + viti LPCAMM2 | `2.00` | |
| **Totale lato primario** | **`34.78 mm`** | **Entro `34.79 mm` Dual-Slot CEM (passo `40.64 mm`)** |

- **Keep-out sotto A256S:** ogni A256S ha **4 package LPDDR5X sul lato Bottom** sporgenti `1.13 mm` (entro il gap `1.69 mm` del socket). Sulla carrier sotto l'impronta DRAM del SOM non vanno piazzati componenti alti (solo piano GND + pad termico soffice opzionale verso il PCB).
- **Rigidita meccanica:** il socket LPCAMM2 e a compressione su 5 viti per modulo; entrambi i PCB richiedono **backplate metallici rigidi** (con foglio isolante Kapton/Formex) per impedire l'imbarcamento sotto carico di serraggio e pressione del dissipatore.

### 7.3 Budget Termico (235 W Continui, `T_TTPmax = 80 C`)

- Con `T_amb = 45 C` (server) e `Q = 235 W` (di cui 200 W su 4 die separati da `35 x 35 mm` = densita termica molto bassa, `~4.1 W/cm2` per die):
  - Resistenza termica richiesta del dissipatore condiviso: **`R_th,sa <= (80 - 45) / 235 = 0.149 C/W`** (a `T_amb = 35 C` in workstation: `<= 0.191 C/W`).
  - Due varianti di shroud sugli **stessi identici `PCB-A` e `PCB-B`**:
    1. **Dual-Slot Server Passivo (`312 mm`):** alette longitudinali chiuse per airflow forzato chassis (`>= 30 CFM @ 16 mmH2O`), 2 schede in 4 slot (`40.64 mm` pitch).
    2. **Dual-Slot Workstation Blower (`~348 mm` con overhang blower in coda):** ventola radiale dedicata per chassis ATX/E-ATX (es. Gigabyte Z370P D3).
    3. **Opzione 2.5/3-Slot Silenzioso (stessi PCB):** sostituendo solo standoff e cavi MCIO interni (+20 mm) si ottengono `~39 mm` di massa dissipante per configurazioni a scheda singola a bassa rumorosita.

---

## 8. Stackup PCB e Regole Signal Integrity / DFM

- **Materiale laminato:** **ultra-low-loss** obbligatorio per AXLink 1.0 a 32 GT/s (es. Panasonic **Megtron 6**, ITEQ **IT-968** o TUC **TU-872SLK**, `Df <= 0.004 @ 10 GHz` `[VERIFY con fab house e simulazione canale]`). Vietato FR4 standard sui percorsi 32 GT/s.
- **Stackup:** `PCB-A` **10-12 layer** (`1.60 mm`), `PCB-B` **8-10 layer** (`1.60 mm`), piani di massa continui adiacenti a ogni layer high-speed, piani `+5V_Mx` e `+12V` da **2 oz** interni.
- **Impedenze controllate:**
  - `85 Ohm +/- 7%` differenziale per tutti i lane PCIe 4.0/5.0 e AXLink 1.0 (`PHY0..PHY3`, Switchtec, MCIO).
  - `85 Ohm` o `100 Ohm` differenziale per `REFCLK 100 MHz` HCSL (coerente con la terminazione scelta del buffer).
- **Via e stub a 32 GT/s:** routing preferenzialmente su layer esterni/adiacenti (`L1/L3` o `L10/L12`) oppure **backdrill** obbligatorio (stub residuo `<= 0.25 mm`); stitching GND via `<= 1.0 mm` da ogni cambio di layer differenziale.
- **Skew intra-pair:** `<= 0.10 mm` (`<= 4 mil`) su tutti i link 32 GT/s; `<= 0.15 mm` su PCIe Gen 4.
- **Finitura superficiale:** **ENIG** (planarita obbligatoria per i 644 pad di compressione LPCAMM2 e il BGA `29 x 29 mm` dello Switchtec); hard-gold chamfered sul finger PCIe di `PCB-A`.

---

## 9. Stack Software e Compatibilita

- **Zero RTL / zero driver kernel custom da scrivere da zero:** i moduli A256S eseguono Linux ARM64 e lo stack ufficiale Axera (`AXCL` host runtime, `ax-llm`, integrazioni **vLLM / SGLang / PyTorch / ONNX**).
- **Gestione di 2 schede (`TorusCore-A8`, 1 TB):**
  - **Modalita primaria (AXLink 8 nodi):** 1 dominio unico `TP=8` sul Ring continuo via `TorusBridge-A8` (`[VERIFY supporto 8 nodi in SDK Axera a Gate 0]`).
  - **Modalita fallback garantita (se AXLink limita a 4 nodi/dominio):** 2 domini indipendenti `TP=4` su AXLink intra-scheda + **`PP=2` (Pipeline Parallelism)** via PCIe tra Scheda 0 e Scheda 1. Funziona fin dal giorno 1 anche su motherboard PCIe 3.0 x4.
- **Host con poca RAM (es. 24 GB su PC di sviluppo):** caricamento pesi mediante streaming a blocchi dal disco host oppure direttamente dagli SSD NVMe locali su `PHY3` dei moduli.

---

## 10. Gate di Verifica e Registro Rischi

Nessun PCB viene mandato in fabbricazione prima di chiudere **G0, G1 e G2**.

| Gate | Condizione di superamento |
| :--- | :--- |
| **G0 Vendor & SDK** | Risposte scritte da Axera e Microchip che chiudono i 5 punti bloccanti di `docs/gate0_vendor_checklist.md` (AXLink 8 nodi, EP x4 su `PHY0` senza bloccare `PHY1`, boot 128 GB su `PHY3`, MPN socket LPCAMM2 + quotazione A256S, datasheet/pinout NDA `PM40028`/`PM40036`) |
| **G1 Eval A256S** | Test su 1-2 devkit Axera A256S: misura banda LPDDR5X, test boot 128 GB, verifica AXLink 1.0 tra 2 (e idealmente 4) moduli, validazione stime decode/prefill |
| **G2 Eval Switchtec** | Test di una scheda eval `PM40028` (o Switchtec Gen 4 equivalente) su **Gigabyte Z370P D3** (`PCIEX4_1`) e su un host PCIe Gen 4/5: enumerazione 4 endpoint, misura DMA/P2P e eye-diagram ChipLink |
| **G3 Freeze Schemi & PCB** | ERC/DRC a 0 errori su `PCB-A` e `PCB-B`, tutti i tag `[VERIFY]` chiusi, simulazione SI canali 32 GT/s e 16 GT/s, simulazione termica Dual-Slot a 235 W, DFM fab house approvato |
| **G4 Bring-Up `PCB-A`** | Avvio `PCB-A` da solo con 2 moduli (`M0, M1`, 256 GB): stabilita 5 V sotto carico 15 A, enumerazione Switchtec, AXLink `M0<->M1` error-free 24 h |
| **G5 Prototipo `TorusCore-A4`** | Assieme sandwich completo (`PCB-A` + `PCB-B` + `TorusLoop-A4`, 4 moduli, 512 GB): test termico 24 h (`T_TTP <= 80 C`), benchmark LLM 512 GB |
| **G6 Sistema `TorusCore-A8`** | 2 schede accoppiate con `TorusBridge-A8` (8 moduli, 1 TB) su Z370P D3 e su workstation Gen 4/5: validazione 1 TB continuo (Ring 8 nodi o `2x TP=4 + PP=2`) |

### 10.1 Rischi Principali e Mitigazioni

1. **Limite software AXLink 1.0 a 4 nodi per dominio:** mitigato dal piano B integrato (`2x TP=4` intra-scheda + `PP=2` via Switchtec PCIe), che permette comunque di eseguire modelli da 1 TB a piena velocita decode.
2. **Incompatibilita tra PCIe EP x4 su `PHY0` e AXLink su `PHY1`:** da chiarire tassativamente a G0 prima del layout. Fallback in caso di blocco hardware `PHY0+PHY1`: usare `PHY0` per host e `PHY2` per coppie (riduce a 2-chip AXLink) oppure usare `PHY3` PCIe 3.0 x1 verso Switchtec liberando tutte e 3 le porte PCIe 5.0 per un Cubo 3D `Q_3` puro.
3. **Boot della variante 128 GB senza eMMC:** se `PHY3` (PCIe 3.0 x1) non fosse bootabile da BootROM/U-Boot, servirebbe o boot da rete/host via QSPI NOR+PCIe oppure variante 64 GB (eMMC) per i prototipi iniziali.
4. **Reperibilita / MOQ del socket LPCAMM2 644-pin e lead time `PM40028`:** ordinare i campioni di socket LPCAMM2 e switch Microchip subito dopo G0 (lead time Switchtec fino a ~32 settimane se fuori stock).
5. **Costo dei moduli A256S da 128 GB:** il costo della LPDDR5X domina il BOM finale; la modularita LPCAMM2 permette di fare tutto il bring-up hardware/software con moduli da **32 GB** e passare a **128 GB** (512 GB / 1 TB) solo a scheda validata.
