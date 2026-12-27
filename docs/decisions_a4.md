<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# TorusCore-A4 / A8 (Rev. 1.0): Registro delle Decisioni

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
| 6 | **Microchip `PM40028B1-F3EI` (28 lane Gen 4) con PCB predisposto per `PM40036B1-F3EI` (36 lane Gen 4)** | Unico switch Gen 4 server realmente ordinabile a piccoli volumi (1-25 pz su MicrochipDirect/DigiKey/Mouser, ~$202-$243). Broadcom `PEX88024` non e a catalogo (NDA/MOQ); ASMedia `ASM2824` e OEM/B2B; Diodes `PI7C9X3G` e solo Gen 3; Microchip Gen 5 (`PM50028`, ~$417) e sovradimensionato perche l'inter-modulo usa AXLink diretto. `PM40028` e `PM40036` condividono lo stesso package pin-compatibile `753-BBGA 29 x 29 mm`. | Listini MicrochipDirect / DigiKey / Mouser (2026-12) |
| 7 | **Ring AXLink apribile con 2x `MCIO 4i` diretti (`J_BRIDGE_A` su `PCB-A`, `J_BRIDGE_B` su `PCB-B`)** | Evita mux attivi a 32 GT/s e taglia il numero di accoppiamenti MCIO sul ramo `M3_c0 <-> M3_c1` da 6 a **2 soli mates** (~18.5 dB totali @ 16 GHz contro 28-36 dB di budget). Con 1 scheda si usa `TorusLoop-A4` (Ring 4 nodi); con 2 schede `TorusBridge-A8` (Ring 8 nodi). | `docs/calc/check_a4.py`, analisi perdita canale 16 GHz |
| 8 | **`PHY0` su Switchtec PCIe + `PHY1/PHY2` su AXLink (invece di `PHY3` PCIe 3.0 x1 per host)** | Mantiene un piano B garantito per il sistema da 1 TB: se AXLink 1.0 fosse limitato via SDK a 4 nodi per dominio, tutti gli 8 nodi hanno comunque uplink PCIe Gen 4 x4 verso lo Switchtec e possono eseguire `2x TP=4 (AXLink) + PP=2 (PCIe)` fin dal giorno 1. | Analisi rischi software e `a256s-docs/high_speed.md` |
| 9 | **4x buck locali `12 V -> 5.0 V` (20 A) + distribuzione `12 V` da `12V-2x6`** | Ogni A256S richiede fino a 15 A @ 5 V (60 A totali per scheda): distribuire 60 A a 5 V su PCB creerebbe perdite e cadute di tensione inaccettabili. Convertire localmente da 12 V a `< 10 mm` dagli 82 pin `VSYS_5V0` mantiene efficienza ~93% e basso ripple. | `a256s-docs/power_thermal.md` |
| 10 | **M.2 2230 NVMe su `PHY3` (PCIe 3.0 x1) per boot/pesi 128 GB** | La variante A256S da 128 GB non monta eMMC (solo 16 MB QSPI NOR). Dedicare `PHY3` a uno storage NVMe locale per modulo evita di sacrificare porte PCIe 5.0/AXLink e azzera il collo di bottiglia di caricamento pesi su host PCIe 3.0 x4 con 24 GB RAM. | `a256s-docs/configurations.md`, `high_speed.md` |

---

## 3. Alternative Valutate e Riservate

- **Cubo 3D `Q_3` puro (grado 3 su tutte e 3 le porte `PHY0/1/2`) con host su `PHY3` (PCIe 3.0 x1):** scartata come baseline perche, se AXLink 1.0 non supportasse 8 nodi o se il runtime `AXCL` richiedesse `PCIe5-0` come Endpoint, la scheda resterebbe bloccata. Puo essere rivalutata in una futura Rev. 2 solo se Gate 0 conferma pieno supporto AXLink multi-hop 8+ nodi e `AXCL` su `PHY3`.
- **Scheda carrier `TorusCore-A2` (2 moduli single-side, 1 solo PCB) + 4 schede per 1 TB:** piu semplice meccanicamente, ma richiede **4 slot x16** in 8 slot fisici per raggiungere 1 TB (impossibile su workstation ATX standard come la Z370P D3). Rimane comunque valida come **fase intermedia di bring-up** popolando solo `PCB-A` (`M0, M1` = 256 GB) a Gate 4.

## 4. Revisioni Arbitrate `pcb-pm` (G1-G3)

Tutte le decisioni emerse dalla revisione multi-agente (`pcb-architect`, `pcb-dfm-ipc`, `pcb-power`, `pcb-emc`, `pcb-si-pi`, `pcb-highspeed`) sono registrate in **`DESIGN_SPEC.md` (`D-01..D-11`)**, in particolare: `12V-2x6` `SENSE0/1` letti da `U_MCU`, eFuse `>= 25 A` (+ `4 A` su `+12V_SLOT`), 2x buck `3.3 V 6 A`, `J_PWR_INT` 6-pin `>= 25 A`, `PCB-A` `1.57 +/- 0.13 mm` PCIe CEM, Panasonic **Megtron 6 HVLP** (scartato `TU-872SLK`), stripline interna `L10`/`L8` stubless + `L3` backdrill, clock domain separato con XO locale `<= 80 fs`, riposizionamento `J_INT2` / `J_INT1`, Z Dual-Slot `33.38 mm` con tasche induttori `>= 3.80 mm`, vapor chamber `R_th,sa <= 0.115 C/W` e bonding 0V multipunto su dissipatore e backplate.
