<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/banner-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/banner-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/banner-wide-dark.svg">
    <img src="../assets/logo/banner-wide-light.svg" width="100%" alt="TorusCore. AI 모듈 네 개, 512 GB LPDDR5X 메모리, PCIe 카드 한 장.">
  </picture>
</p>

<p align="center">
  <a href="#project-status"><img src="../assets/badges/status.svg" height="28" alt="상태: 설계 단계"></a>
  <a href="../decisions_a4.md"><img src="../assets/badges/revision.svg" height="28" alt="리비전 1.8"></a>
  <a href="../../hardware/README.md"><img src="../assets/badges/kicad.svg" height="28" alt="KiCad 10"></a>
  <a href="../../LICENSES/CERN-OHL-S-2.0.txt"><img src="../assets/badges/hardware.svg" height="28" alt="하드웨어 라이선스: CERN-OHL-S-2.0"></a>
  <a href="../../firmware/LICENSE"><img src="../assets/badges/firmware.svg" height="28" alt="펌웨어 라이선스: MIT"></a>
  <a href="../../software/LICENSE"><img src="../assets/badges/software.svg" height="28" alt="소프트웨어 라이선스: Apache-2.0"></a>
  <a href="../../LICENSES/CC-BY-SA-4.0.txt"><img src="../assets/badges/docs.svg" height="28" alt="문서 라이선스: CC BY-SA 4.0"></a>
</p>

<p align="center">
  <a href="../../README.md">English</a> ·
  <a href="README.it.md">Italiano</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.pt-BR.md">Português</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <b>한국어</b> ·
  <a href="README.hi.md">हिन्दी</a> ·
  <a href="README.ar.md">العربية</a>
</p>

> [!WARNING]
> **시제품은 아직 한 번도 제작되지 않았습니다. 기판을 주문하거나 제작하지 마십시오.** 설계 단계이며 리비전 1.8입니다. 모든 기판은 배선이 끝났지만 실물 카드는 없습니다. 이 페이지들의 모든 수치는 계산값이며 측정값이 아닙니다. 그림은 컴퓨터로 그린 것입니다. [프로젝트 상태](#project-status)를 참고하십시오.

TorusCore는 일반 PC에서 대규모 언어 모델을 실행하는 오픈 하드웨어 캐리어 카드입니다. [Axera A256S 모듈](https://www.axera-tech.com/en/product/3296.html) 네 개를 장착하고, 이를 링 형태로 연결하며, 표준 두 슬롯 PCIe 카드 크기 안에서 냉각합니다.

<p align="center">
  <a href="#the-card">카드</a> &nbsp;·&nbsp;
  <a href="#the-boards">기판</a> &nbsp;·&nbsp;
  <a href="#cooling">냉각</a> &nbsp;·&nbsp;
  <a href="#heatsink">방열판</a> &nbsp;·&nbsp;
  <a href="../simulations/README.md">시뮬레이션</a> &nbsp;·&nbsp;
  <a href="#project-status">상태</a> &nbsp;·&nbsp;
  <a href="#help-the-project">참여</a> &nbsp;·&nbsp;
  <a href="#documents">문서</a>
</p>

<p><img src="../assets/renders/card-front.webp" width="100%" alt="방열판, 덕트, 팬 두 개, 상단 가장자리의 브리지를 갖춘 완성된 TorusCore-A4 카드"></p>

<a id="the-card"></a>

## 카드

| | 카드 한 장 | 카드 두 장 |
| :--- | :---: | :---: |
| AI 모듈 | 4 | 8 |
| LPDDR5X 메모리, 최대 | 512&nbsp;GB | 2&nbsp;x 512&nbsp;GB |
| 한 모델이 사용할 수 있는 모듈 수 | 4 | 카드당 4 |
| 대역폭, GB/s | 1,092 | 2,184 |
| 연산 성능, TOPS (FP4) | 1,024 | 2,048 |
| 정격 부하 시 발열 | 234&nbsp;W | 468&nbsp;W |

LPDDR5X는 DDR5 메모리의 저전력 유형입니다. 메모리, 대역폭, 연산 성능은 모듈 데이터시트의 최대값입니다. 가장 큰 메모리 구성에는 128&nbsp;GB 모듈이 필요합니다. 이 모듈에는 내장 저장 장치가 없습니다. 그래서 첫 카드는 32 또는 64&nbsp;GB 모듈을 사용해 카드당 최대 256&nbsp;GB로 계획합니다.

**정격 부하**는 모든 모듈이 최대 연속 전력인 50&nbsp;W로 동작하는 상태입니다. 카드의 나머지 부품이 34&nbsp;W를 더합니다.

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/blocks-dark.svg">
  <img src="../assets/charts/blocks-light.svg" width="100%" alt="블록도: 링으로 연결된 모듈 네 개, PC 슬롯으로 이어지는 PCIe 스위치, SFP+와 USB-C">
</picture>
</p>

- **PC 슬롯을 지나는 데이터는 적습니다.** 많은 양의 데이터는 모듈끼리 카드의 링을 통해 직접 주고받습니다. PC는 질문을 보내고 답변 텍스트를 받을 뿐이므로 데이터가 아주 적습니다. 그래서 PCIe 3.0 x4 링크 하나(약 3.5 GB/s)로 충분합니다. 이 속도는 주로 모델을 불러올 때 중요하며, 모듈은 자체 SSD에서도 모델을 불러올 수 있습니다.
- **일반 PC에 맞습니다.** 카드의 PCIe 커넥터는 전체 크기이지만 레인은 네 개만 사용합니다. 카드의 스위치가 레인을 모듈끼리 나누어 쓰게 하므로 메인보드가 슬롯을 분할할 필요가 없습니다.
- **빠른 링.** 모듈은 AXLink를 통해 32 GT/s로 데이터를 주고받으며 PC 슬롯에 부하를 주지 않습니다.
- **전용 저장 장치.** 모든 모듈에 M.2 2230 SSD 슬롯이 있습니다.
- **전용 네트워크.** SFP+ 포트 두 개로 다른 컴퓨터와 10 Gb/s 링크를 만들 수 있습니다. 모듈 M0과 M1은 SSD 또는 SFP+ 포트 중 하나만 사용하며 동시에 둘 다 쓸 수 없습니다.
- **저비용 기판.** 모든 캐리어는 같은 8층 적층 구조를 사용합니다. 부품과 베어 보드 비용은 카드당 약 $396입니다. 브리지용 소켓은 약 $39가 추가됩니다. 모듈, 냉각 부품, 브리지 베어 보드는 포함하지 않습니다.

> [!NOTE]
> **부품은 시간이 지나면서 바뀔 수 있습니다.** TorusCore의 목표는 하나입니다. 실제로 살 수 있는 부품으로 가능한 한 가장 낮은 가격의 AI 추론 플랫폼을 만드는 것입니다. 가격과 재고는 시장에 따라 변하므로, 이후 리비전에서는 일부 부품을 더 싸거나 구하기 쉬운 것으로 바꿀 수 있습니다. 대체 부품은 기능을 유지하고 같은 검사를 통과해야 합니다. 현재 선택한 부품과 가격 기준일은 [부품 목록](../bom_carrier_a4.md)에 있습니다.

<a id="in-a-pc"></a>

## PC에 장착한 모습

<p><img src="../assets/renders/pc-one-card.webp" width="100%" alt="TorusCore 카드 한 장, 전원 공급 장치, 메인보드, 메모리, 케이블이 있는 열린 PC"></p>

카드 한 장은 일반 ATX 케이스에서 두 슬롯을 차지합니다. 전원 공급 장치에서 오는 전용 전원 케이블이 필요합니다.

<a id="two-cards"></a>

### 카드 두 장

<p><img src="../assets/renders/pc-two-cards.webp" width="100%" alt="TorusCore 카드 두 장, 전원 공급 장치, 메인보드, 메모리, 케이블이 있는 열린 PC"></p>

카드 두 장은 이웃한 슬롯에 장착합니다. 각 카드는 자체 브리지, 모듈 네 개의 자체 링, 자체 전원 케이블을 가집니다. PC가 요청을 두 카드에 나눠 보냅니다. 이미지는 제안 단계인 A8 브리지로 두 카드를 연결한 모습입니다(아래 참고).

> [!NOTE]
> **TorusCore-A8은 제안 단계이며 Axera의 승인을 기다리고 있습니다.** 높은 브리지 하나로 두 카드를 연결해 모듈 여덟 개의 단일 링을 만드는 방안입니다. Axera의 공개 문서는 모듈 두 개와 네 개로 된 시스템만 설명합니다. Axera가 더 큰 링을 확인하기 전에는 이 브리지를 제작하지 마십시오. 캐리어 기판은 이미 이를 위한 준비가 되어 있습니다.

<p align="center">
  <a href="../assets/renders/pc-cards.webp"><img src="../assets/renders/pc-cards.webp" width="400" alt="제안 단계인 A8 브리지로 연결한 두 카드의 근접 모습"></a>
  <a href="../assets/renders/pc-rear.webp"><img src="../assets/renders/pc-rear.webp" width="400" alt="통풍구가 있는 브래킷 두 개가 보이는 PC 뒷면"></a>
</p>

<a id="the-boards"></a>

## 기판

캐리어 기판 두 장이 방열판을 사이에 두고 마주 봅니다. 작은 세 번째 기판이 둘을 연결합니다.

<a id="carriers"></a>

### 캐리어

<p><img src="../assets/renders/pcb-a-assembled.webp" width="100%" alt="부품은 실장되고 모듈은 없는 PCB-A"></p>

**PCB-A, 아래 기판.** 312 x 111 mm, 부품 469개. 모듈 M0과 M1 자리, PCIe 에지와 스위치, 12 V 입력, SFP+, USB-C.

<p><img src="../assets/renders/pcb-b-assembled.webp" width="100%" alt="부품은 실장되고 모듈은 없는 PCB-B"></p>

**PCB-B, 위 기판.** 245 x 98 mm, 부품 190개. 모듈 M2와 M3 자리, M.2 드라이브 두 개. 앞면이 아래를 향하게 장착합니다.

<a id="modules"></a>

### 모듈

<p><img src="../assets/renders/module-mounting.webp" width="100%" alt="PCB-A 위의 모듈 두 개와 압착 커넥터, 스탠드오프, 나사"></p>

모든 모듈은 나사산이 있는 스탠드오프에 M2.5 나사 다섯 개로 고정합니다. 모듈과 캐리어 사이의 커넥터는 납땜하지 않고 눌러 접촉합니다. 캐리어에는 금 패드만 있으므로 모듈을 교체할 수 있습니다.

<a id="bridge"></a>

### 브리지

<p align="center">
  <a href="../assets/renders/bridge-a4.webp"><img src="../assets/renders/bridge-a4.webp" width="400" alt="소켓 여덟 개가 있는 카드 한 장용 브리지"></a>
  <a href="../assets/renders/bridge-a8.webp"><img src="../assets/renders/bridge-a8.webp" width="400" alt="소켓 열여섯 개가 있는 카드 두 장용 브리지"></a>
</p>

브리지는 기판 사이의 케이블을 대신합니다. 상단 가장자리의 작은 홈 안에 있는 금 접점에 눌러 끼웁니다. 낮은 버전은 카드 한 장의 두 기판을 연결합니다. 높은 버전은 카드 두 장을 연결하며, 제안 단계이고 Axera의 승인을 기다리고 있습니다. [브리지의 작동 방식](../bridges.md).

<a id="bare-boards"></a>

### 베어 보드

<p align="center">
  <a href="../assets/renders/pcb-a-bare-top.webp"><img src="../assets/renders/pcb-a-bare-top.webp" width="400" alt="PCB-A 베어 보드, 윗면"></a>
  <a href="../assets/renders/pcb-a-bare-bottom.webp"><img src="../assets/renders/pcb-a-bare-bottom.webp" width="400" alt="PCB-A 베어 보드, 아랫면"></a>
  <a href="../assets/renders/pcb-b-bare-top.webp"><img src="../assets/renders/pcb-b-bare-top.webp" width="400" alt="PCB-B 베어 보드, 윗면"></a>
  <a href="../assets/renders/pcb-b-bare-bottom.webp"><img src="../assets/renders/pcb-b-bare-bottom.webp" width="400" alt="PCB-B 베어 보드, 아랫면"></a>
</p>

PCB-A의 윗면과 아랫면, 이어서 PCB-B입니다. 개구부는 모듈 아래의 메모리 칩을 위한 공간입니다. 그림을 선택하면 크게 볼 수 있습니다.

<a id="cooling"></a>

## 냉각

<p><img src="../assets/renders/flow-3d.webp" width="100%" alt="공기 흐름 애니메이션: 팬으로 들어와 방열판에서 데워지고 브래킷의 그릴로 나갑니다"></p>

40 mm 팬 두 개가 밀폐 덕트를 통해 공기를 밀어 넣습니다. 구리 [방열판](#heatsink)이 아래에서 두 개, 위에서 두 개, 모듈 네 개 모두에 동시에 닿습니다. 공기는 브래킷의 그릴을 통해 PC 밖으로 나갑니다. 애니메이션은 덮개를 숨긴 상태의 [3D 유동 계산](../simulations/airflow.md)을 보여 줍니다. 색은 공기 온도를 나타냅니다.

<p><img src="../assets/renders/card-exploded.webp" width="100%" alt="카드 분해도"></p>

위에서 아래로 백플레이트, PCB-B, 덕트와 팬이 달린 방열판, PCB-A, 백플레이트입니다. 브리지는 상단 가장자리에 있습니다.

<p align="center">
  <a href="../assets/renders/card-bracket.webp"><img src="../assets/renders/card-bracket.webp" width="400" alt="브래킷 쪽에서 본 카드"></a>
  <a href="../assets/renders/bracket-grille.webp"><img src="../assets/renders/bracket-grille.webp" width="400" alt="그릴, SFP+, USB-C 개구부가 있는 브래킷"></a>
  <a href="../assets/renders/card-fans.webp"><img src="../assets/renders/card-fans.webp" width="400" alt="팬 쪽에서 본 카드"></a>
  <a href="../assets/renders/heatsink-fins.webp"><img src="../assets/renders/heatsink-fins.webp" width="400" alt="위쪽 판을 숨긴 방열판 핀"></a>
</p>

그림은 프로젝트 CAD 파일에서 만들었습니다. 인쇄된 로고는 설명용으로 그린 것입니다.

<a id="heatsink"></a>

## 방열판

<p><img src="../assets/renders/heatsink.webp" width="100%" alt="방열판 단품: 납작한 히트파이프가 들어간 구리판 두 장, 칩과 메모리를 위한 돌출된 구리, 판 사이의 알루미늄 핀"></p>

모듈의 메인 칩에는 덮개가 없습니다. 방열판은 12.8 x 10.0 mm밖에 안 되는 노출된 실리콘에 직접 닿습니다. 그래서 열이 나는 자리에 **돌출된 구리**가 있습니다. 메인 칩마다 구리 블록 하나, 메모리 칩 두 개마다 구리 바 하나입니다. **히트파이프**는 안에 물이 조금 들어 있는 밀폐 구리관으로, 열을 카드 길이 방향으로 옮깁니다. 얇은 알루미늄 핀이 그 열을 공기로 내보냅니다.

<p><img src="../assets/renders/heatsink-parts.webp" width="100%" alt="분리한 방열판 부품"></p>

| 부품 | 개수 | 크기(mm) |
| :--- | ---: | ---: |
| 납작한 히트파이프 | 8 | 2.0 x 8.3 x 174 |
| 메인 칩용 구리 블록 | 4 | 24 x 24 x 1.0 |
| 메모리용 구리 바 | 8 | 12 x 40 x 1.0 |
| 알루미늄 핀 | 54 | 두께 0.2 |
| 방열판 전체, 567 g | 1 | 176 x 80 x 19 |

- **낮은 가격을 위한 설계.** 흔한 부품, 한 번의 납땜, 면마다 한 번의 밀링만 필요하므로 작은 업체도 만들 수 있습니다.
- **히트파이프는 단단히 고정됩니다.** 전체 길이에 걸쳐 납땜되어 한쪽은 핀에, 다른 쪽은 구리 바와 블록에 고정됩니다. 계산에서 50 g 충격이 납땜에 주는 하중은 최대 1.0 MPa입니다. 100 °C에서 납땜은 15.6 MPa를 견딥니다. 시제품으로 확인해야 합니다.
- **제조사용 파일:** [도면(PDF)](../../hardware/mechanical/toruscore_a4_heatsink_drawing.pdf)과 [3D 모델(STEP)](../../hardware/mechanical/toruscore_a4_heatsink.step).

> [!WARNING]
> **시제품이라도 아직 주문하지 마세요.** 메인 칩의 높이가 아직 확정되지 않았습니다. Axera가 확인하거나 실제 모듈을 측정해야 합니다.

[방열판 페이지](../heatsink.md)(영어)에 모든 부품, 공차, 온도, 제조사에 물어볼 내용이 있습니다.

<a id="simulations"></a>

## 시뮬레이션

| 검사 항목 | 결과 | 한계값 |
| :--- | ---: | ---: |
| 칩 온도, 215 W, 35 °C 공기 | 77.8&nbsp;°C | 80&nbsp;°C |
| 팬 위치의 가장 뜨거운 공기, 저소음 키트 215 W / 고성능 키트 200 W | 35 / 45&nbsp;°C | - |
| 모델이 답하는 동안의 팬 소음 | 44&nbsp;dBA | 38&nbsp;dBA |
| 고속 레인 32개 중 가장 작은 아이 | 56.7&nbsp;mV<br>0.53&nbsp;UI | 15&nbsp;mV<br>0.30&nbsp;UI 이상 |
| 최악의 32 GT/s 레인 손실, 카드 한 장, 공칭값 | 26.2&nbsp;dB | 28&nbsp;dB |
| 같은 레인, 최악 조건의 기판 소재 | 29.0&nbsp;dB | 28&nbsp;dB |
| 최대 전압 강하 | 2.4% | 5% |
| 기판 규칙 오류 (DRC와 ERC) | 0 | 0 |
| 3D상의 부품 간섭 | 0 | 0 |

**공칭값**과 **최악 조건**은 기판 소재의 상태를 나타냅니다. 공칭값은 표준 소재의 일반적인 로트입니다. 최악 조건은 같은 소재에서 손실이 20% 더 큰 로트입니다. 이것은 프로젝트의 가정이며 측정값이 아닙니다([정확한 의미](../simulations/signal-integrity.md#what-nominal-and-worst-case-mean)).

아직 독립적인 검토는 이루어지지 않았습니다. 표의 두 줄은 목표값을 넘습니다. 첫째는 소음입니다. 작은 노출 칩, SSD, PCIe 스위치에는 계획보다 더 많은 공기가 필요합니다. 둘째는 손실입니다. 최악 조건의 소재에서는 PCB-A와 PCB-B 사이의 레인 16개 중 4개의 손실이 28 dB를 넘습니다. 모델에서 이 레인들의 아이는 열린 상태를 유지합니다. 제안된 카드 두 장의 링에서는 공칭값으로도 레인 하나가 목표값을 넘습니다. 10 Gb/s에서는 표준 소재를 사용한 모델 계산에서 두 SFP+ 포트의 모든 구리 경로가 8.2 dB 한계값 아래입니다. 원인과 선택지는 [고속 신호](../simulations/signal-integrity.md)에서 설명합니다.

### 고속 레인

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/eye-diagram-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-dark.svg">
  <img src="../assets/charts/eye-diagram-light.svg" width="100%" alt="한 기판 위에서 가장 약한 레인과 브리지를 지나는 가장 약한 레인의 아이 다이어그램. 두 아이 모두 빨간 시험용 아이보다 큽니다.">
</picture>
</p>

모듈은 레인 32개로 데이터를 주고받으며, 각 레인의 속도는 32 GT/s입니다. 그림은 모델에서 가장 약한 레인 두 개를 보여 줍니다. 가운데 빈 부분이 **아이**(눈)이며, 여기에서 수신기는 1과 0을 구별할 수 있습니다. 빨간 마름모는 속도가 같은 공개 표준 PCIe 5.0의 수신기가 여전히 동작해야 하는 가장 작은 아이입니다. 레인 32개의 아이는 모두 이보다 큽니다. [아이 다이어그램 읽는 법](../simulations/signal-integrity.md#eye-diagrams-of-the-32-lanes).

### 온도와 소음

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/operating-points-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-dark.svg">
  <img src="../assets/charts/operating-points-light.svg" width="100%" alt="여섯 가지 동작 조건에서의 칩과 메모리 온도와 팬 소음">
</picture>
</p>

**모든 시험 (데이터와 명령 포함):**

- [온도와 소음](../simulations/thermal.md)
- [덕트 내 공기 흐름](../simulations/airflow.md)
- [고속 신호](../simulations/signal-integrity.md)
- [전원 공급](../simulations/power-integrity.md)
- [기판과 조립 검사](../simulations/board-checks.md)

<a id="project-status"></a>

## 프로젝트 상태

배선과 3D 조립은 완료되었습니다. 다음 항목이 해결될 때까지 제작은 보류합니다.

- **메인 칩 높이.** Axera의 공개 자료에는 2.00, 2.44, 3.97 mm가 나와 있습니다. 방열판은 이 값에 따라 달라집니다.
- **모듈 커넥터와 나사.** 부품 번호, 랜드 패턴, 모듈 고정 방식을 Axera가 확인해야 합니다.
- **32 GT/s 링크.** 브리지가 손실을 더합니다. Axera와 소켓 제조사의 전기 모델로 신호를 확인해야 하며, 제안된 카드 두 장의 링에는 더 좋은 소재나 더 짧은 배선이 필요합니다.
- **PCIe 스위치의 클록 출력.** 공개 데이터시트에는 접지로 가는 저항이 필요한지 나와 있지 않습니다. 답에 따라 기판이 바뀔 수 있으므로 제작 전에 Diodes의 답변이 필요합니다.
- **공기 흐름과 온도.** 여유가 작습니다. 시제품에서 측정해야 합니다.
- **기판 제조사.** 적층 구조, 임피던스, 금 접점의 확인과 테스트 쿠폰이 필요합니다.
- **컨트롤러 펌웨어.** 작성을 마쳤고 PC와 에뮬레이터에서 테스트를 통과했지만, 실제 카드에서는 아직 실행한 적이 없습니다. 온도 한계값은 열 모델에서 구한 값이며, 측정으로 확인해야 합니다.

전체 목록은 [docs/status.md](../status.md)에 있습니다. Axera에 보낼 질문은 [docs/gate0_vendor_checklist.md](../gate0_vendor_checklist.md)에 있습니다.

<a id="help-the-project"></a>

## 프로젝트에 참여하기

이 프로젝트는 한 사람이 여가 시간에 만들고 있습니다. 어떤 도움이든 유용하며, **독립적인 검토를 적극 환영합니다**. 회로도, 기판, 전원, 고속 신호, 냉각, 기구, 글 모두 좋습니다.

고칠 점을 발견하면 [issue를 등록](https://github.com/ALENOC/TorusCore/issues/new/choose)하고 알맞은 양식을 선택해 주십시오. 양식에서는 오류 위치와 근거 자료를 묻습니다. 그래야 각 보고를 빠르게 확인할 수 있습니다.

| 양식 | 용도 |
| :--- | :--- |
| Design error | 회로도, 기판, 부품 목록, 기구의 실수 |
| Independent review | 검토 결과. 모두 맞는 경우도 포함합니다 |
| Simulation or calculation | 맞지 않아 보이는 수치나 모델 |
| Document or translation | 틀리거나 불분명하거나 번역이 어색한 글 |
| Proposal | 변경 아이디어 |

지켜야 할 몇 가지 규칙은 [CONTRIBUTING.md](../../CONTRIBUTING.md)에 있습니다.

<a id="documents"></a>

## 문서

- [DESIGN_SPEC.md](../../DESIGN_SPEC.md): 기준 사양, 결정 사항, 발견 사항
- [docs/simulations](../simulations/README.md): 모든 시뮬레이션 결과
- [docs/bridges.md](../bridges.md): 카드 한 장용과 두 장용 브리지 기판
- [docs/toruscore_a4_spec.md](../toruscore_a4_spec.md): 카드의 작동 방식과 예상 속도
- [docs/heatsink.md](../heatsink.md): 방열판: 부품, 도면, 제작 의뢰 방법
- [docs/thermal_cooling_design_a4.md](../thermal_cooling_design_a4.md): 냉각 설계
- [docs/bom_carrier_a4.md](../bom_carrier_a4.md): 부품 목록과 비용
- [docs/mcu_pinout_a4.md](../mcu_pinout_a4.md): 마이크로컨트롤러 핀과 전원 시퀀스
- [docs/decisions_a4.md](../decisions_a4.md): 설계 선택과 리비전
- [hardware](../../hardware/README.md): KiCad 10 프로젝트, 3D 모델, CAD
- [firmware](../../firmware/README.md): 컨트롤러 펌웨어, 테스트, 서비스 도구
- [LICENSING.md](../../LICENSING.md): 라이선스 상세

<details>
<summary><b>주요 부품</b></summary>

| 기능 | 부품 |
| :--- | :--- |
| AI 모듈 | Axera A256S (AX8860P) |
| PCIe 스위치 | Diodes PI7C9X3G808GP |
| 컨트롤러 | STM32G030C8T6 |
| 클록 | LMK6H, 2x PI6CB33802, PI6CB33402 |
| 모듈 전원 | 4x TPS548B28, 5 V |
| 브리지 소켓 | TE 2327679-1 |
| 팬 | 2x San Ace 40 9GA0412P3J01 |
| 기판 | 8층 (브리지 10층), NP-175F, 검정, ENIG |

</details>

<details>
<summary><b>검사 다시 실행하기</b></summary>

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

기판에는 KiCad 10이 필요합니다. 다른 시험은 각 시뮬레이션 페이지에 나와 있습니다.

</details>

<a id="licensing"></a>

## 라이선스

TorusCore는 오픈 하드웨어입니다. 사용, 변경, 제작, 판매할 수 있습니다. 하드웨어나 문서의 변경판을 공유하면 같은 라이선스로 변경 사항을 공개해야 합니다.

| 대상 | 라이선스 |
| :--- | :--- |
| 하드웨어 | [CERN-OHL-S-2.0](../../LICENSES/CERN-OHL-S-2.0.txt) |
| 펌웨어 | [MIT](../../firmware/LICENSE) |
| 소프트웨어 | [Apache-2.0](../../software/LICENSE) |
| 문서, 로고, 그림 | [CC-BY-SA-4.0](../../LICENSES/CC-BY-SA-4.0.txt) |
| Axera 모듈 3D 모델 | [MIT](../../LICENSES/MIT.txt), 저작권 Axera |

할 수 있는 일, 해야 하는 일, 다른 곳에서 온 자료는 [LICENSING.md](../../LICENSING.md)에서 설명합니다.

<a id="support-the-project"></a>

## 프로젝트 후원하기

TorusCore는 지금은 설계로만 존재합니다. 다음 단계는 실제 하드웨어입니다. 첫 기판을 만들고, 시험할 AI 모듈 네 개를 구입해야 합니다. 프로젝트에서 가장 비용이 많이 드는 부분입니다. 이 카드가 동작하는 모습을 보고 싶다면, 금액에 상관없이 기부가 기판과 모듈 비용에 도움이 됩니다.

<p align="center">
  <a href="https://buymeacoffee.com/alenoc">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/buy-me-a-coffee-dark.svg">
      <img src="../assets/logo/buy-me-a-coffee-light.svg" width="280" alt="커피 한 잔 사 주기">
    </picture>
  </a>
</p>

<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/designed-in-italy-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-wide-dark.svg">
    <img src="../assets/logo/designed-in-italy-wide-light.svg" width="100%" alt="이탈리아에서 설계">
  </picture>
</p>
