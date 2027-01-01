<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/banner-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/banner-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/banner-wide-dark.svg">
    <img src="../assets/logo/banner-wide-light.svg" width="100%" alt="TorusCore. Quatro módulos de IA, 512 GB de memória LPDDR5X, uma placa PCIe.">
  </picture>
</p>

<p align="center">
  <a href="#project-status"><img src="../assets/badges/status.svg" height="28" alt="Status: fase de projeto"></a>
  <a href="../decisions_a4.md"><img src="../assets/badges/revision.svg" height="28" alt="Revisão 1.8"></a>
  <a href="../../hardware/README.md"><img src="../assets/badges/kicad.svg" height="28" alt="KiCad 10"></a>
  <a href="../../LICENSES/CERN-OHL-S-2.0.txt"><img src="../assets/badges/hardware.svg" height="28" alt="Licença do hardware: CERN-OHL-S-2.0"></a>
  <a href="../../firmware/LICENSE"><img src="../assets/badges/firmware.svg" height="28" alt="Licença do firmware: MIT"></a>
  <a href="../../software/LICENSE"><img src="../assets/badges/software.svg" height="28" alt="Licença do software: Apache-2.0"></a>
  <a href="../../LICENSES/CC-BY-SA-4.0.txt"><img src="../assets/badges/docs.svg" height="28" alt="Licença dos documentos: CC BY-SA 4.0"></a>
</p>

<p align="center">
  <a href="../../README.md">English</a> ·
  <a href="README.it.md">Italiano</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <b>Português</b> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a> ·
  <a href="README.hi.md">हिन्दी</a> ·
  <a href="README.ar.md">العربية</a>
</p>

> [!WARNING]
> **Protótipo nunca construído. Não encomende nem monte as placas.** Fase de projeto, revisão 1.8. Todas as PCBs estão roteadas, mas nenhuma placa existe. Todo número nestas páginas é um cálculo, não uma medição, e as imagens são desenhos de computador. Veja o [Status do projeto](#project-status).

TorusCore é uma placa portadora de hardware aberto que executa grandes modelos de linguagem em um PC comum. Ela leva quatro [módulos Axera A256S](https://www.axera-tech.com/en/product/3296.html), liga os quatro em um anel e os resfria no espaço de uma placa PCIe padrão de dois slots.

<p align="center">
  <a href="#the-card">Placa</a> &nbsp;·&nbsp;
  <a href="#the-boards">PCBs</a> &nbsp;·&nbsp;
  <a href="#cooling">Refrigeração</a> &nbsp;·&nbsp;
  <a href="#heatsink">Dissipador</a> &nbsp;·&nbsp;
  <a href="../simulations/README.md">Simulações</a> &nbsp;·&nbsp;
  <a href="#project-status">Status</a> &nbsp;·&nbsp;
  <a href="#help-the-project">Ajude</a> &nbsp;·&nbsp;
  <a href="#documents">Documentos</a>
</p>

<p><img src="../assets/renders/card-front.webp" width="100%" alt="Placa TorusCore-A4 completa com dissipador, duto, duas ventoinhas e a ponte na borda superior"></p>

<a id="the-card"></a>

## A placa

| | Uma placa | Duas placas |
| :--- | :---: | :---: |
| Módulos de IA | 4 | 8 |
| Memória LPDDR5X, até | 512&nbsp;GB | 2&nbsp;x 512&nbsp;GB |
| Módulos que um modelo pode usar | 4 | 4 por placa |
| Largura de banda, GB/s | 1.092 | 2.184 |
| Computação, TOPS (FP4) | 1.024 | 2.048 |
| Calor em carga nominal | 234&nbsp;W | 468&nbsp;W |

LPDDR5X é o tipo de memória DDR5 de baixo consumo. Memória, largura de banda e computação são valores de pico da folha de dados do módulo. A maior memória exige módulos com 128&nbsp;GB. Esses módulos não têm armazenamento interno. Por isso, as primeiras placas são planejadas com módulos de 32 ou 64&nbsp;GB, até 256&nbsp;GB por placa.

**Carga nominal** significa que cada módulo trabalha na sua potência contínua máxima, 50&nbsp;W. As outras partes da placa somam 34&nbsp;W.

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/blocks-dark.svg">
  <img src="../assets/charts/blocks-light.svg" width="100%" alt="Diagrama de blocos: quatro módulos em anel, um switch PCIe até o slot do PC, SFP+ e USB-C">
</picture>
</p>

- **Poucos dados passam pelo slot do PC.** Os módulos trocam os dados pesados diretamente, pelo anel da placa. O PC só envia a pergunta e recebe o texto da resposta, o que é muito pouco. Por isso basta um link PCIe 3.0 x4, cerca de 3,5 GB/s. A velocidade dele importa principalmente enquanto um modelo é carregado, e os módulos também podem carregá-lo dos próprios SSDs.
- **Serve em PCs comuns.** A placa tem um conector PCIe de tamanho completo, mas usa apenas quatro pistas. Um switch na placa as divide entre os módulos, então a placa-mãe não precisa dividir o slot.
- **Anel rápido.** Os módulos trocam dados pelo AXLink a 32 GT/s e não ocupam o slot do PC.
- **Armazenamento próprio.** Cada módulo tem um slot para SSD M.2 2230.
- **Rede própria.** Duas portas SFP+ oferecem links de 10 Gb/s com outras máquinas. Os módulos M0 e M1 usam o SSD ou a porta SFP+, não os dois ao mesmo tempo.
- **PCBs de baixo custo.** Todas as portadoras usam o mesmo empilhamento de 8 camadas. Componentes e PCBs nuas custam cerca de $396 por placa. Os soquetes da ponte somam cerca de $39. Módulos, refrigeração e a PCB nua da ponte não estão incluídos.

> [!NOTE]
> **Os componentes podem mudar com o tempo.** TorusCore tem um objetivo: uma plataforma para inferência de IA com o menor preço possível, feita com componentes que você realmente consegue comprar. Preços e estoques variam com o mercado, então revisões futuras podem trocar alguns componentes por outros mais baratos ou mais fáceis de encontrar. O substituto precisa manter a função e passar nas mesmas verificações. A [lista de componentes](../bom_carrier_a4.md) mostra a escolha atual e a data dos preços.

<a id="in-a-pc"></a>

## No PC

<p><img src="../assets/renders/pc-one-card.webp" width="100%" alt="PC aberto com uma placa TorusCore, fonte, placa-mãe, memória e cabos"></p>

Uma placa ocupa dois slots de um gabinete ATX comum. Ela precisa de um cabo de energia próprio, vindo da fonte.

<a id="two-cards"></a>

### Duas placas

<p><img src="../assets/renders/pc-two-cards.webp" width="100%" alt="PC aberto com duas placas TorusCore, fonte, placa-mãe, memória e cabos"></p>

Duas placas ficam em slots vizinhos. Cada uma tem sua própria ponte, seu próprio anel de quatro módulos e seu próprio cabo de energia. O PC divide as requisições entre as duas placas. As imagens mostram as duas placas unidas pela ponte A8 proposta, veja a nota abaixo.

> [!NOTE]
> **TorusCore-A8 é uma proposta, aguardando aprovação da Axera.** Uma ponte alta uniria as duas placas em um único anel de oito módulos. Os documentos públicos da Axera descrevem apenas sistemas de dois e quatro módulos: não monte essa ponte antes que a Axera confirme o anel maior. As placas portadoras já estão preparadas para ela.

<p align="center">
  <a href="../assets/renders/pc-cards.webp"><img src="../assets/renders/pc-cards.webp" width="400" alt="As duas placas unidas pela ponte A8 proposta, vista aproximada"></a>
  <a href="../assets/renders/pc-rear.webp"><img src="../assets/renders/pc-rear.webp" width="400" alt="Traseira do PC com os dois suportes ventilados"></a>
</p>

<a id="the-boards"></a>

## As PCBs

Duas placas portadoras ficam frente a frente, com o dissipador entre elas. Uma terceira PCB, pequena, une as duas.

<a id="carriers"></a>

### Portadoras

<p><img src="../assets/renders/pcb-a-assembled.webp" width="100%" alt="PCB-A com seus componentes, sem os módulos"></p>

**PCB-A, placa inferior.** 312 x 111 mm, 469 componentes. Lugares para os módulos M0 e M1, conector de borda e switch PCIe, entrada de 12 V, SFP+, USB-C.

<p><img src="../assets/renders/pcb-b-assembled.webp" width="100%" alt="PCB-B com seus componentes, sem os módulos"></p>

**PCB-B, placa superior.** 245 x 98 mm, 190 componentes. Lugares para os módulos M2 e M3 e duas unidades M.2. Ela é montada com a face para baixo.

<a id="modules"></a>

### Módulos

<p><img src="../assets/renders/module-mounting.webp" width="100%" alt="Dois módulos acima da PCB-A com seu conector de pressão, espaçadores e parafusos"></p>

Cada módulo é preso por cinco parafusos M2.5 em espaçadores roscados. O conector entre o módulo e a portadora é pressionado, não soldado: a portadora tem apenas pads dourados, então um módulo pode ser substituído.

<a id="bridge"></a>

### Ponte

<p align="center">
  <a href="../assets/renders/bridge-a4.webp"><img src="../assets/renders/bridge-a4.webp" width="400" alt="Ponte para uma placa, com oito soquetes"></a>
  <a href="../assets/renders/bridge-a8.webp"><img src="../assets/renders/bridge-a8.webp" width="400" alt="Ponte para duas placas, com dezesseis soquetes"></a>
</p>

A ponte substitui os cabos entre as PCBs. Ela é encaixada em contatos dourados que ficam em pequenos rebaixos da borda superior. A versão curta une as duas PCBs de uma placa. A versão alta une duas placas e é uma proposta, aguardando aprovação da Axera. [Como a ponte funciona](../bridges.md).

<a id="bare-boards"></a>

### PCBs nuas

<p align="center">
  <a href="../assets/renders/pcb-a-bare-top.webp"><img src="../assets/renders/pcb-a-bare-top.webp" width="400" alt="PCB-A nua, lado superior"></a>
  <a href="../assets/renders/pcb-a-bare-bottom.webp"><img src="../assets/renders/pcb-a-bare-bottom.webp" width="400" alt="PCB-A nua, lado inferior"></a>
  <a href="../assets/renders/pcb-b-bare-top.webp"><img src="../assets/renders/pcb-b-bare-top.webp" width="400" alt="PCB-B nua, lado superior"></a>
  <a href="../assets/renders/pcb-b-bare-bottom.webp"><img src="../assets/renders/pcb-b-bare-bottom.webp" width="400" alt="PCB-B nua, lado inferior"></a>
</p>

Frente e verso da PCB-A, depois da PCB-B. As aberturas dão espaço para os chips de memória sob os módulos. Selecione uma imagem para ampliar.

<a id="cooling"></a>

## Refrigeração

<p><img src="../assets/renders/flow-3d.webp" width="100%" alt="Animação do ar: ele entra pelas ventoinhas, esquenta no dissipador e sai pela grade do suporte"></p>

Duas ventoinhas de 40 mm empurram o ar por um duto vedado. Um [dissipador](#heatsink) de cobre toca os quatro módulos de uma vez, dois por baixo e dois por cima. O ar sai do PC pela grade do suporte. A animação mostra um [cálculo de fluxo 3D](../simulations/airflow.md) com as tampas ocultas. A cor é a temperatura do ar.

<p><img src="../assets/renders/card-exploded.webp" width="100%" alt="Vista explodida da placa"></p>

De cima para baixo: backplate, PCB-B, dissipador com duto e ventoinhas, PCB-A, backplate. A ponte fica na borda superior.

<p align="center">
  <a href="../assets/renders/card-bracket.webp"><img src="../assets/renders/card-bracket.webp" width="400" alt="Placa vista do lado do suporte"></a>
  <a href="../assets/renders/bracket-grille.webp"><img src="../assets/renders/bracket-grille.webp" width="400" alt="Suporte com grade e aberturas para SFP+ e USB-C"></a>
  <a href="../assets/renders/card-fans.webp"><img src="../assets/renders/card-fans.webp" width="400" alt="Placa vista do lado das ventoinhas"></a>
  <a href="../assets/renders/heatsink-fins.webp"><img src="../assets/renders/heatsink-fins.webp" width="400" alt="Aletas do dissipador com a chapa superior oculta"></a>
</p>

As imagens vêm dos arquivos CAD do projeto. O logotipo impresso foi desenhado apenas como ilustração.

<a id="heatsink"></a>

## Dissipador

<p><img src="../assets/renders/heatsink.webp" width="100%" alt="O dissipador sozinho: duas chapas de cobre com tubos de calor planos, cobre elevado para chips e memória, aletas de alumínio entre as chapas"></p>

Os chips principais dos módulos não têm tampa: o dissipador toca o silício exposto, de apenas 12,8 x 10,0 mm. Por isso ele tem **cobre elevado** onde o calor nasce: um bloco sobre cada chip principal e uma barra sobre cada dois chips de memória. Os **tubos de calor (heat pipes)**, tubos de cobre fechados com um pouco de água dentro, levam o calor ao longo da placa. Aletas finas de alumínio passam o calor para o ar.

<p><img src="../assets/renders/heatsink-parts.webp" width="100%" alt="As peças do dissipador separadas"></p>

| Peça | Qtd. | Medidas em mm |
| :--- | ---: | ---: |
| Tubos de calor planos | 8 | 2,0 x 8,3 x 174 |
| Blocos de cobre para os chips principais | 4 | 24 x 24 x 1,0 |
| Barras de cobre para a memória | 8 | 12 x 40 x 1,0 |
| Aletas de alumínio | 54 | 0,2 de espessura |
| Dissipador completo, 567 g | 1 | 176 x 80 x 19 |

- **Feito para custar pouco.** Ele precisa só de peças comuns, uma soldagem e uma fresagem por lado, então oficinas pequenas também podem oferecê-lo.
- **Os tubos de calor ficam firmes no lugar.** Eles são soldados em todo o comprimento, entre as aletas de um lado e as barras e os blocos de cobre do outro. No cálculo, um choque de 50 g carrega a solda com no máximo 1,0 MPa. A 100 °C a solda aguenta 15,6 MPa. Uma amostra precisa confirmar isso.
- **Arquivos para o fabricante:** [desenho (PDF)](../../hardware/mechanical/toruscore_a4_heatsink_drawing.pdf) e [modelo 3D (STEP)](../../hardware/mechanical/toruscore_a4_heatsink.step).

> [!WARNING]
> **Ainda não o encomende, nem como amostra.** A altura do chip principal ainda está em aberto: a Axera precisa confirmá-la, ou um módulo real precisa ser medido.

A [página do dissipador](../heatsink.md) traz todas as peças, as tolerâncias, as temperaturas e o que perguntar a um fabricante (em inglês).

<a id="simulations"></a>

## Simulações

| Teste | Valor | Limite |
| :--- | ---: | ---: |
| Tempe&shy;ratura dos chips, 215 W, ar a 35 °C | 77,8&nbsp;°C | 80&nbsp;°C |
| Ar mais quente nas ventoinhas, kit silencioso com 215 W / potente com 200 W | 35 / 45&nbsp;°C | - |
| Ruído das ventoinhas enquanto um modelo responde | 44&nbsp;dBA | 38&nbsp;dBA |
| Menor olho das 32 lanes rápidas | 56,7&nbsp;mV<br>0,53&nbsp;UI | no mínimo 15&nbsp;mV<br>0,30&nbsp;UI |
| Perda da pior lane de 32 GT/s, uma placa, nominal | 26,2&nbsp;dB | 28&nbsp;dB |
| A mesma lane, pior caso do material da PCB | 29,0&nbsp;dB | 28&nbsp;dB |
| Maior queda de tensão | 2,4% | 5% |
| Erros de regras das PCBs (DRC e ERC) | 0 | 0 |
| Colisões entre peças em 3D | 0 | 0 |

**Nominal** e **pior caso** descrevem o material da PCB. Nominal é um lote típico do laminado padrão. O pior caso é um lote do mesmo laminado com 20% mais perda. É uma hipótese do projeto, não um valor medido ([significado exato](../simulations/signal-integrity.md#what-nominal-and-worst-case-mean)).

Ainda não foi feita nenhuma revisão independente. Duas linhas da tabela estão acima do objetivo. A primeira é o ruído: os pequenos chips expostos, os SSDs e o switch PCIe precisam de mais ar do que o previsto. A segunda é a perda: no pior caso do material, 4 das 16 lanes entre PCB-A e PCB-B perdem mais de 28 dB. No modelo, os olhos delas continuam abertos. No anel proposto de duas placas, uma lane fica acima do objetivo também com valores nominais. A 10 Gb/s, todos os trechos de cobre das duas portas SFP+ ficam abaixo do limite de 8,2 dB no modelo, com o laminado padrão. [Sinais rápidos](../simulations/signal-integrity.md) explica os motivos e as opções.

### Lanes rápidas

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/eye-diagram-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-dark.svg">
  <img src="../assets/charts/eye-diagram-light.svg" width="100%" alt="Diagramas de olho da lane mais fraca em uma única PCB e da mais fraca que passa pela ponte. Os dois olhos são maiores que o olho de teste vermelho.">
</picture>
</p>

Os módulos trocam dados por 32 lanes, cada uma a 32 GT/s. A imagem mostra as duas mais fracas no modelo. A área vazia no centro é o **olho**: ali o receptor distingue um 1 de um 0. O losango vermelho é o menor olho com o qual um receptor PCIe 5.0, um padrão público com a mesma velocidade, ainda deve funcionar. Todas as 32 lanes têm um olho maior. [Como ler um diagrama de olho](../simulations/signal-integrity.md#eye-diagrams-of-the-32-lanes).

### Temperatura e ruído

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/operating-points-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-dark.svg">
  <img src="../assets/charts/operating-points-light.svg" width="100%" alt="Temperatura dos chips e da memória e ruído das ventoinhas em seis condições de operação">
</picture>
</p>

**Todos os testes, com dados e comandos:**

- [Temperatura e ruído](../simulations/thermal.md)
- [Fluxo de ar no duto](../simulations/airflow.md)
- [Sinais rápidos](../simulations/signal-integrity.md)
- [Alimentação elétrica](../simulations/power-integrity.md)
- [Verificações das PCBs e da montagem](../simulations/board-checks.md)

<a id="project-status"></a>

## Status do projeto

O roteamento e a montagem 3D estão concluídos. A fabricação está suspensa até que estes pontos sejam resolvidos:

- **Altura do chip principal.** Os documentos públicos da Axera dão 2,00, 2,44 e 3,97 mm. O dissipador depende desse valor.
- **Conector do módulo e parafusos.** A Axera precisa confirmar o código da peça, o land pattern e a forma de fixar o módulo.
- **Links de 32 GT/s.** A ponte aumenta a perda. O sinal precisa ser verificado com os modelos elétricos da Axera e do fabricante do soquete, e o anel proposto de duas placas precisa de um material melhor ou de trilhas mais curtas.
- **Saídas de clock do switch PCIe.** A folha de dados pública não diz se elas precisam de resistores para o terra. A Diodes precisa responder antes da fabricação, porque a resposta pode mudar as placas.
- **Fluxo de ar e temperatura.** As margens são pequenas. Elas precisam de uma medição em uma amostra.
- **Fabricante das PCBs.** O empilhamento, a impedância e os contatos dourados precisam de confirmação e de um cupom de teste.
- **Firmware do controlador.** Está escrito e passa nos testes em um PC e em um emulador, mas nunca rodou em uma placa. Seus limites de temperatura vêm do modelo térmico e precisam ser confirmados com medições.

A lista completa está em [docs/status.md](../status.md). As perguntas para a Axera estão em [docs/gate0_vendor_checklist.md](../gate0_vendor_checklist.md).

<a id="help-the-project"></a>

## Ajude o projeto

Este projeto é feito por uma única pessoa, em tempo parcial. Toda ajuda é útil, e **revisões independentes são muito bem-vindas**: esquemáticos, PCBs, alimentação, sinais rápidos, refrigeração, mecânica ou texto.

Se você encontrar algo para corrigir, [abra uma issue](https://github.com/ALENOC/TorusCore/issues/new/choose) e escolha o formulário adequado. Os formulários pedem o local do erro e uma fonte, para que cada relato possa ser verificado rapidamente:

| Formulário | Use para |
| :--- | :--- |
| Erro de projeto (Design error) | Um erro em esquemáticos, PCBs, lista de componentes ou mecânica |
| Revisão independente (Independent review) | O resultado de uma revisão, também quando tudo está correto |
| Simulação ou cálculo (Simulation or calculation) | Um número ou um modelo que não parece correto |
| Documento ou tradução (Document or translation) | Um texto errado, confuso ou mal traduzido |
| Proposta (Proposal) | Uma ideia de mudança |

[CONTRIBUTING.md](../../CONTRIBUTING.md) traz as poucas regras a seguir.

<a id="documents"></a>

## Documentos

- [DESIGN_SPEC.md](../../DESIGN_SPEC.md): especificação principal, decisões e constatações
- [docs/simulations](../simulations/README.md): todos os resultados de simulação
- [docs/bridges.md](../bridges.md): PCBs de ponte para uma e duas placas
- [docs/toruscore_a4_spec.md](../toruscore_a4_spec.md): como a placa funciona, velocidade esperada
- [docs/heatsink.md](../heatsink.md): dissipador: peças, desenho, como mandar fabricar
- [docs/thermal_cooling_design_a4.md](../thermal_cooling_design_a4.md): projeto da refrigeração
- [docs/bom_carrier_a4.md](../bom_carrier_a4.md): lista de componentes e custo
- [docs/mcu_pinout_a4.md](../mcu_pinout_a4.md): pinos do microcontrolador e sequência de energização
- [docs/decisions_a4.md](../decisions_a4.md): escolhas de projeto e revisões
- [hardware](../../hardware/README.md): projetos KiCad 10, modelos 3D e CAD
- [firmware](../../firmware/README.md): firmware do controlador, testes e ferramenta de serviço
- [LICENSING.md](../../LICENSING.md): licenças em detalhe

<details>
<summary><b>Componentes principais</b></summary>

| Função | Componente |
| :--- | :--- |
| Módulo de IA | Axera A256S (AX8860P) |
| Switch PCIe | Diodes PI7C9X3G808GP |
| Controlador | STM32G030C8T6 |
| Clocks | LMK6H, 2x PI6CB33802, PI6CB33402 |
| Alimentação dos módulos | 4x TPS548B28, 5 V |
| Soquetes da ponte | TE 2327679-1 |
| Ventoinhas | 2x San Ace 40 9GA0412P3J01 |
| PCBs | 8 camadas (ponte 10), NP-175F, preto, ENIG |

</details>

<details>
<summary><b>Repetir as verificações</b></summary>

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

As PCBs exigem o KiCad 10. Os outros testes estão listados em cada página de simulação.

</details>

<a id="licensing"></a>

## Licenciamento

TorusCore é hardware aberto. Você pode usar, modificar, fabricar e vender. Se você compartilhar uma versão modificada do hardware ou dos documentos, precisa publicar suas mudanças sob a mesma licença.

| Conteúdo | Licença |
| :--- | :--- |
| Hardware | [CERN-OHL-S-2.0](../../LICENSES/CERN-OHL-S-2.0.txt) |
| Firmware | [MIT](../../firmware/LICENSE) |
| Software | [Apache-2.0](../../software/LICENSE) |
| Documentos, logotipo e imagens | [CC-BY-SA-4.0](../../LICENSES/CC-BY-SA-4.0.txt) |
| Modelo 3D do módulo Axera | [MIT](../../LICENSES/MIT.txt), copyright Axera |

[LICENSING.md](../../LICENSING.md) explica o que você pode fazer, o que você deve fazer e qual material vem de terceiros.

<a id="support-the-project"></a>

## Apoie o projeto

TorusCore hoje existe apenas como projeto. O próximo passo é o hardware real: fabricar as primeiras PCBs e comprar os quatro módulos de IA para testá-las. Essa é a parte mais cara do projeto. Se você quer ver esta placa funcionar, uma doação de qualquer valor ajuda a pagar as PCBs e os módulos.

<p align="center">
  <a href="https://buymeacoffee.com/alenoc">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/buy-me-a-coffee-dark.svg">
      <img src="../assets/logo/buy-me-a-coffee-light.svg" width="280" alt="Me pague um café">
    </picture>
  </a>
</p>

<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/designed-in-italy-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-wide-dark.svg">
    <img src="../assets/logo/designed-in-italy-wide-light.svg" width="100%" alt="Projetado na Itália">
  </picture>
</p>
