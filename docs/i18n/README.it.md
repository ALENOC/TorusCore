<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/banner-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/banner-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/banner-wide-dark.svg">
    <img src="../assets/logo/banner-wide-light.svg" width="100%" alt="TorusCore. Quattro moduli AI, 512 GB di memoria LPDDR5X, una sola scheda PCIe.">
  </picture>
</p>

<p align="center">
  <a href="#project-status"><img src="../assets/badges/status.svg" height="28" alt="Stato: fase di progettazione"></a>
  <a href="../decisions_a4.md"><img src="../assets/badges/revision.svg" height="28" alt="Revisione 1.8"></a>
  <a href="../../hardware/README.md"><img src="../assets/badges/kicad.svg" height="28" alt="KiCad 10"></a>
  <a href="../../LICENSES/CERN-OHL-S-2.0.txt"><img src="../assets/badges/hardware.svg" height="28" alt="Licenza hardware: CERN-OHL-S-2.0"></a>
  <a href="../../firmware/LICENSE"><img src="../assets/badges/firmware.svg" height="28" alt="Licenza firmware: MIT"></a>
  <a href="../../software/LICENSE"><img src="../assets/badges/software.svg" height="28" alt="Licenza software: Apache-2.0"></a>
  <a href="../../LICENSES/CC-BY-SA-4.0.txt"><img src="../assets/badges/docs.svg" height="28" alt="Licenza documenti: CC BY-SA 4.0"></a>
</p>

<p align="center">
  <a href="../../README.md">English</a> ·
  <b>Italiano</b> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.pt-BR.md">Português</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a> ·
  <a href="README.hi.md">हिन्दी</a> ·
  <a href="README.ar.md">العربية</a>
</p>

> [!WARNING]
> **Prototipo mai costruito. Non ordinare e non costruire le schede.** Fase di progettazione, revisione 1.8. Tutti i circuiti stampati sono sbrogliati, ma non esiste nessuna scheda. Ogni cifra in queste pagine è un calcolo, non una misura, e le immagini sono disegni al computer. Vedi [Stato del progetto](#project-status).

TorusCore è una scheda carrier open hardware che esegue modelli linguistici di grandi dimensioni su un normale PC. Ospita quattro [moduli Axera A256S](https://www.axera-tech.com/en/product/3296.html), li collega ad anello e li raffredda nello spazio di una normale scheda PCIe a doppio slot.

<p align="center">
  <a href="#the-card">Scheda</a> &nbsp;·&nbsp;
  <a href="#the-boards">Circuiti stampati</a> &nbsp;·&nbsp;
  <a href="#cooling">Raffreddamento</a> &nbsp;·&nbsp;
  <a href="#heatsink">Dissipatore</a> &nbsp;·&nbsp;
  <a href="../simulations/README.md">Simulazioni</a> &nbsp;·&nbsp;
  <a href="#project-status">Stato</a> &nbsp;·&nbsp;
  <a href="#help-the-project">Aiuta</a> &nbsp;·&nbsp;
  <a href="#documents">Documenti</a>
</p>

<p><img src="../assets/renders/card-front.webp" width="100%" alt="Scheda TorusCore-A4 completa con dissipatore, condotto, due ventole e il ponticello sul bordo superiore"></p>

<a id="the-card"></a>

## La scheda

| | Una scheda | Due schede |
| :--- | :---: | :---: |
| Moduli AI | 4 | 8 |
| Memoria LPDDR5X, fino a | 512&nbsp;GB | 2&nbsp;x 512&nbsp;GB |
| Moduli usabili da un solo modello | 4 | 4 per scheda |
| Banda, GB/s | 1.092 | 2.184 |
| Potenza di calcolo, TOPS (FP4) | 1.024 | 2.048 |
| Calore a carico nominale | 234&nbsp;W | 468&nbsp;W |

LPDDR5X è il tipo a basso consumo della memoria DDR5. Memoria, banda e potenza di calcolo sono i valori di picco del data sheet del modulo. La memoria massima richiede moduli da 128&nbsp;GB. Questi moduli non hanno una memoria di archiviazione interna. Per questo le prime schede sono previste con moduli da 32 o 64&nbsp;GB, fino a 256&nbsp;GB per scheda.

**Carico nominale** significa che ogni modulo lavora alla sua massima potenza continua, 50&nbsp;W. Le altre parti della scheda aggiungono 34&nbsp;W.

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/blocks-dark.svg">
  <img src="../assets/charts/blocks-light.svg" width="100%" alt="Schema a blocchi: quattro moduli ad anello, uno switch PCIe verso lo slot del PC, SFP+ e USB-C">
</picture>
</p>

- **Pochi dati passano dallo slot del PC.** I moduli si scambiano i dati pesanti direttamente, tramite l'anello sulla scheda. Il PC invia solo la domanda e riceve il testo della risposta: sono pochissimi dati. Per questo basta un collegamento PCIe 3.0 x4, circa 3,5 GB/s. La sua velocità conta soprattutto mentre si carica un modello, e i moduli possono caricarlo anche dai propri SSD.
- **Adatta ai PC comuni.** La scheda ha un connettore PCIe a grandezza piena ma usa solo quattro lane. Uno switch sulla scheda le condivide tra i moduli, quindi la scheda madre non deve dividere lo slot.
- **Anello veloce.** I moduli si scambiano i dati tramite AXLink a 32 GT/s e non caricano lo slot del PC.
- **Archiviazione propria.** Ogni modulo ha uno slot per SSD M.2 2230.
- **Rete propria.** Due porte SFP+ offrono collegamenti a 10 Gb/s verso altre macchine. I moduli M0 e M1 usano l'SSD oppure la porta SFP+, non entrambi insieme.
- **Circuiti stampati economici.** Tutte le schede carrier usano lo stesso stack a 8 strati. Componenti e circuiti stampati nudi costano circa $396 per scheda. I connettori del ponticello aggiungono circa $39. Moduli, raffreddamento e circuito stampato nudo del ponticello non sono inclusi.

> [!NOTE]
> **I componenti possono cambiare nel tempo.** TorusCore ha un solo obiettivo: una piattaforma per l'inferenza AI al prezzo più basso possibile, costruita con componenti che si possono davvero comprare. Prezzi e disponibilità seguono il mercato, quindi le revisioni successive potranno sostituire alcuni componenti con altri più economici o più facili da trovare. Il sostituto deve mantenere la funzione e superare le stesse verifiche. La [lista dei componenti](../bom_carrier_a4.md) mostra la scelta attuale e la data del prezzo.

<a id="in-a-pc"></a>

## In un PC

<p><img src="../assets/renders/pc-one-card.webp" width="100%" alt="PC aperto con una scheda TorusCore, alimentatore, scheda madre, memoria e cavi"></p>

Una scheda occupa due slot di un normale case ATX. Ha bisogno di un proprio cavo di alimentazione dall'alimentatore.

<a id="two-cards"></a>

### Due schede

<p><img src="../assets/renders/pc-two-cards.webp" width="100%" alt="PC aperto con due schede TorusCore, alimentatore, scheda madre, memoria e cavi"></p>

Le due schede stanno in slot vicini. Ognuna ha il proprio ponticello, il proprio anello di quattro moduli e il proprio cavo di alimentazione. Il PC divide le richieste tra le due schede. Le immagini mostrano le due schede unite dal ponticello A8 proposto, vedi la nota qui sotto.

> [!NOTE]
> **TorusCore-A8 è una proposta, in attesa dell'approvazione di Axera.** Un solo ponticello alto unirebbe le due schede in un unico anello di otto moduli. I documenti pubblici di Axera descrivono solo sistemi da due e quattro moduli: non costruire questo ponticello prima che Axera confermi l'anello più grande. Le schede carrier sono già predisposte.

<p align="center">
  <a href="../assets/renders/pc-cards.webp"><img src="../assets/renders/pc-cards.webp" width="400" alt="Le due schede unite dal ponticello A8 proposto, vista ravvicinata"></a>
  <a href="../assets/renders/pc-rear.webp"><img src="../assets/renders/pc-rear.webp" width="400" alt="Retro del PC con le due staffe forate"></a>
</p>

<a id="the-boards"></a>

## I circuiti stampati

Due circuiti stampati carrier si fronteggiano, con il dissipatore in mezzo. Un terzo, piccolo, li unisce.

<a id="carriers"></a>

### Carrier

<p><img src="../assets/renders/pcb-a-assembled.webp" width="100%" alt="PCB-A con i componenti, senza moduli"></p>

**PCB-A, scheda inferiore.** 312 x 111 mm, 469 componenti. Sedi per i moduli M0 e M1, connettore a pettine PCIe e switch, ingresso 12 V, SFP+, USB-C.

<p><img src="../assets/renders/pcb-b-assembled.webp" width="100%" alt="PCB-B con i componenti, senza moduli"></p>

**PCB-B, scheda superiore.** 245 x 98 mm, 190 componenti. Sedi per i moduli M2 e M3 e due unità M.2. È montata a faccia in giù.

<a id="modules"></a>

### Moduli

<p><img src="../assets/renders/module-mounting.webp" width="100%" alt="Due moduli sopra PCB-A con il connettore a pressione, i distanziali e le viti"></p>

Ogni modulo è fissato con cinque viti M2.5 in distanziali filettati. Il connettore tra modulo e carrier è a pressione, non saldato: il carrier ha solo piazzole dorate, quindi un modulo si può sostituire.

<a id="bridge"></a>

### Ponticello

<p align="center">
  <a href="../assets/renders/bridge-a4.webp"><img src="../assets/renders/bridge-a4.webp" width="400" alt="Ponticello per una scheda con otto connettori"></a>
  <a href="../assets/renders/bridge-a8.webp"><img src="../assets/renders/bridge-a8.webp" width="400" alt="Ponticello per due schede con sedici connettori"></a>
</p>

Il ponticello sostituisce i cavi tra i circuiti stampati. Si innesta su contatti dorati posti in piccoli incavi del bordo superiore. La versione bassa unisce i due circuiti stampati di una scheda. La versione alta unisce due schede ed è una proposta, in attesa dell'approvazione di Axera. [Come funziona il ponticello](../bridges.md).

<a id="bare-boards"></a>

### Circuiti stampati nudi

<p align="center">
  <a href="../assets/renders/pcb-a-bare-top.webp"><img src="../assets/renders/pcb-a-bare-top.webp" width="400" alt="Circuito stampato nudo PCB-A, lato superiore"></a>
  <a href="../assets/renders/pcb-a-bare-bottom.webp"><img src="../assets/renders/pcb-a-bare-bottom.webp" width="400" alt="Circuito stampato nudo PCB-A, lato inferiore"></a>
  <a href="../assets/renders/pcb-b-bare-top.webp"><img src="../assets/renders/pcb-b-bare-top.webp" width="400" alt="Circuito stampato nudo PCB-B, lato superiore"></a>
  <a href="../assets/renders/pcb-b-bare-bottom.webp"><img src="../assets/renders/pcb-b-bare-bottom.webp" width="400" alt="Circuito stampato nudo PCB-B, lato inferiore"></a>
</p>

Lato superiore e inferiore di PCB-A, poi di PCB-B. Le aperture lasciano spazio ai chip di memoria sotto i moduli. Seleziona un'immagine per ingrandirla.

<a id="cooling"></a>

## Raffreddamento

<p><img src="../assets/renders/flow-3d.webp" width="100%" alt="Animazione dell'aria: entra dalle ventole, si scalda nel dissipatore ed esce dalla griglia della staffa"></p>

Due ventole da 40 mm spingono l'aria in un condotto sigillato. Un [dissipatore](#heatsink) in rame tocca tutti e quattro i moduli insieme, due da sotto e due da sopra. L'aria esce dal PC attraverso la griglia della staffa. L'animazione mostra un [calcolo 3D del flusso](../simulations/airflow.md) con le coperture nascoste. Il colore indica la temperatura dell'aria.

<p><img src="../assets/renders/card-exploded.webp" width="100%" alt="Vista esplosa della scheda"></p>

Dall'alto in basso: piastra di alluminio, PCB-B, dissipatore con condotto e ventole, PCB-A, piastra di alluminio. Il ponticello è sul bordo superiore.

<p align="center">
  <a href="../assets/renders/card-bracket.webp"><img src="../assets/renders/card-bracket.webp" width="400" alt="Scheda vista dal lato della staffa"></a>
  <a href="../assets/renders/bracket-grille.webp"><img src="../assets/renders/bracket-grille.webp" width="400" alt="Staffa con griglia e aperture per SFP+ e USB-C"></a>
  <a href="../assets/renders/card-fans.webp"><img src="../assets/renders/card-fans.webp" width="400" alt="Scheda vista dal lato delle ventole"></a>
  <a href="../assets/renders/heatsink-fins.webp"><img src="../assets/renders/heatsink-fins.webp" width="400" alt="Alette del dissipatore con la piastra superiore nascosta"></a>
</p>

Le immagini provengono dai file CAD del progetto. Il logo stampato è disegnato a scopo illustrativo.

<a id="heatsink"></a>

## Dissipatore

<p><img src="../assets/renders/heatsink.webp" width="100%" alt="Il dissipatore da solo: due piastre di rame con heat pipe piatte, rialzi in rame per chip e memoria, alette di alluminio tra le piastre"></p>

I chip principali dei moduli non hanno coperchio: il dissipatore tocca il silicio nudo, solo 12,8 x 10,0 mm. Per questo ha **rialzi in rame** dove nasce il calore: un blocco su ogni chip principale e una barra ogni due chip di memoria. Le **heat pipe**, tubi di rame chiusi con poca acqua dentro, portano il calore lungo la scheda. Sottili alette di alluminio lo cedono all'aria.

<p><img src="../assets/renders/heatsink-parts.webp" width="100%" alt="I pezzi del dissipatore separati"></p>

| Pezzo | N. | Misure in mm |
| :--- | ---: | ---: |
| Heat pipe piatte | 8 | 2,0 x 8,3 x 174 |
| Blocchi di rame per i chip principali | 4 | 24 x 24 x 1,0 |
| Barre di rame per la memoria | 8 | 12 x 40 x 1,0 |
| Alette di alluminio | 54 | spessore 0,2 |
| Dissipatore completo, 567 g | 1 | 176 x 80 x 19 |

- **Pensato per costare poco.** Servono solo pezzi comuni, una saldatura e una fresatura per lato, quindi anche piccole officine possono offrirlo.
- **Le heat pipe restano ferme al loro posto.** Sono saldate per tutta la lunghezza, tra le alette da un lato e le barre e i blocchi di rame dall'altro. Nel calcolo un urto di 50 g carica la saldatura con 1,0 MPa al massimo. A 100 °C la saldatura regge 15,6 MPa. Un campione deve confermarlo.
- **File per il costruttore:** [disegno (PDF)](../../hardware/mechanical/toruscore_a4_heatsink_drawing.pdf) e [modello 3D (STEP)](../../hardware/mechanical/toruscore_a4_heatsink.step).

> [!WARNING]
> **Non ordinarlo ancora, nemmeno come campione.** L'altezza del chip principale è ancora aperta: deve confermarla Axera, oppure va misurato un modulo reale.

La [pagina del dissipatore](../heatsink.md) riporta tutti i pezzi, le tolleranze, le temperature e che cosa chiedere a un costruttore (in inglese).

<a id="simulations"></a>

## Simulazioni

| Verifica | Valore | Limite |
| :--- | ---: | ---: |
| Tempe&shy;ratura dei chip, 215 W, aria a 35 °C | 77,8&nbsp;°C | 80&nbsp;°C |
| Aria più calda alle ventole, kit silenzioso con 215 W / potente con 200 W | 35 / 45&nbsp;°C | - |
| Rumore delle ventole mentre un modello risponde | 44&nbsp;dBA | 38&nbsp;dBA |
| Occhio più piccolo delle 32 lane veloci | 56,7&nbsp;mV<br>0,53&nbsp;UI | almeno 15&nbsp;mV<br>0,30&nbsp;UI |
| Perdita della lane a 32 GT/s peggiore, una scheda, nominale | 26,2&nbsp;dB | 28&nbsp;dB |
| La stessa lane, materiale del circuito nel caso peggiore | 29,0&nbsp;dB | 28&nbsp;dB |
| Massima caduta di tensione | 2,4% | 5% |
| Errori sulle regole del circuito (DRC e ERC) | 0 | 0 |
| Interfe&shy;renze tra compo&shy;nenti in 3D | 0 | 0 |

**Nominale** e **caso peggiore** descrivono il materiale del circuito. Nominale è un lotto tipico del laminato standard. Caso peggiore è un lotto dello stesso laminato con il 20% di perdita in più. È un'ipotesi del progetto, non un valore misurato ([significato esatto](../simulations/signal-integrity.md#what-nominal-and-worst-case-mean)).

Non è ancora stata fatta nessuna revisione indipendente. Due righe della tabella superano l'obiettivo. La prima è il rumore: i piccoli chip nudi, gli SSD e lo switch PCIe hanno bisogno di più aria del previsto. La seconda è la perdita: con il materiale nel caso peggiore 4 delle 16 lane tra PCB-A e PCB-B perdono più di 28 dB. Nel modello i loro occhi restano aperti. Nell'anello proposto di due schede una lane supera l'obiettivo anche con i valori nominali. A 10 Gb/s tutti i tratti di rame delle due porte SFP+ sono sotto il limite di 8,2 dB nel modello, con il laminato standard. [Segnali veloci](../simulations/signal-integrity.md) spiega le cause e le possibili soluzioni.

### Lane veloci

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/eye-diagram-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-dark.svg">
  <img src="../assets/charts/eye-diagram-light.svg" width="100%" alt="Diagrammi a occhio della lane più debole su un solo circuito e della più debole che passa dal ponticello. I due occhi sono più grandi dell'occhio di prova rosso.">
</picture>
</p>

I moduli si scambiano i dati su 32 lane, ognuna a 32 GT/s. L'immagine mostra le due più deboli nel modello. L'area vuota al centro è l'**occhio**: lì il ricevitore distingue un 1 da uno 0. Il rombo rosso è l'occhio più piccolo con cui un ricevitore PCIe 5.0, uno standard pubblico con la stessa velocità, deve ancora funzionare. Tutte le 32 lane hanno un occhio più grande. [Come leggere un diagramma a occhio](../simulations/signal-integrity.md#eye-diagrams-of-the-32-lanes).

### Temperatura e rumore

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/operating-points-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-dark.svg">
  <img src="../assets/charts/operating-points-light.svg" width="100%" alt="Temperatura di chip e memoria e rumore delle ventole in sei condizioni di funzionamento">
</picture>
</p>

**Tutti i test, con dati e comandi:**

- [Temperatura e rumore](../simulations/thermal.md)
- [Flusso d'aria nel condotto](../simulations/airflow.md)
- [Segnali veloci](../simulations/signal-integrity.md)
- [Alimentazione](../simulations/power-integrity.md)
- [Verifiche di circuiti e assemblaggio](../simulations/board-checks.md)

<a id="project-status"></a>

## Stato del progetto

Sbroglio e assemblaggio 3D sono completi. La produzione è ferma finché questi punti non sono chiusi:

- **Altezza del chip principale.** I documenti pubblici di Axera indicano 2,00, 2,44 e 3,97 mm. Il dissipatore dipende da questo valore.
- **Connettore e viti del modulo.** Axera deve confermare il codice del componente, il land pattern e il modo di fissare il modulo.
- **Collegamenti a 32 GT/s.** Il ponticello aggiunge perdite. Il segnale va verificato con i modelli elettrici di Axera e del produttore dei connettori, e l'anello proposto a due schede richiede un materiale migliore o piste più corte.
- **Uscite di clock dello switch PCIe.** La scheda tecnica pubblica non dice se servono resistenze verso massa. Diodes deve rispondere prima della produzione, perché la risposta può cambiare le schede.
- **Flusso d'aria e temperatura.** I margini sono ridotti. Serve una misura su un campione.
- **Produttore dei circuiti stampati.** Stack, impedenza e contatti dorati richiedono una conferma e un coupon di prova.
- **Firmware del controller.** È scritto e supera i test su PC e in un emulatore, ma non è mai stato eseguito su una scheda. I suoi limiti di temperatura vengono dal modello termico e vanno confermati con misure.

L'elenco completo è in [docs/status.md](../status.md). Le domande per Axera sono in [docs/gate0_vendor_checklist.md](../gate0_vendor_checklist.md).

<a id="help-the-project"></a>

## Aiuta il progetto

Questo progetto è portato avanti da una sola persona, part time. Ogni aiuto è utile, e **le revisioni indipendenti sono molto benvenute**: schemi, circuiti stampati, alimentazione, segnali veloci, raffreddamento, meccanica o testi.

Se trovi qualcosa da correggere, [apri una issue](https://github.com/ALENOC/TorusCore/issues/new/choose) e scegli il modulo adatto. I moduli chiedono il punto dell'errore e una fonte, così ogni segnalazione si può verificare in fretta:

| Modulo | A cosa serve |
| :--- | :--- |
| Errore di progetto (Design error) | Un errore in schemi, circuiti stampati, lista dei componenti o meccanica |
| Revisione indipendente (Independent review) | Il risultato di una revisione, anche quando è tutto corretto |
| Simulazione o calcolo (Simulation or calculation) | Un numero o un modello che non convince |
| Documento o traduzione (Document or translation) | Un testo sbagliato, poco chiaro o tradotto male |
| Proposta (Proposal) | Un'idea per una modifica |

[CONTRIBUTING.md](../../CONTRIBUTING.md) contiene le poche regole da seguire.

<a id="documents"></a>

## Documenti

- [DESIGN_SPEC.md](../../DESIGN_SPEC.md): specifica principale, decisioni e rilievi
- [docs/simulations](../simulations/README.md): tutti i risultati delle simulazioni
- [docs/bridges.md](../bridges.md): ponticelli per una e due schede
- [docs/toruscore_a4_spec.md](../toruscore_a4_spec.md): come funziona la scheda, velocità prevista
- [docs/heatsink.md](../heatsink.md): dissipatore: pezzi, disegno, come farlo costruire
- [docs/thermal_cooling_design_a4.md](../thermal_cooling_design_a4.md): progetto del raffreddamento
- [docs/bom_carrier_a4.md](../bom_carrier_a4.md): lista dei componenti e costo
- [docs/mcu_pinout_a4.md](../mcu_pinout_a4.md): pin del microcontrollore e sequenza di accensione
- [docs/decisions_a4.md](../decisions_a4.md): scelte di progetto e revisioni
- [hardware](../../hardware/README.md): progetti KiCad 10, modelli 3D e CAD
- [firmware](../../firmware/README.md): firmware del controller, test e strumento di servizio
- [LICENSING.md](../../LICENSING.md): le licenze in dettaglio

<details>
<summary><b>Componenti principali</b></summary>

| Funzione | Componente |
| :--- | :--- |
| Modulo AI | Axera A256S (AX8860P) |
| Switch PCIe | Diodes PI7C9X3G808GP |
| Controller | STM32G030C8T6 |
| Clock | LMK6H, 2x PI6CB33802, PI6CB33402 |
| Alimentazione dei moduli | 4x TPS548B28, 5 V |
| Connettori del ponticello | TE 2327679-1 |
| Ventole | 2x San Ace 40 9GA0412P3J01 |
| Circuiti stampati | 8 strati (ponticello 10), NP-175F, nero, ENIG |

</details>

<details>
<summary><b>Ripetere le verifiche</b></summary>

```bash
python3 docs/calc/check_a4.py
python3 docs/calc/check_bridge17.py
python3 docs/calc/lane_coupling.py --boards
python3 hardware/scripts/build_bom.py --check
python3 docs/calc/check_docs.py
python3 docs/calc/thermal_a4.py
python3 docs/calc/thermal_sim_a4.py
python3 docs/calc/heatsink_a4.py
for f in TorusCore_A4_Base TorusCore_A4_Mezz TorusBridge_A4 TorusBridge_A8; do
  kicad-cli sch erc --severity-all --exit-code-violations hardware/$f/$f.kicad_sch
  kicad-cli pcb drc --refill-zones --severity-all --schematic-parity --exit-code-violations hardware/$f/$f.kicad_pcb
done
```

Per i circuiti stampati serve KiCad 10. Gli altri test sono elencati in ogni pagina di simulazione.

</details>

<a id="licensing"></a>

## Licenze

TorusCore è open hardware. Puoi usarlo, modificarlo, costruirlo e venderlo. Se condividi una versione modificata dell'hardware o dei documenti, devi pubblicare le tue modifiche con la stessa licenza.

| Contenuto | Licenza |
| :--- | :--- |
| Hardware | [CERN-OHL-S-2.0](../../LICENSES/CERN-OHL-S-2.0.txt) |
| Firmware | [MIT](../../firmware/LICENSE) |
| Software | [Apache-2.0](../../software/LICENSE) |
| Documenti, logo e immagini | [CC-BY-SA-4.0](../../LICENSES/CC-BY-SA-4.0.txt) |
| Modello 3D del modulo Axera | [MIT](../../LICENSES/MIT.txt), copyright Axera |

[LICENSING.md](../../LICENSING.md) spiega cosa puoi fare, cosa devi fare e quale materiale proviene da altri.

<a id="support-the-project"></a>

## Sostieni il progetto

Oggi TorusCore esiste solo come progetto. Il prossimo passo è l'hardware vero: realizzare i primi circuiti stampati e comprare i quattro moduli AI per provarli. È la parte più costosa del progetto. Se vuoi vedere questa scheda funzionare, una donazione di qualsiasi importo aiuta a pagare i circuiti stampati e i moduli.

<p align="center">
  <a href="https://buymeacoffee.com/alenoc">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/buy-me-a-coffee-dark.svg">
      <img src="../assets/logo/buy-me-a-coffee-light.svg" width="280" alt="Offrimi un caffè">
    </picture>
  </a>
</p>

<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/designed-in-italy-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-wide-dark.svg">
    <img src="../assets/logo/designed-in-italy-wide-light.svg" width="100%" alt="Progettato in Italia">
  </picture>
</p>
