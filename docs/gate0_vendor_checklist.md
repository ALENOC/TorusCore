<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Gate 0: Vendor Technical Verification Checklist (Axera & Microchip)

Nessun congelamento dello schematico o acquisto di PCB deve iniziare prima di aver ricevuto risposta scritta ai punti bloccanti di questa checklist e di aver chiuso i relativi tag `[VERIFY]` in `docs/toruscore_a4_spec.md`.

---

## 1. Axera Semiconductor (A256S / AX8860P SOM)

### Punti Bloccanti da Chiudere

| ID | Tema | Impatto su `TorusCore-A4 / A8` | Stato |
| :---: | :--- | :--- | :---: |
| **AX-1** | **AXLink 1.0 a 8 nodi (Ring / multi-hop):** l'SDK attuale (`AXCL` / `ax-llm` / `vLLM`) supporta 1 dominio AXLink continuo da **8 moduli A256S** (Ring chiuso via cavi MCIO 4i tra 2 schede), o il limite corrente e 4 moduli per dominio? | Determina se `TorusCore-A8` gira in `TP=8` nativo su AXLink o in `2x TP=4 + PP=2` via PCIe | OPEN |
| **AX-2** | **Co-esistenza `PHY0` (PCIe EP x4) + `PHY1` (AXLink x4):** sappiamo da `system_control.md` che il boot strap `1011` forza `PCIe5-0` in modalita **x8** disabilitando `PCIe5-1`. Avviando da eMMC/NOR/NVMe, possiamo configurare `PHY0` come **PCIe Endpoint x4** verso uno switch PCIe mantenendo **`PHY1` e `PHY2` entrambi attivi come AXLink 1.0 x4**? | Bloccante per l'architettura Ring su 4/8 nodi | OPEN |
| **AX-3** | **Boot variante 128 GB su `PHY3` (PCIe 3.0 x1):** la variante 128 GB monta QSPI NOR 16 MB senza eMMC. BootROM / U-Boot supportano il boot del sistema operativo Linux da un SSD NVMe connesso sul SerDes condiviso **`PHY3` (`PCIe 3.0 x1`)**, oppure il boot NVMe richiede una porta `PCIe 5.0`? | Determina l'uso degli slot M.2 2230 su `PHY3` | OPEN |
| **AX-4** | **Requisiti di clock AXLink 1.0 & RX termination:** AXLink 1.0 tra moduli sulla stessa scheda e tra 2 schede richiede un **common 100 MHz REFCLK**, oppure supporta **per-PHY independent REFCLK / SRIS** (necessario per lo split clock domain `<= 80 fs` su host PCIe 3.0 datati)? Confermare terminazione interna RX (`85` vs `100 Ohm`) e perdita canale dB @ 16 GHz. | Determina lo split clock domain e il margine SI | OPEN |
| **AX-5** | **Connettore LPCAMM2 644-pin & Commerciale:** MPN esatto del socket carrier LPCAMM2 644-pin (fornitore, CAD/footprint, coordinate X esatte di `VSYS_5V0` vs `PHY2`, compatibilita VIPPO Type VII, finitura **ENIG standard vs thick-Au**, tolleranza `VSYS_5V0` e coppia di serraggio viti), piu prezzo/MOQ/lead-time dei moduli A256S (32/64/128 GB) e del devkit. | Bloccante per footprint PCB, meccanica, buck keep-out e budget BOM | OPEN |


---

## 2. Microchip Technology (Switchtec PFX Gen 4: `PM40028` / `PM40036`)

### Punti Bloccanti da Chiudere

| ID | Tema | Impatto su `TorusCore-A4` | Stato |
| :---: | :--- | :--- | :---: |
| **MC-1** | **Accesso portale NDA & Datasheet completi `PM40028B1-F3EI` / `PM40036B1-F3EI`:** ball map completo 753-BBGA, **pitch esatto ball e diametro pad substrato**, Hardware Design Guide, schema di riferimento e conferma ufficiale della **pin-to-pin compatibility** tra 28 lane (`x8` up) e 36 lane (`x16` up) sullo stesso PCB. | Bloccante per simbolo/footprint KiCad e sbroglio upstream x16 | OPEN |
| **MC-2** | **Power rails, correnti, TDP `PM40036` e sequencing Switchtec:** elenco esatto delle tensioni richieste (core, SerDes analogici, IO), tolleranze, consumo worst-case a 28 e **36 lane Gen 4 attivi** (verifica limite slot legacy 25 W), `T_Jmax`, `R_th,JC` e sequenza di accensione/spegnimento. | Bloccante per progettazione VRM switch e dissipatore dedicato su `PCB-A` | OPEN |
| **MC-3** | **SPI Config Flash & Tool ChipLink:** capacita e MPN approvati della memoria Flash di configurazione, pinout header di debug per **Microchip ChipLink** e licenza/accesso software per generare l'immagine partizioni (`x8/x16` up + `4x x4` down + `1x x4` M.2). | Bloccante per bring-up e validazione eye-diagram | OPEN |
| **MC-4** | **Peer-to-Peer DMA & Retrocompatibilita PCIe 3.0 x4:** conferma funzionamento P2P tra le 4 porte downstream x4 e degradazione automatica upstream fino a **PCIe 3.0 x4** su motherboard legacy non-bifurcated (es. chipset Intel Z370). | Validazione a Gate 2 su scheda eval | OPEN |
| **MC-5** | **Evaluation Board & Supply:** disponibilita di una scheda di valutazione `PM40028`/`PM40036` (o PFX Gen 4 equivalente) e lead time corrente per 5-25 pezzi di `PM40028B1-F3EI` / `PM40036B1-F3EI`. | Pianificazione prototipi e Gate 2 | OPEN |

