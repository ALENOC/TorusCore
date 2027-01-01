<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/banner-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/banner-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/banner-wide-dark.svg">
    <img src="../assets/logo/banner-wide-light.svg" width="100%" alt="TorusCore. Cuatro módulos de IA, 512 GB de memoria LPDDR5X, una sola tarjeta PCIe.">
  </picture>
</p>

<p align="center">
  <a href="#project-status"><img src="../assets/badges/status.svg" height="28" alt="Estado: fase de diseño"></a>
  <a href="../decisions_a4.md"><img src="../assets/badges/revision.svg" height="28" alt="Revisión 1.8"></a>
  <a href="../../hardware/README.md"><img src="../assets/badges/kicad.svg" height="28" alt="KiCad 10"></a>
  <a href="../../LICENSES/CERN-OHL-S-2.0.txt"><img src="../assets/badges/hardware.svg" height="28" alt="Licencia del hardware: CERN-OHL-S-2.0"></a>
  <a href="../../firmware/LICENSE"><img src="../assets/badges/firmware.svg" height="28" alt="Licencia del firmware: MIT"></a>
  <a href="../../software/LICENSE"><img src="../assets/badges/software.svg" height="28" alt="Licencia del software: Apache-2.0"></a>
  <a href="../../LICENSES/CC-BY-SA-4.0.txt"><img src="../assets/badges/docs.svg" height="28" alt="Licencia de los documentos: CC BY-SA 4.0"></a>
</p>

<p align="center">
  <a href="../../README.md">English</a> ·
  <a href="README.it.md">Italiano</a> ·
  <b>Español</b> ·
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
> **Prototipo nunca construido. No pida ni fabrique las placas.** Fase de diseño, revisión 1.8. Todas las placas están ruteadas, pero no existe ninguna tarjeta. Cada cifra de estas páginas es un cálculo, no una medición, y las imágenes son dibujos por ordenador. Véase [Estado del proyecto](#project-status).

TorusCore es una tarjeta portadora de hardware abierto que ejecuta grandes modelos de lenguaje en un PC normal. Aloja cuatro [módulos Axera A256S](https://www.axera-tech.com/en/product/3296.html), los une en anillo y los refrigera dentro del espacio de una tarjeta PCIe estándar de doble ranura.

<p align="center">
  <a href="#the-card">Tarjeta</a> &nbsp;·&nbsp;
  <a href="#the-boards">Placas</a> &nbsp;·&nbsp;
  <a href="#cooling">Refrigeración</a> &nbsp;·&nbsp;
  <a href="#heatsink">Disipador</a> &nbsp;·&nbsp;
  <a href="../simulations/README.md">Simulaciones</a> &nbsp;·&nbsp;
  <a href="#project-status">Estado</a> &nbsp;·&nbsp;
  <a href="#help-the-project">Ayuda</a> &nbsp;·&nbsp;
  <a href="#documents">Documentos</a>
</p>

<p><img src="../assets/renders/card-front.webp" width="100%" alt="Tarjeta TorusCore-A4 completa con disipador, conducto, dos ventiladores y el puente en el borde superior"></p>

<a id="the-card"></a>

## La tarjeta

| | Una tarjeta | Dos tarjetas |
| :--- | :---: | :---: |
| Módulos de IA | 4 | 8 |
| Memoria LPDDR5X, hasta | 512&nbsp;GB | 2&nbsp;x 512&nbsp;GB |
| Módulos que puede usar un modelo | 4 | 4 por tarjeta |
| Ancho de banda, GB/s | 1.092 | 2.184 |
| Cómputo, TOPS (FP4) | 1.024 | 2.048 |
| Calor con carga nominal | 234&nbsp;W | 468&nbsp;W |

LPDDR5X es el tipo de bajo consumo de la memoria DDR5. La memoria, el ancho de banda y el cómputo son valores de pico de la hoja de datos del módulo. La memoria máxima necesita módulos de 128&nbsp;GB. Estos módulos no tienen almacenamiento interno. Por eso las primeras tarjetas se prevén con módulos de 32 o 64&nbsp;GB, hasta 256&nbsp;GB por tarjeta.

**Carga nominal** significa que cada módulo trabaja a su potencia continua máxima, 50&nbsp;W. Las demás partes de la tarjeta añaden 34&nbsp;W.

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/blocks-dark.svg">
  <img src="../assets/charts/blocks-light.svg" width="100%" alt="Diagrama de bloques: cuatro módulos en anillo, un switch PCIe hacia la ranura del PC, SFP+ y USB-C">
</picture>
</p>

- **Pocos datos pasan por la ranura del PC.** Los módulos intercambian los datos pesados directamente, por el anillo de la tarjeta. El PC solo envía la pregunta y recibe el texto de la respuesta: son muy pocos datos. Por eso basta un enlace PCIe 3.0 x4, unos 3,5 GB/s. Su velocidad importa sobre todo mientras se carga un modelo, y los módulos también pueden cargarlo desde sus propios SSD.
- **Compatible con PC comunes.** La tarjeta tiene un conector PCIe de tamaño completo, pero usa solo cuatro carriles. Un switch en la tarjeta los reparte entre los módulos, así que la placa base no tiene que dividir la ranura.
- **Anillo rápido.** Los módulos intercambian datos por AXLink a 32 GT/s y no cargan la ranura del PC.
- **Almacenamiento propio.** Cada módulo tiene una ranura para SSD M.2 2230.
- **Red propia.** Dos puertos SFP+ ofrecen enlaces de 10 Gb/s con otras máquinas. Los módulos M0 y M1 usan su SSD o su puerto SFP+, no ambos a la vez.
- **Placas de bajo coste.** Todas las placas portadoras usan el mismo apilado de 8 capas. Los componentes y las placas desnudas cuestan unos $396 por tarjeta. Los zócalos del puente añaden unos $39. No se incluyen los módulos, la refrigeración ni la placa desnuda del puente.

> [!NOTE]
> **Los componentes pueden cambiar con el tiempo.** TorusCore tiene un objetivo: una plataforma de inferencia de IA al precio más bajo posible, hecha con componentes que de verdad se puedan comprar. Los precios y las existencias cambian con el mercado, así que las revisiones posteriores pueden sustituir algunos componentes por otros más baratos o más fáciles de encontrar. El sustituto debe mantener la función y superar las mismas comprobaciones. La [lista de componentes](../bom_carrier_a4.md) muestra la elección actual y la fecha del precio.

<a id="in-a-pc"></a>

## En un PC

<p><img src="../assets/renders/pc-one-card.webp" width="100%" alt="PC abierto con una tarjeta TorusCore, fuente de alimentación, placa base, memoria y cables"></p>

Una tarjeta ocupa dos ranuras de una caja ATX normal. Necesita su propio cable de alimentación desde la fuente.

<a id="two-cards"></a>

### Dos tarjetas

<p><img src="../assets/renders/pc-two-cards.webp" width="100%" alt="PC abierto con dos tarjetas TorusCore, fuente de alimentación, placa base, memoria y cables"></p>

Las dos tarjetas van en ranuras vecinas. Cada una tiene su propio puente, su propio anillo de cuatro módulos y su propio cable de alimentación. El PC reparte las peticiones entre las dos tarjetas. Las imágenes muestran las dos tarjetas unidas por el puente A8 propuesto, vea la nota de abajo.

> [!NOTE]
> **TorusCore-A8 es una propuesta, pendiente de la aprobación de Axera.** Un puente alto uniría las dos tarjetas en un solo anillo de ocho módulos. Los documentos públicos de Axera solo describen sistemas de dos y cuatro módulos: no construya este puente antes de que Axera confirme el anillo más grande. Las placas portadoras ya están preparadas para él.

<p align="center">
  <a href="../assets/renders/pc-cards.webp"><img src="../assets/renders/pc-cards.webp" width="400" alt="Las dos tarjetas unidas por el puente A8 propuesto, vista de cerca"></a>
  <a href="../assets/renders/pc-rear.webp"><img src="../assets/renders/pc-rear.webp" width="400" alt="Parte trasera del PC con las dos chapas ventiladas"></a>
</p>

<a id="the-boards"></a>

## Las placas

Dos placas portadoras están enfrentadas, con el disipador entre ellas. Una tercera placa, pequeña, las une.

<a id="carriers"></a>

### Placas portadoras

<p><img src="../assets/renders/pcb-a-assembled.webp" width="100%" alt="PCB-A con sus componentes, sin módulos"></p>

**PCB-A, placa inferior.** 312 x 111 mm, 469 componentes. Sitios para los módulos M0 y M1, conector de borde PCIe y switch, entrada de 12 V, SFP+, USB-C.

<p><img src="../assets/renders/pcb-b-assembled.webp" width="100%" alt="PCB-B con sus componentes, sin módulos"></p>

**PCB-B, placa superior.** 245 x 98 mm, 190 componentes. Sitios para los módulos M2 y M3 y dos unidades M.2. Se monta boca abajo.

<a id="modules"></a>

### Módulos

<p><img src="../assets/renders/module-mounting.webp" width="100%" alt="Dos módulos sobre la PCB-A con su conector a presión, separadores y tornillos"></p>

Cada módulo se sujeta con cinco tornillos M2.5 en separadores roscados. El conector entre el módulo y la portadora va a presión, sin soldar: la portadora solo tiene pads dorados, así que un módulo se puede sustituir.

<a id="bridge"></a>

### Puente

<p align="center">
  <a href="../assets/renders/bridge-a4.webp"><img src="../assets/renders/bridge-a4.webp" width="400" alt="Puente para una tarjeta con ocho zócalos"></a>
  <a href="../assets/renders/bridge-a8.webp"><img src="../assets/renders/bridge-a8.webp" width="400" alt="Puente para dos tarjetas con dieciséis zócalos"></a>
</p>

El puente sustituye a los cables entre las placas. Se inserta a presión sobre contactos dorados situados en pequeños rebajes del borde superior. La versión corta une las dos placas de una tarjeta. La versión alta une dos tarjetas y es una propuesta, pendiente de la aprobación de Axera. [Cómo funciona el puente](../bridges.md).

<a id="bare-boards"></a>

### Placas desnudas

<p align="center">
  <a href="../assets/renders/pcb-a-bare-top.webp"><img src="../assets/renders/pcb-a-bare-top.webp" width="400" alt="Placa desnuda PCB-A, cara superior"></a>
  <a href="../assets/renders/pcb-a-bare-bottom.webp"><img src="../assets/renders/pcb-a-bare-bottom.webp" width="400" alt="Placa desnuda PCB-A, cara inferior"></a>
  <a href="../assets/renders/pcb-b-bare-top.webp"><img src="../assets/renders/pcb-b-bare-top.webp" width="400" alt="Placa desnuda PCB-B, cara superior"></a>
  <a href="../assets/renders/pcb-b-bare-bottom.webp"><img src="../assets/renders/pcb-b-bare-bottom.webp" width="400" alt="Placa desnuda PCB-B, cara inferior"></a>
</p>

Cara superior e inferior de la PCB-A, y después de la PCB-B. Las aberturas dejan sitio a los chips de memoria bajo los módulos. Seleccione una imagen para ampliarla.

<a id="cooling"></a>

## Refrigeración

<p><img src="../assets/renders/flow-3d.webp" width="100%" alt="Animación del aire: entra por los ventiladores, se calienta en el disipador y sale por la rejilla de la chapa"></p>

Dos ventiladores de 40 mm empujan el aire por un conducto sellado. Un [disipador](#heatsink) de cobre toca los cuatro módulos a la vez, dos desde abajo y dos desde arriba. El aire sale del PC por la rejilla de la chapa. La animación muestra un [cálculo 3D del flujo](../simulations/airflow.md) con las tapas ocultas. El color indica la temperatura del aire.

<p><img src="../assets/renders/card-exploded.webp" width="100%" alt="Vista despiezada de la tarjeta"></p>

De arriba abajo: placa trasera, PCB-B, disipador con conducto y ventiladores, PCB-A, placa trasera. El puente está en el borde superior.

<p align="center">
  <a href="../assets/renders/card-bracket.webp"><img src="../assets/renders/card-bracket.webp" width="400" alt="Tarjeta vista desde el lado de la chapa"></a>
  <a href="../assets/renders/bracket-grille.webp"><img src="../assets/renders/bracket-grille.webp" width="400" alt="Chapa con rejilla y aberturas para SFP+ y USB-C"></a>
  <a href="../assets/renders/card-fans.webp"><img src="../assets/renders/card-fans.webp" width="400" alt="Tarjeta vista desde el lado de los ventiladores"></a>
  <a href="../assets/renders/heatsink-fins.webp"><img src="../assets/renders/heatsink-fins.webp" width="400" alt="Aletas del disipador con la placa superior oculta"></a>
</p>

Las imágenes salen de los archivos CAD del proyecto. El logotipo impreso está dibujado como ilustración.

<a id="heatsink"></a>

## Disipador

<p><img src="../assets/renders/heatsink.webp" width="100%" alt="El disipador solo: dos placas de cobre con tubos de calor planos, cobre elevado para chips y memoria, aletas de aluminio entre las placas"></p>

Los chips principales de los módulos no tienen tapa: el disipador toca el silicio desnudo, de solo 12,8 x 10,0 mm. Por eso tiene **cobre elevado** donde nace el calor: un bloque sobre cada chip principal y una barra sobre cada dos chips de memoria. Los **tubos de calor**, tubos de cobre cerrados con un poco de agua dentro, llevan el calor a lo largo de la tarjeta. Unas aletas finas de aluminio lo pasan al aire.

<p><img src="../assets/renders/heatsink-parts.webp" width="100%" alt="Las piezas del disipador separadas"></p>

| Pieza | Cant. | Medidas en mm |
| :--- | ---: | ---: |
| Tubos de calor planos | 8 | 2,0 x 8,3 x 174 |
| Bloques de cobre para los chips principales | 4 | 24 x 24 x 1,0 |
| Barras de cobre para la memoria | 8 | 12 x 40 x 1,0 |
| Aletas de aluminio | 54 | 0,2 de grosor |
| Disipador completo, 567 g | 1 | 176 x 80 x 19 |

- **Pensado para costar poco.** Solo necesita piezas comunes, una soldadura y un fresado por lado, así que también pueden ofrecerlo talleres pequeños.
- **Los tubos de calor quedan firmes en su sitio.** Están soldados en toda su longitud, entre las aletas por un lado y las barras y los bloques de cobre por el otro. En el cálculo, un golpe de 50 g carga la soldadura con 1,0 MPa como máximo. A 100 °C la soldadura aguanta 15,6 MPa. Una muestra debe confirmarlo.
- **Archivos para el fabricante:** [plano (PDF)](../../hardware/mechanical/toruscore_a4_heatsink_drawing.pdf) y [modelo 3D (STEP)](../../hardware/mechanical/toruscore_a4_heatsink.step).

> [!WARNING]
> **No lo pidas todavía, ni siquiera como muestra.** La altura del chip principal sigue abierta: Axera debe confirmarla o hay que medir un módulo real.

La [página del disipador](../heatsink.md) tiene todas las piezas, las tolerancias, las temperaturas y qué preguntar a un fabricante (en inglés).

<a id="simulations"></a>

## Simulaciones

| Prueba | Valor | Límite |
| :--- | ---: | ---: |
| Tempe&shy;ratura de los chips, 215 W, aire a 35 °C | 77,8&nbsp;°C | 80&nbsp;°C |
| Aire más caliente en los ventila&shy;dores, kit silencioso con 215 W / potente con 200 W | 35 / 45&nbsp;°C | - |
| Ruido de los ventila&shy;dores mientras responde un modelo | 44&nbsp;dBA | 38&nbsp;dBA |
| Ojo más pequeño de los 32 carriles rápidos | 56,7&nbsp;mV<br>0,53&nbsp;UI | al menos 15&nbsp;mV<br>0,30&nbsp;UI |
| Pérdida del peor carril de 32 GT/s, una tarjeta, nominal | 26,2&nbsp;dB | 28&nbsp;dB |
| El mismo carril, material de placa en el peor caso | 29,0&nbsp;dB | 28&nbsp;dB |
| Mayor caída de tensión | 2,4% | 5% |
| Errores de reglas de la placa (DRC y ERC) | 0 | 0 |
| Colisiones entre compo&shy;nentes en 3D | 0 | 0 |

**Nominal** y **peor caso** describen el material de la placa. Nominal es un lote típico del laminado estándar. El peor caso es un lote del mismo laminado con un 20% más de pérdida. Es una hipótesis del proyecto, no un valor medido ([significado exacto](../simulations/signal-integrity.md#what-nominal-and-worst-case-mean)).

Todavía no se ha hecho ninguna revisión independiente. Dos líneas de la tabla superan su objetivo. La primera es el ruido: los pequeños chips desnudos, los SSD y el switch PCIe necesitan más aire de lo previsto. La segunda es la pérdida: con el material en el peor caso, 4 de los 16 carriles entre PCB-A y PCB-B pierden más de 28 dB. En el modelo, sus ojos siguen abiertos. En el anillo propuesto de dos tarjetas, un carril supera el objetivo también con valores nominales. A 10 Gb/s, todos los tramos de cobre de los dos puertos SFP+ están por debajo del límite de 8,2 dB en el modelo, con el laminado estándar. [Señales rápidas](../simulations/signal-integrity.md) explica las causas y las opciones.

### Carriles rápidos

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/eye-diagram-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-dark.svg">
  <img src="../assets/charts/eye-diagram-light.svg" width="100%" alt="Diagramas de ojo del carril más débil en una sola placa y del más débil que pasa por el puente. Los dos ojos son más grandes que el ojo de prueba rojo.">
</picture>
</p>

Los módulos intercambian datos por 32 carriles, cada uno a 32 GT/s. La imagen muestra los dos más débiles del modelo. La zona vacía del centro es el **ojo**: ahí el receptor distingue un 1 de un 0. El rombo rojo es el ojo más pequeño con el que un receptor PCIe 5.0, un estándar público con la misma velocidad, todavía debe funcionar. Los 32 carriles tienen un ojo más grande. [Cómo leer un diagrama de ojo](../simulations/signal-integrity.md#eye-diagrams-of-the-32-lanes).

### Temperatura y ruido

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/operating-points-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-dark.svg">
  <img src="../assets/charts/operating-points-light.svg" width="100%" alt="Temperatura de chips y memoria y ruido de los ventiladores en seis condiciones de funcionamiento">
</picture>
</p>

**Todas las pruebas, con datos y comandos:**

- [Temperatura y ruido](../simulations/thermal.md)
- [Flujo de aire en el conducto](../simulations/airflow.md)
- [Señales rápidas](../simulations/signal-integrity.md)
- [Alimentación](../simulations/power-integrity.md)
- [Comprobaciones de placas y montaje](../simulations/board-checks.md)

<a id="project-status"></a>

## Estado del proyecto

El ruteado y el montaje 3D están completos. La fabricación está detenida hasta que se cierren estos puntos:

- **Altura del chip principal.** Los documentos públicos de Axera dan 2,00, 2,44 y 3,97 mm. El disipador depende de este valor.
- **Conector y tornillos del módulo.** Axera debe confirmar la referencia, la huella y la forma de fijar el módulo.
- **Enlaces de 32 GT/s.** El puente añade pérdidas. La señal debe comprobarse con los modelos eléctricos de Axera y del fabricante de los zócalos, y el anillo propuesto de dos tarjetas necesita un material mejor o pistas más cortas.
- **Salidas de reloj del switch PCIe.** La hoja de datos pública no dice si necesitan resistencias a masa. Diodes debe responder antes de la fabricación, porque la respuesta puede cambiar las placas.
- **Flujo de aire y temperatura.** Los márgenes son pequeños. Hace falta una medición en una muestra.
- **Fabricante de las placas.** El apilado, la impedancia y los contactos dorados necesitan confirmación y un cupón de prueba.
- **Firmware del controlador.** Está escrito y pasa sus pruebas en un PC y en un emulador, pero nunca se ha ejecutado en una tarjeta. Sus límites de temperatura salen del modelo térmico y deben confirmarse con mediciones.

La lista completa está en [docs/status.md](../status.md). Las preguntas para Axera están en [docs/gate0_vendor_checklist.md](../gate0_vendor_checklist.md).

<a id="help-the-project"></a>

## Ayude al proyecto

Este proyecto lo hace una sola persona, en su tiempo libre. Toda ayuda es útil, y **las revisiones independientes son muy bienvenidas**: esquemas, placas, alimentación, señales rápidas, refrigeración, mecánica o texto.

Si encuentra algo que corregir, [abra una issue](https://github.com/ALENOC/TorusCore/issues/new/choose) y elija el formulario adecuado. Los formularios piden el lugar del error y una fuente, para poder comprobar cada aviso con rapidez:

| Formulario | Úselo para |
| :--- | :--- |
| Error de diseño (Design error) | Un fallo en los esquemas, las placas, la lista de componentes o la mecánica |
| Revisión independiente (Independent review) | El resultado de una revisión, también cuando todo está correcto |
| Simulación o cálculo (Simulation or calculation) | Un número o un modelo que no parece correcto |
| Documento o traducción (Document or translation) | Un texto erróneo, poco claro o mal traducido |
| Propuesta (Proposal) | Una idea para un cambio |

[CONTRIBUTING.md](../../CONTRIBUTING.md) contiene las pocas reglas que hay que seguir.

<a id="documents"></a>

## Documentos

- [DESIGN_SPEC.md](../../DESIGN_SPEC.md): especificación principal, decisiones y hallazgos
- [docs/simulations](../simulations/README.md): todos los resultados de las simulaciones
- [docs/bridges.md](../bridges.md): placas puente para una y dos tarjetas
- [docs/toruscore_a4_spec.md](../toruscore_a4_spec.md): cómo funciona la tarjeta, velocidad esperada
- [docs/heatsink.md](../heatsink.md): disipador: piezas, plano, cómo encargarlo
- [docs/thermal_cooling_design_a4.md](../thermal_cooling_design_a4.md): diseño de la refrigeración
- [docs/bom_carrier_a4.md](../bom_carrier_a4.md): lista de componentes y coste
- [docs/mcu_pinout_a4.md](../mcu_pinout_a4.md): pines del microcontrolador y secuencia de encendido
- [docs/decisions_a4.md](../decisions_a4.md): decisiones de diseño y revisiones
- [hardware](../../hardware/README.md): proyectos KiCad 10, modelos 3D y CAD
- [firmware](../../firmware/README.md): firmware del controlador, pruebas y herramienta de servicio
- [LICENSING.md](../../LICENSING.md): las licencias en detalle

<details>
<summary><b>Componentes principales</b></summary>

| Función | Componente |
| :--- | :--- |
| Módulo de IA | Axera A256S (AX8860P) |
| Switch PCIe | Diodes PI7C9X3G808GP |
| Controlador | STM32G030C8T6 |
| Relojes | LMK6H, 2x PI6CB33802, PI6CB33402 |
| Alimentación de los módulos | 4x TPS548B28, 5 V |
| Zócalos del puente | TE 2327679-1 |
| Ventiladores | 2x San Ace 40 9GA0412P3J01 |
| Placas | 8 capas (puente 10), NP-175F, negro, ENIG |

</details>

<details>
<summary><b>Repetir las comprobaciones</b></summary>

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

Las placas necesitan KiCad 10. Las demás pruebas se indican en cada página de simulación.

</details>

<a id="licensing"></a>

## Licencias

TorusCore es hardware abierto. Puede usarlo, modificarlo, construirlo y venderlo. Si comparte una versión modificada del hardware o de los documentos, debe publicar sus cambios con la misma licencia.

| Contenido | Licencia |
| :--- | :--- |
| Hardware | [CERN-OHL-S-2.0](../../LICENSES/CERN-OHL-S-2.0.txt) |
| Firmware | [MIT](../../firmware/LICENSE) |
| Software | [Apache-2.0](../../software/LICENSE) |
| Documentos, logotipo e imágenes | [CC-BY-SA-4.0](../../LICENSES/CC-BY-SA-4.0.txt) |
| Modelo 3D del módulo Axera | [MIT](../../LICENSES/MIT.txt), copyright Axera |

[LICENSING.md](../../LICENSING.md) explica lo que puede hacer, lo que debe hacer y qué material procede de terceros.

<a id="support-the-project"></a>

## Apoye el proyecto

Hoy TorusCore solo existe como diseño. El siguiente paso es el hardware real: fabricar las primeras placas y comprar los cuatro módulos de IA para probarlas. Es la parte más cara del proyecto. Si quiere ver funcionar esta tarjeta, una donación de cualquier importe ayuda a pagar las placas y los módulos.

<p align="center">
  <a href="https://buymeacoffee.com/alenoc">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/buy-me-a-coffee-dark.svg">
      <img src="../assets/logo/buy-me-a-coffee-light.svg" width="280" alt="Invítame a un café">
    </picture>
  </a>
</p>

<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/designed-in-italy-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-wide-dark.svg">
    <img src="../assets/logo/designed-in-italy-wide-light.svg" width="100%" alt="Diseñado en Italia">
  </picture>
</p>
