<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/banner-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/banner-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/banner-wide-dark.svg">
    <img src="../assets/logo/banner-wide-light.svg" width="100%" alt="TorusCore. Vier KI-Module, 512 GB LPDDR5X-Speicher, eine PCIe-Karte.">
  </picture>
</p>

<p align="center">
  <a href="#project-status"><img src="../assets/badges/status.svg" height="28" alt="Status: Entwurfsphase"></a>
  <a href="../decisions_a4.md"><img src="../assets/badges/revision.svg" height="28" alt="Revision 1.8"></a>
  <a href="../../hardware/README.md"><img src="../assets/badges/kicad.svg" height="28" alt="KiCad 10"></a>
  <a href="../../LICENSES/CERN-OHL-S-2.0.txt"><img src="../assets/badges/hardware.svg" height="28" alt="Hardware-Lizenz: CERN-OHL-S-2.0"></a>
  <a href="../../firmware/LICENSE"><img src="../assets/badges/firmware.svg" height="28" alt="Firmware-Lizenz: MIT"></a>
  <a href="../../software/LICENSE"><img src="../assets/badges/software.svg" height="28" alt="Software-Lizenz: Apache-2.0"></a>
  <a href="../../LICENSES/CC-BY-SA-4.0.txt"><img src="../assets/badges/docs.svg" height="28" alt="Lizenz der Dokumente: CC BY-SA 4.0"></a>
</p>

<p align="center">
  <a href="../../README.md">English</a> ·
  <a href="README.it.md">Italiano</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <b>Deutsch</b> ·
  <a href="README.pt-BR.md">Português</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a> ·
  <a href="README.hi.md">हिन्दी</a> ·
  <a href="README.ar.md">العربية</a>
</p>

> [!WARNING]
> **Prototyp, noch nie gebaut. Die Platinen nicht bestellen und nicht nachbauen.** Entwurfsphase, Revision 1.8. Alle Platinen sind geroutet, aber es gibt noch keine Karte. Jede Zahl auf diesen Seiten ist eine Berechnung, keine Messung. Die Bilder sind Computergrafiken. Siehe [Projektstatus](#project-status).

TorusCore ist eine Open-Hardware-Trägerkarte, die große Sprachmodelle auf einem normalen PC ausführt. Sie trägt vier [Axera-A256S-Module](https://www.axera-tech.com/en/product/3296.html). Sie verbindet sie zu einem Ring und kühlt sie im Platz einer normalen Dual-Slot-PCIe-Karte.

<p align="center">
  <a href="#the-card">Karte</a> &nbsp;·&nbsp;
  <a href="#the-boards">Platinen</a> &nbsp;·&nbsp;
  <a href="#cooling">Kühlung</a> &nbsp;·&nbsp;
  <a href="#heatsink">Kühlkörper</a> &nbsp;·&nbsp;
  <a href="../simulations/README.md">Simulationen</a> &nbsp;·&nbsp;
  <a href="#project-status">Status</a> &nbsp;·&nbsp;
  <a href="#help-the-project">Mithelfen</a> &nbsp;·&nbsp;
  <a href="#documents">Dokumente</a>
</p>

<p><img src="../assets/renders/card-front.webp" width="100%" alt="Komplette TorusCore-A4-Karte mit Kühlkörper, Luftkanal, zwei Lüftern und der Brücke an der Oberkante"></p>

<a id="the-card"></a>

## Die Karte

| | Eine Karte | Zwei Karten |
| :--- | :---: | :---: |
| KI-Module | 4 | 8 |
| LPDDR5X-Speicher, bis zu | 512&nbsp;GB | 2&nbsp;x 512&nbsp;GB |
| Module, die ein Modell nutzen kann | 4 | 4 pro Karte |
| Bandbreite, GB/s | 1.092 | 2.184 |
| Rechen&shy;leistung, TOPS (FP4) | 1.024 | 2.048 |
| Abwärme bei Nennlast | 234&nbsp;W | 468&nbsp;W |

LPDDR5X ist die stromsparende Variante von DDR5-Speicher. Speicher, Bandbreite und Rechenleistung sind Spitzenwerte aus dem Datenblatt des Moduls. Für den größten Speicherausbau braucht man Module mit 128&nbsp;GB. Diese Module haben keinen eingebauten Massenspeicher. Deshalb sind die ersten Karten mit Modulen zu 32 oder 64&nbsp;GB geplant, also bis zu 256&nbsp;GB pro Karte.

**Nennlast** bedeutet, dass jedes Modul mit seiner höchsten Dauerleistung von 50&nbsp;W arbeitet. Die übrigen Teile der Karte kommen mit 34&nbsp;W dazu.

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/blocks-dark.svg">
  <img src="../assets/charts/blocks-light.svg" width="100%" alt="Blockschaltbild: vier Module im Ring, ein PCIe-Switch zum Steckplatz des PCs, SFP+ und USB-C">
</picture>
</p>

- **Wenig Daten laufen über den PC-Steckplatz.** Die Module tauschen die großen Datenmengen direkt über den Ring auf der Karte aus. Der PC schickt nur die Frage und erhält den Text der Antwort, das sind sehr wenige Daten. Deshalb reicht eine PCIe-3.0-x4-Verbindung mit etwa 3,5 GB/s. Ihre Geschwindigkeit zählt vor allem beim Laden eines Modells, und die Module können es auch von ihren eigenen SSDs laden.
- **Passt in gängige PCs.** Die Karte hat einen PCIe-Stecker in voller Größe, nutzt aber nur vier Lanes. Ein Switch auf der Karte teilt sie zwischen den Modulen auf, daher muss das Mainboard den Steckplatz nicht aufteilen.
- **Schneller Ring.** Die Module tauschen Daten über AXLink mit 32 GT/s aus und belasten den Steckplatz des PCs nicht.
- **Eigener Massenspeicher.** Jedes Modul hat einen Steckplatz für eine M.2-2230-SSD.
- **Eigenes Netzwerk.** Zwei SFP+-Ports bieten Verbindungen mit 10 Gb/s zu anderen Rechnern. Die Module M0 und M1 nutzen entweder ihre SSD oder ihren SFP+-Port, nicht beides zugleich.
- **Günstige Platinen.** Alle Trägerplatinen verwenden denselben Aufbau mit 8 Lagen. Bauteile und unbestückte Platinen kosten etwa $396 pro Karte. Die Buchsen der Brücke kommen mit etwa $39 dazu. Module, Kühlung und die unbestückte Brückenplatine sind nicht enthalten.

> [!NOTE]
> **Bauteile können sich mit der Zeit ändern.** TorusCore hat ein Ziel: eine Plattform für KI-Inferenz zum niedrigstmöglichen Preis, gebaut mit Bauteilen, die man wirklich kaufen kann. Preise und Lagerbestände ändern sich mit dem Markt. Spätere Revisionen können daher einige Bauteile durch günstigere oder leichter erhältliche ersetzen. Ein Ersatz muss dieselbe Funktion erfüllen und dieselben Prüfungen bestehen. Die [Stückliste](../bom_carrier_a4.md) zeigt die aktuelle Auswahl und das Datum der Preise.

<a id="in-a-pc"></a>

## Im PC

<p><img src="../assets/renders/pc-one-card.webp" width="100%" alt="Offener PC mit einer TorusCore-Karte, Netzteil, Mainboard, Arbeitsspeicher und Kabeln"></p>

Eine Karte belegt zwei Slots in einem normalen ATX-Gehäuse. Sie braucht ein eigenes Stromkabel vom Netzteil.

<a id="two-cards"></a>

### Zwei Karten

<p><img src="../assets/renders/pc-two-cards.webp" width="100%" alt="Offener PC mit zwei TorusCore-Karten, Netzteil, Mainboard, Arbeitsspeicher und Kabeln"></p>

Zwei Karten sitzen in benachbarten Steckplätzen. Jede hat ihre eigene Brücke, ihren eigenen Ring aus vier Modulen und ihr eigenes Stromkabel. Der PC verteilt die Anfragen auf die beiden Karten. Die Bilder zeigen die zwei Karten mit der vorgeschlagenen A8-Brücke, siehe Hinweis unten.

> [!NOTE]
> **TorusCore-A8 ist ein Vorschlag, die Zustimmung von Axera steht noch aus.** Eine hohe Brücke würde die beiden Karten zu einem einzigen Ring aus acht Modulen verbinden. Die öffentlichen Axera-Dokumente beschreiben nur Systeme mit zwei und vier Modulen. Baue diese Brücke nicht, bevor Axera den größeren Ring bestätigt. Die Trägerplatinen sind schon dafür vorbereitet.

<p align="center">
  <a href="../assets/renders/pc-cards.webp"><img src="../assets/renders/pc-cards.webp" width="400" alt="Die zwei Karten mit der vorgeschlagenen A8-Brücke aus der Nähe"></a>
  <a href="../assets/renders/pc-rear.webp"><img src="../assets/renders/pc-rear.webp" width="400" alt="Rückseite des PCs mit den zwei belüfteten Slotblechen"></a>
</p>

<a id="the-boards"></a>

## Die Platinen

Zwei Trägerplatinen liegen sich gegenüber, dazwischen sitzt der Kühlkörper. Eine dritte, kleine Platine verbindet sie.

<a id="carriers"></a>

### Trägerplatinen

<p><img src="../assets/renders/pcb-a-assembled.webp" width="100%" alt="PCB-A mit Bauteilen, ohne Module"></p>

**PCB-A, untere Platine.** 312 x 111 mm, 469 Bauteile. Plätze für die Module M0 und M1, PCIe-Kontaktleiste und Switch, 12-V-Eingang, SFP+, USB-C.

<p><img src="../assets/renders/pcb-b-assembled.webp" width="100%" alt="PCB-B mit Bauteilen, ohne Module"></p>

**PCB-B, obere Platine.** 245 x 98 mm, 190 Bauteile. Plätze für die Module M2 und M3 und zwei M.2-Laufwerke. Sie wird mit der Bestückungsseite nach unten montiert.

<a id="modules"></a>

### Module

<p><img src="../assets/renders/module-mounting.webp" width="100%" alt="Zwei Module über PCB-A mit ihrem Andruckverbinder, Abstandsbolzen und Schrauben"></p>

Jedes Modul wird von fünf M2.5-Schrauben in Gewindebolzen gehalten. Der Verbinder zwischen Modul und Trägerplatine wird angepresst, nicht gelötet: Die Trägerplatine hat nur Goldpads, daher kann man ein Modul austauschen.

<a id="bridge"></a>

### Brücke

<p align="center">
  <a href="../assets/renders/bridge-a4.webp"><img src="../assets/renders/bridge-a4.webp" width="400" alt="Brücke für eine Karte mit acht Buchsen"></a>
  <a href="../assets/renders/bridge-a8.webp"><img src="../assets/renders/bridge-a8.webp" width="400" alt="Brücke für zwei Karten mit sechzehn Buchsen"></a>
</p>

Die Brücke ersetzt Kabel zwischen den Platinen. Sie wird auf Goldkontakte gesteckt, die in kleinen Aussparungen der Oberkante sitzen. Die kurze Version verbindet die zwei Platinen einer Karte. Die hohe Version verbindet zwei Karten und ist ein Vorschlag, die Zustimmung von Axera steht noch aus. [So funktioniert die Brücke](../bridges.md).

<a id="bare-boards"></a>

### Unbestückte Platinen

<p align="center">
  <a href="../assets/renders/pcb-a-bare-top.webp"><img src="../assets/renders/pcb-a-bare-top.webp" width="400" alt="Unbestückte PCB-A, Oberseite"></a>
  <a href="../assets/renders/pcb-a-bare-bottom.webp"><img src="../assets/renders/pcb-a-bare-bottom.webp" width="400" alt="Unbestückte PCB-A, Unterseite"></a>
  <a href="../assets/renders/pcb-b-bare-top.webp"><img src="../assets/renders/pcb-b-bare-top.webp" width="400" alt="Unbestückte PCB-B, Oberseite"></a>
  <a href="../assets/renders/pcb-b-bare-bottom.webp"><img src="../assets/renders/pcb-b-bare-bottom.webp" width="400" alt="Unbestückte PCB-B, Unterseite"></a>
</p>

Ober- und Unterseite von PCB-A, dann von PCB-B. Die Ausschnitte schaffen Platz für die Speicherchips unter den Modulen. Zum Vergrößern ein Bild anklicken.

<a id="cooling"></a>

## Kühlung

<p><img src="../assets/renders/flow-3d.webp" width="100%" alt="Animation der Luft: Sie tritt an den Lüftern ein, erwärmt sich im Kühlkörper und verlässt die Karte durch das Gitter des Slotblechs"></p>

Zwei 40-mm-Lüfter drücken Luft durch einen abgedichteten Kanal. Ein [Kühlkörper](#heatsink) aus Kupfer berührt alle vier Module gleichzeitig, zwei von unten und zwei von oben. Die Luft verlässt den PC durch das Gitter des Slotblechs. Die Animation zeigt eine [3D-Strömungsberechnung](../simulations/airflow.md) mit ausgeblendeten Abdeckungen. Die Farbe zeigt die Lufttemperatur.

<p><img src="../assets/renders/card-exploded.webp" width="100%" alt="Explosionsansicht der Karte"></p>

Von oben nach unten: Backplate, PCB-B, Kühlkörper mit Kanal und Lüftern, PCB-A, Backplate. Die Brücke sitzt an der Oberkante.

<p align="center">
  <a href="../assets/renders/card-bracket.webp"><img src="../assets/renders/card-bracket.webp" width="400" alt="Karte von der Seite des Slotblechs"></a>
  <a href="../assets/renders/bracket-grille.webp"><img src="../assets/renders/bracket-grille.webp" width="400" alt="Slotblech mit Gitter und Öffnungen für SFP+ und USB-C"></a>
  <a href="../assets/renders/card-fans.webp"><img src="../assets/renders/card-fans.webp" width="400" alt="Karte von der Lüfterseite"></a>
  <a href="../assets/renders/heatsink-fins.webp"><img src="../assets/renders/heatsink-fins.webp" width="400" alt="Kühlkörperlamellen bei ausgeblendeter oberer Platte"></a>
</p>

Die Bilder stammen aus den CAD-Dateien des Projekts. Das aufgedruckte Logo ist nur zur Veranschaulichung gezeichnet.

<a id="heatsink"></a>

## Kühlkörper

<p><img src="../assets/renders/heatsink.webp" width="100%" alt="Der Kühlkörper allein: zwei Kupferplatten mit flachen Heatpipes, erhöhtes Kupfer für Chips und Speicher, Aluminiumlamellen zwischen den Platten"></p>

Die Hauptchips der Module haben keinen Deckel: Der Kühlkörper berührt das blanke Silizium, nur 12,8 x 10,0 mm. Deshalb hat er **erhöhtes Kupfer** dort, wo die Wärme entsteht: einen Block auf jedem Hauptchip und eine Schiene auf je zwei Speicherchips. **Heatpipes**, geschlossene Kupferrohre mit etwas Wasser darin, leiten die Wärme entlang der Karte. Dünne Aluminiumlamellen geben sie an die Luft ab.

<p><img src="../assets/renders/heatsink-parts.webp" width="100%" alt="Die Teile des Kühlkörpers auseinandergezogen"></p>

| Teil | Zahl | Maße in mm |
| :--- | ---: | ---: |
| Flache Heatpipes | 8 | 2,0 x 8,3 x 174 |
| Kupferblöcke für die Hauptchips | 4 | 24 x 24 x 1,0 |
| Kupferschienen für den Speicher | 8 | 12 x 40 x 1,0 |
| Aluminium&shy;lamellen | 54 | 0,2 dick |
| Kompletter Kühlkörper, 567 g | 1 | 176 x 80 x 19 |

- **Für einen niedrigen Preis gemacht.** Er braucht nur gängige Teile, einen Lötvorgang und einen Fräsgang pro Seite. So können ihn auch kleine Werkstätten anbieten.
- **Die Heatpipes sitzen fest.** Sie sind über ihre ganze Länge verlötet, zwischen den Lamellen auf der einen Seite und den Kupferschienen und Blöcken auf der anderen. In der Berechnung belastet ein Stoß von 50 g das Lot mit höchstens 1,0 MPa. Bei 100 °C hält es 15,6 MPa aus. Ein Muster muss das bestätigen.
- **Dateien für den Hersteller:** [Zeichnung (PDF)](../../hardware/mechanical/toruscore_a4_heatsink_drawing.pdf) und [3D-Modell (STEP)](../../hardware/mechanical/toruscore_a4_heatsink.step).

> [!WARNING]
> **Noch nicht bestellen, auch nicht als Muster.** Die Höhe des Hauptchips ist noch offen: Axera muss sie bestätigen, oder ein echtes Modul muss gemessen werden.

Die [Seite zum Kühlkörper](../heatsink.md) nennt alle Teile, Toleranzen, Temperaturen und was man einen Hersteller fragen sollte (auf Englisch).

<a id="simulations"></a>

## Simulationen

| Prüfung | Wert | Grenze |
| :--- | ---: | ---: |
| Chip&shy;temperatur, 215 W, 35 °C Luft | 77,8&nbsp;°C | 80&nbsp;°C |
| Wärmste Luft an den Lüftern, leiser Satz mit 215 W / starker Satz mit 200 W | 35 / 45&nbsp;°C | - |
| Lüfter&shy;geräusch, während ein Modell antwortet | 44&nbsp;dBA | 38&nbsp;dBA |
| Kleinstes Auge der 32 schnellen Lanes | 56,7&nbsp;mV<br>0,53&nbsp;UI | min. 15&nbsp;mV<br>0,30&nbsp;UI |
| Dämpfung der schlech&shy;testen 32-GT/s-Lane, eine Karte, Nennwerte | 26,2&nbsp;dB | 28&nbsp;dB |
| Dieselbe Lane, ungünstig&shy;ster Fall beim Material | 29,0&nbsp;dB | 28&nbsp;dB |
| Größter Spannungs&shy;abfall | 2,4% | 5% |
| Regelfehler der Platinen (DRC und ERC) | 0 | 0 |
| Kollisionen zwischen Teilen in 3D | 0 | 0 |

**Nennwerte** und **ungünstigster Fall** beschreiben das Platinenmaterial. Die Nennwerte gelten für eine typische Charge des Standardlaminats. Der ungünstigste Fall ist eine Charge desselben Laminats mit 20% mehr Dämpfung. Das ist eine Annahme des Projekts, kein gemessener Wert ([genaue Bedeutung](../simulations/signal-integrity.md#what-nominal-and-worst-case-mean)).

Es gab noch keine unabhängige Prüfung. Zwei Zeilen der Tabelle liegen über ihrem Zielwert. Die erste ist das Geräusch: Die kleinen blanken Chips, die SSDs und der PCIe-Switch brauchen mehr Luft als geplant. Die zweite ist die Dämpfung: Im ungünstigsten Fall beim Material verlieren 4 der 16 Lanes zwischen PCB-A und PCB-B mehr als 28 dB. Ihre Augen bleiben im Modell offen. Im vorgeschlagenen Ring aus zwei Karten liegt eine Lane auch mit Nennwerten über dem Zielwert. Bei 10 Gb/s liegen im Modell alle Kupferwege der beiden SFP+-Ports unter dem Grenzwert von 8,2 dB, mit dem Standardlaminat. [Schnelle Signale](../simulations/signal-integrity.md) erklärt die Gründe und die Möglichkeiten.

### Schnelle Lanes

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/eye-diagram-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-dark.svg">
  <img src="../assets/charts/eye-diagram-light.svg" width="100%" alt="Augendiagramme der schwächsten Lane auf einer Platine und der schwächsten Lane über die Brücke. Beide Augen sind größer als das rote Testauge.">
</picture>
</p>

Die Module tauschen ihre Daten über 32 Lanes aus, jede mit 32 GT/s. Das Bild zeigt die beiden schwächsten im Modell. Die leere Fläche in der Mitte ist das **Auge**: Dort kann der Empfänger eine 1 von einer 0 unterscheiden. Die rote Raute ist das kleinste Auge, mit dem ein Empfänger für PCIe 5.0, einen öffentlichen Standard mit gleicher Geschwindigkeit, noch arbeiten muss. Alle 32 Lanes haben ein größeres Auge. [So liest man ein Augendiagramm](../simulations/signal-integrity.md#eye-diagrams-of-the-32-lanes).

### Temperatur und Geräusch

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/operating-points-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-dark.svg">
  <img src="../assets/charts/operating-points-light.svg" width="100%" alt="Chip- und Speichertemperatur und Lüftergeräusch in sechs Betriebszuständen">
</picture>
</p>

**Alle Tests, mit Daten und Befehlen:**

- [Temperatur und Geräusch](../simulations/thermal.md)
- [Luftströmung im Kanal](../simulations/airflow.md)
- [Schnelle Signale](../simulations/signal-integrity.md)
- [Stromversorgung](../simulations/power-integrity.md)
- [Prüfungen von Platinen und Zusammenbau](../simulations/board-checks.md)

<a id="project-status"></a>

## Projektstatus

Routing und 3D-Zusammenbau sind abgeschlossen. Die Fertigung ist zurückgestellt, bis diese Punkte geklärt sind:

- **Höhe des Hauptchips.** Die öffentlichen Axera-Dokumente nennen 2,00, 2,44 und 3,97 mm. Der Kühlkörper hängt von diesem Wert ab.
- **Modulverbinder und Schrauben.** Axera muss die Teilenummer, das Landmuster und die Befestigung des Moduls bestätigen.
- **32-GT/s-Verbindungen.** Die Brücke erhöht die Dämpfung. Das Signal muss mit den elektrischen Modellen von Axera und vom Buchsenhersteller geprüft werden. Der vorgeschlagene Ring aus zwei Karten braucht ein besseres Material oder kürzere Leiterbahnen.
- **Taktausgänge des PCIe-Switches.** Das öffentliche Datenblatt sagt nicht, ob sie Widerstände nach Masse brauchen. Diodes muss vor der Fertigung antworten, denn die Antwort kann die Platinen ändern.
- **Luftstrom und Temperatur.** Die Reserven sind klein. Sie müssen an einem Muster gemessen werden.
- **Platinenhersteller.** Lagenaufbau, Impedanz und Goldkontakte brauchen eine Bestätigung und einen Testcoupon.
- **Controller-Firmware.** Sie ist geschrieben und besteht ihre Tests auf einem PC und in einem Emulator, lief aber noch nie auf einer Karte. Ihre Temperaturgrenzen stammen aus dem Wärmemodell und müssen durch Messungen bestätigt werden.

Die vollständige Liste steht in [docs/status.md](../status.md). Die Fragen an Axera stehen in [docs/gate0_vendor_checklist.md](../gate0_vendor_checklist.md).

<a id="help-the-project"></a>

## Beim Projekt mithelfen

Dieses Projekt macht eine einzelne Person nebenbei. Jede Hilfe nützt, und **unabhängige Prüfungen sind sehr willkommen**: Schaltpläne, Platinen, Stromversorgung, schnelle Signale, Kühlung, Mechanik oder Texte.

Wenn du etwas findest, das korrigiert werden sollte, [eröffne bitte ein Issue](https://github.com/ALENOC/TorusCore/issues/new/choose) und wähle das passende Formular. Die Formulare fragen nach der Stelle des Fehlers und nach einer Quelle. So lässt sich jede Meldung schnell prüfen:

| Formular | Wofür |
| :--- | :--- |
| Design error | Ein Fehler in Schaltplänen, Platinen, Stückliste oder Mechanik |
| Independent review | Das Ergebnis einer Prüfung, auch wenn alles korrekt ist |
| Simulation or calculation | Eine Zahl oder ein Modell, das nicht richtig aussieht |
| Document or translation | Ein falscher, unklarer oder schlecht übersetzter Text |
| Proposal | Eine Idee für eine Änderung |

[CONTRIBUTING.md](../../CONTRIBUTING.md) enthält die wenigen Regeln, die zu beachten sind.

<a id="documents"></a>

## Dokumente

- [DESIGN_SPEC.md](../../DESIGN_SPEC.md): Hauptspezifikation, Entscheidungen und Befunde
- [docs/simulations](../simulations/README.md): alle Simulationsergebnisse
- [docs/bridges.md](../bridges.md): Brückenplatinen für eine und zwei Karten
- [docs/toruscore_a4_spec.md](../toruscore_a4_spec.md): Funktionsweise der Karte, erwartete Geschwindigkeit
- [docs/heatsink.md](../heatsink.md): Kühlkörper: Teile, Zeichnung, Hinweise zur Herstellung
- [docs/thermal_cooling_design_a4.md](../thermal_cooling_design_a4.md): Auslegung der Kühlung
- [docs/bom_carrier_a4.md](../bom_carrier_a4.md): Stückliste und Kosten
- [docs/mcu_pinout_a4.md](../mcu_pinout_a4.md): Pins des Mikrocontrollers und Einschaltreihenfolge
- [docs/decisions_a4.md](../decisions_a4.md): Entwurfsentscheidungen und Revisionen
- [hardware](../../hardware/README.md): KiCad-10-Projekte, 3D-Modelle und CAD
- [firmware](../../firmware/README.md): Firmware des Controllers, Tests und Servicewerkzeug
- [LICENSING.md](../../LICENSING.md): die Lizenzen im Detail

<details>
<summary><b>Wichtigste Bauteile</b></summary>

| Funktion | Bauteil |
| :--- | :--- |
| KI-Modul | Axera A256S (AX8860P) |
| PCIe-Switch | Diodes PI7C9X3G808GP |
| Controller | STM32G030C8T6 |
| Takt&shy;versorgung | LMK6H, 2x PI6CB33802, PI6CB33402 |
| Modul&shy;versorgung | 4x TPS548B28, 5 V |
| Buchsen der Brücke | TE 2327679-1 |
| Lüfter | 2x San Ace 40 9GA0412P3J01 |
| Platinen | 8 Lagen (Brücke 10), NP-175F, schwarz, ENIG |

</details>

<details>
<summary><b>Prüfungen wiederholen</b></summary>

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

Für die Platinen braucht man KiCad 10. Die anderen Tests sind auf der jeweiligen Simulationsseite aufgeführt.

</details>

<a id="licensing"></a>

## Lizenzen

TorusCore ist Open Hardware. Du darfst es nutzen, ändern, bauen und verkaufen. Wenn du eine geänderte Version der Hardware oder der Dokumente weitergibst, musst du deine Änderungen unter derselben Lizenz veröffentlichen.

| Inhalt | Lizenz |
| :--- | :--- |
| Hardware | [CERN-OHL-S-2.0](../../LICENSES/CERN-OHL-S-2.0.txt) |
| Firmware | [MIT](../../firmware/LICENSE) |
| Software | [Apache-2.0](../../software/LICENSE) |
| Dokumente, Logo und Bilder | [CC-BY-SA-4.0](../../LICENSES/CC-BY-SA-4.0.txt) |
| 3D-Modell des Axera-Moduls | [MIT](../../LICENSES/MIT.txt), Copyright Axera |

[LICENSING.md](../../LICENSING.md) erklärt, was du darfst, was du musst und welches Material von anderen stammt.

<a id="support-the-project"></a>

## Das Projekt unterstützen

TorusCore existiert heute nur als Entwurf. Der nächste Schritt ist echte Hardware: die ersten Platinen fertigen und die vier KI-Module kaufen, um sie zu testen. Das ist der teuerste Teil des Projekts. Wenn du diese Karte laufen sehen willst, hilft eine Spende in beliebiger Höhe, die Platinen und Module zu bezahlen.

<p align="center">
  <a href="https://buymeacoffee.com/alenoc">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/buy-me-a-coffee-dark.svg">
      <img src="../assets/logo/buy-me-a-coffee-light.svg" width="280" alt="Spendiere mir einen Kaffee">
    </picture>
  </a>
</p>

<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/designed-in-italy-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-wide-dark.svg">
    <img src="../assets/logo/designed-in-italy-wide-light.svg" width="100%" alt="Entworfen in Italien">
  </picture>
</p>
