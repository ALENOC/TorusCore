<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# TorusCore-A4 / A8 (Rev. 1.3): Registro delle Decisioni

Obiettivo del proprietario: abbandonare la strada FPGA (economicamente insostenibile per costo BOM, NRE HDI, lead time e sviluppo RTL/driver da zero), mantenere una **scheda PCIe modulare** con **512 GB per scheda** ed espansione a **1 TB con 2 schede collegate**, e garantire il **funzionamento anche su schede madri datate** (senza PCIe bifurcation, es. Gigabyte Z370P D3 PCIe 3.0 x4).

Tutta la documentazione storica FPGA (Rev. 5.2, Rev. 5.3, Rev. 6.0) e stata archiviata in `old/`.

---

## 1. Confronto Architetturale: FPGA Rev. 6.0 (`old/`) vs Axera A256S (`TorusCore-A4 / A8`)

| Parametro | TorusCore-X8 FPGA Rev. 6.0 (16x `A5EC008B`) | `TorusCore-A4` (4x A256S) | `TorusCore-A8` (8x A256S, 2 schede) |
| :--- | :---: | :---: | :---: |
| **RAM massima** | 256 / 512 GB | **512 GB** | **1.024 GB (1 TB)** |
| **Banda memoria picco** | 341 GB/s (478 in Rev. 5.2) | **1.092 GB/s** (3.2x) | **2.184 GB/s** (6.4x) |
| **Compute AI / Prefill** | Solo decode (prefill su GPU host) | **1.024 TOPS** (prefill nativo) | **2.048 TOPS** (prefill nativo) |
| **Complessita PCB moduli** | 8 moduli HDI 12-layer BGA 0.5 mm + 32x LPDDR5 | **Zero** (moduli A256S pronti) | **Zero** (moduli A256S pronti) |
| **Power sequencing moduli** | 10 rail + 2x `LM3880` per modulo | **Singolo 5 V** (sequencer sul SOM) | **Singolo 5 V** |
| **RTL / Gateware / Driver** | Da sviluppare e verificare da zero | **Stack Axera nativo** (`AXCL` / `vLLM`) | **Stack Axera nativo** |

---

## 2. Tabella delle Decisioni

| # | Decisione | Motivo | Fonte / Evidenza |
| :---: | :--- | :--- | :--- |
| 1 | **Passaggio da FPGA Agilex 5 a moduli Axera A256S (AX8860P SOM)** | Elimina NRE HDI, approvvigionamento LPDDR5X (52 sett. FPGA), power sequencing multi-rail e sviluppo RTL/driver. Un singolo A256S offre 273 GB/s, fino a 128 GB e 256 TOPS. Documentazione pinout 644-pin e 3D STEP gia pubblica. | `A256S Brief` (2026-11), `AXERA-TECH/a256s-docs` |
| 2 | **4 moduli per scheda PCIe in Sandwich 2+2 (`PCB-A` + `PCB-B`)** | Un A256S misura `78 x 78 mm`: 4 moduli su una singola faccia (`312 mm`) non lasciano margine su PCIe FHFL (`312 x 111.15 mm`), e il lato secondario CEM e limitato a `2.67 mm`. Il sandwich 2+2 tutto sul lato primario sta esattamente nei `34.79 mm` Dual-Slot con ~19 mm di dissipatore condiviso. | `a256s-docs/mechanical.md`, specifica PCIe CEM |
| 3 | **Formato Dual-Slot (`40.64 mm` pitch) come baseline** | Permette di montare **2 schede (1 TB)** in 4 slot sia in server 4U sia sulla Gigabyte Z370P D3 (`PCIEX4_1` slot 4-5 + `PCIEX4_2` slot 6-7, passo esatto `40.64 mm`). 235 W su 4 die separati da `35 x 35 mm` hanno bassa densita termica (~4 W/cm2). | Analisi meccanica Z370P D3 e `check_a4.py` |
| 4 | **Cavi interni corti MCIO 8i + MCIO 4i tra `PCB-A` e `PCB-B`** | Nessun connettore B2B rigido da 25-30 mm supporta 32 GT/s (AXLink 1.0). I cavi interni MCIO 8i/4i (~70 mm) garantiscono SI certificata PCIe 5.0/6.0, manutenzione modulare e riutilizzo degli stessi PCB anche con standoff 2.5/3-Slot silenziosi. | SFF-TA-1016, analisi SI |
| 5 | **Switch PCIe obbligatorio (scartato Zero-Switch / bifurcation)** | Verificato sull'hardware reale del PC di sviluppo (**Gigabyte Z370P D3**, i9-9900K): BIOS e chipset non supportano bifurcation `x4/x4/x4/x4`, e gli slot liberi `PCIEX4_1`/`PCIEX4_2` sono elettricamente PCIe 3.0 x4. Senza switch si vedrebbe solo 1 modulo su 4. | `lspci` su host locale, manuale Gigabyte Z370P D3 |
| 6 | **~~Microchip `PM40028B1-F3EI` / `PM40036B1-F3EI`~~ *(SUPERATA dalla #11 / `D-12`)*** | Scelta iniziale Gen 4 server, poi sostituita per blocco NDA Microchip, costo alto (~$243), package `753-BBGA` e consumo (~15 W). | `D-12` |
| 7 | **Ring AXLink apribile con 2x `MCIO 4i` diretti (`J_BRIDGE_A` su `PCB-A`, `J_BRIDGE_B` su `PCB-B`)** | Evita mux attivi a 32 GT/s e taglia il numero di accoppiamenti MCIO sul ramo `M3_c0 <-> M3_c1` da 6 a **2 soli mates** (~18.5 dB totali @ 16 GHz contro 28-36 dB di budget). Con 1 scheda si usa `TorusLoop-A4` (Ring 4 nodi); con 2 schede `TorusBridge-A8` (Ring 8 nodi). | `docs/calc/check_a4.py`, analisi perdita canale 16 GHz |
| 8 | **`PHY0` su Switchtec PCIe + `PHY1/PHY2` su AXLink (invece di `PHY3` PCIe 3.0 x1 per host)** | Mantiene un piano B garantito per il sistema da 1 TB: se AXLink 1.0 fosse limitato via SDK a 4 nodi per dominio, tutti gli 8 nodi hanno comunque uplink PCIe Gen 4 x4 verso lo Switchtec e possono eseguire `2x TP=4 (AXLink) + PP=2 (PCIe)` fin dal giorno 1. | Analisi rischi software e `a256s-docs/high_speed.md` |
| 9 | **4x buck locali `12 V -> 5.0 V` (20 A) + distribuzione `12 V` da `12V-2x6`** | Ogni A256S richiede fino a 15 A @ 5 V (60 A totali per scheda): distribuire 60 A a 5 V su PCB creerebbe perdite e cadute di tensione inaccettabili. Convertire localmente da 12 V a `< 10 mm` dagli 82 pin `VSYS_5V0` mantiene efficienza ~93% e basso ripple. | `a256s-docs/power_thermal.md` |
| 10 | **M.2 2230 NVMe su `PHY3` (PCIe 3.0 x1) per boot/pesi 128 GB** | La variante A256S da 128 GB non monta eMMC (solo 16 MB QSPI NOR). Dedicare `PHY3` a uno storage NVMe locale per modulo evita di sacrificare porte PCIe 5.0/AXLink e azzera il collo di bottiglia di caricamento pesi su host PCIe 3.0 x4 con 24 GB RAM. | `a256s-docs/configurations.md`, `high_speed.md` |
| 11 | **Switch zero-NDA Diodes `PI7C9X3G808GPCHFCEX` (PCIe 3.1 Gen 3, `x4` up + `4x x1` down)** | Elimina il blocco NDA Microchip (`MC-1..MC-5` chiusi): datasheet **`DS43471`** pubblico, ~$50-$55 in stock DigiKey (~460 pz), `196-HFCBGA 15x15 mm`, `2.9 W` (rimuove dissipatore 25 mm e M.2 2280 aux), `J_INT1` ridotto a `MCIO 4i`. **0% penalizzazione inferenza** su AXLink 32 GT/s (`< 0.2%` decode / `< 1.5%` prefill 8k in `PP=2`). Usare suffisso attivo `CHFCEX` (non `BHFCEX`). | `D-12`; `DS43471`; `docs/calc/check_a4.py` |
| 12 | **Socket LPCAMM2 644-pin JEDEC `JESD318` bloccati (`CMM5C1001001A` / `2513067-1`)** | Second-source immediato e disponibile a catalogo: **Amphenol FCI `CMM5C1001001A`** (~20.69 EUR Mouser, backplate `CMM5BP00X`, App Spec `S-DDR-016`) e **TE Connectivity `2513067-1`** (~20.50 EUR Mouser/DigiKey, DXF/STEP/3D PDF pubblici). `1.00 x 1.38 mm`, `1.0 A/pin` (`82 A` max), `LLCR <= 50 mOhm` (`<= 0.61 mOhm` parallelo -> `9.15 mV @ 15 A`), coppia `0.18 +/- 0.015 N*m`. | `D-13`; datasheet Amphenol/TE |
| 13 | **Minimizzazione costo PCB: stack-up unificato 8-layer `JLC08161H-3313` + laminato Tier A/B** | Sostituisce 12L/10L Megtron 6 HVLP (`~$1.800-$3.200+`/5 set) con unico 8L (`1 oz` ext / `0.5 oz` int, POFV gratuito, ENIG + `30 deg` bevel rev-1). **Tier A `S1000-2M` = solo prototipi Rev-1** (`-20.5..-21.5 dB`, `~$220-$380`/5 set); **Tier B `FR408HR`/`TU-872SLK` = obbligatorio in produzione** (`-18.2..-18.7 dB`, richiede ricalcolo W/S e nuovi Gerber). | `D-14, D-17`; `docs/calc/check_a4.py` |
| 14 | **Arbitrato 6 specialisti Rev. 1.3 (`D-15..D-18`): meccanica, `0201`/`L8`, BOM `$337.47`** | **Vietate tasche fresate sull'8L** (`AX-5` hold per socket `1.69 mm` vs `1.00 mm`/`1.13 mm` DRAM); **6x MCIO 4i Right-Angle** + alette dissipatore `<= 78 mm`; **patch `GND` `L3` sotto `0201`** (`h_eff = 0.215 mm`); **`PHY1` planare `L6` (zero backdrill)** + guardia `0.50 mm`; **busbar `+12V_AUX` `L8 1 oz` sud** (`Y=20..55 mm`); BOM: **`STM32G030C8T6`**, **`AK7HBF1 + 2x RC19008A` (`85.9 fs`)**, **`MP8796` + choke DM** (`TPS548B28` P5), **`TPS259850RQPR` + `SMDJ14A`**, **`TPS566238`**, HS switch `$0.80` `15x15x10 mm`, `4x 330 uF <= 9 mOhm` + `24x 0402` su `L1`. | `DESIGN_SPEC.md` `D-15..D-18`; `docs/bom_carrier_a4.md` |

---

## 3. Alternative Valutate e Riservate

- **Cubo 3D `Q_3` puro (grado 3 su tutte e 3 le porte `PHY0/1/2`) con host su `PHY3` (PCIe 3.0 x1):** scartata come baseline perche, se AXLink 1.0 non supportasse 8 nodi o se il runtime `AXCL` richiedesse `PCIe5-0` come Endpoint, la scheda resterebbe bloccata. Puo essere rivalutata in una futura Rev. 2 solo se Gate 0 conferma pieno supporto AXLink multi-hop 8+ nodi e `AXCL` su `PHY3`.
- **Scheda carrier `TorusCore-A2` (2 moduli single-side, 1 solo PCB) + 4 schede per 1 TB:** piu semplice meccanicamente, ma richiede **4 slot x16** in 8 slot fisici per raggiungere 1 TB (impossibile su workstation ATX standard come la Z370P D3). Rimane comunque valida come **fase intermedia di bring-up** popolando solo `PCB-A` (`M0, M1` = 256 GB) a Gate 4.

## 4. Revisioni Arbitrate `pcb-pm` (G1-G3, Rev. 1.2)

Tutte le decisioni emerse dalla revisione multi-agente (`pcb-architect`, `pcb-dfm-ipc`, `pcb-power`, `pcb-emc`, `pcb-si-pi`, `pcb-highspeed`) e dalle direttive proprietario su switch zero-NDA e costo minimo PCB sono registrate in **`DESIGN_SPEC.md` (`D-01..D-14`)**, in particolare: `12V-2x6` `SENSE0/1` letti da `U_MCU`, eFuse `>= 25 A` (+ `2 A/4 A` su `+12V_SLOT`), 2x buck `3.3 V 6 A`, `J_PWR_INT` 6-pin `>= 25 A`, `PCB-A`/`PCB-B` **8-layer unificato `JLC08161H-3313` (`1.574 mm`)**, laminato **Tier A `S1000-2M` / Tier B `FR408HR` (`D-14`)**, **`L6` stubless `0.250 mm`**, `0.5 oz` interno + **POFV gratuito**, switch **`PI7C9X3G808GPCHFCEX` (`D-12`)**, socket **`CMM5C1001001A`/`2513067-1` (`D-13`)**, clock domain separato con XO locale `<= 80 fs`, riposizionamento `J_INT2`/`J_INT1` (`MCIO 4i`), Z Dual-Slot `33.38 mm` con tasche induttori `>= 3.80 mm`, vapor chamber `R_th,sa <= 0.125 C/W` e bonding 0V multipunto.
