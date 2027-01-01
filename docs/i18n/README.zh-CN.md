<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/banner-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/banner-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/banner-wide-dark.svg">
    <img src="../assets/logo/banner-wide-light.svg" width="100%" alt="TorusCore。四个 AI 模块，512 GB LPDDR5X 内存，一张 PCIe 卡。">
  </picture>
</p>

<p align="center">
  <a href="#project-status"><img src="../assets/badges/status.svg" height="28" alt="状态：设计阶段"></a>
  <a href="../decisions_a4.md"><img src="../assets/badges/revision.svg" height="28" alt="版本 1.8"></a>
  <a href="../../hardware/README.md"><img src="../assets/badges/kicad.svg" height="28" alt="KiCad 10"></a>
  <a href="../../LICENSES/CERN-OHL-S-2.0.txt"><img src="../assets/badges/hardware.svg" height="28" alt="硬件许可证：CERN-OHL-S-2.0"></a>
  <a href="../../firmware/LICENSE"><img src="../assets/badges/firmware.svg" height="28" alt="固件许可证：MIT"></a>
  <a href="../../software/LICENSE"><img src="../assets/badges/software.svg" height="28" alt="软件许可证：Apache-2.0"></a>
  <a href="../../LICENSES/CC-BY-SA-4.0.txt"><img src="../assets/badges/docs.svg" height="28" alt="文档许可证：CC BY-SA 4.0"></a>
</p>

<p align="center">
  <a href="../../README.md">English</a> ·
  <a href="README.it.md">Italiano</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.pt-BR.md">Português</a> ·
  <a href="README.ru.md">Русский</a> ·
  <b>简体中文</b> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a> ·
  <a href="README.hi.md">हिन्दी</a> ·
  <a href="README.ar.md">العربية</a>
</p>

> [!WARNING]
> **原型从未制造过。请不要下单或制造这些电路板。** 设计阶段，版本 1.8。所有电路板都已完成布线，但还没有任何实物卡。这些页面上的每个数字都是计算结果，不是实测值；图片都是计算机绘图。见[项目状态](#project-status)。

TorusCore 是一张开源硬件载板卡，可以在普通 PC 上运行大语言模型。它装有四个 [Axera A256S 模块](https://www.axera-tech.com/en/product/3296.html)，用环形链路把它们连接起来，并在标准双槽 PCIe 卡的空间内为它们散热。

<p align="center">
  <a href="#the-card">整卡</a> &nbsp;·&nbsp;
  <a href="#the-boards">电路板</a> &nbsp;·&nbsp;
  <a href="#cooling">散热</a> &nbsp;·&nbsp;
  <a href="#heatsink">散热器</a> &nbsp;·&nbsp;
  <a href="../simulations/README.md">仿真</a> &nbsp;·&nbsp;
  <a href="#project-status">状态</a> &nbsp;·&nbsp;
  <a href="#help-the-project">参与</a> &nbsp;·&nbsp;
  <a href="#documents">文档</a>
</p>

<p><img src="../assets/renders/card-front.webp" width="100%" alt="完整的 TorusCore-A4 卡，带散热器、风道、两个风扇和顶边上的桥接板"></p>

<a id="the-card"></a>

## 整卡

| | 一张卡 | 两张卡 |
| :--- | :---: | :---: |
| AI 模块 | 4 | 8 |
| LPDDR5X 内存，最高 | 512&nbsp;GB | 2&nbsp;x 512&nbsp;GB |
| 单个模型可用的模块数 | 4 | 每张卡 4 |
| 带宽，GB/s | 1,092 | 2,184 |
| 算力，TOPS (FP4) | 1,024 | 2,048 |
| 标称负载下的发热 | 234&nbsp;W | 468&nbsp;W |

LPDDR5X 是 DDR5 内存的低功耗类型。内存、带宽和算力是模块数据手册给出的峰值。最大内存配置需要 128&nbsp;GB 的模块。这种模块没有内置存储，因此首批卡计划使用 32 或 64&nbsp;GB 模块，每张卡最高 256&nbsp;GB。

**标称负载**指每个模块都以最大持续功率 50&nbsp;W 工作。卡上的其他部件再增加 34&nbsp;W。

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/blocks-dark.svg">
  <img src="../assets/charts/blocks-light.svg" width="100%" alt="框图：四个模块组成环形，一个通向 PC 插槽的 PCIe 交换芯片，SFP+ 和 USB-C">
</picture>
</p>

- **经过 PC 插槽的数据很少。** 模块之间通过卡上的环路直接交换大量数据。PC 只需发送问题并接收回答文本，数据量非常小。因此一条 PCIe 3.0 x4 链路（约 3.5 GB/s）就足够了。它的速度主要在加载模型时才重要，而且模块也可以从自己的 SSD 加载模型。
- **适合普通 PC。** 这张卡采用全尺寸 PCIe 接口，但只使用四条通道。卡上的交换芯片在各模块之间共享这些通道，因此主板不需要拆分插槽。
- **高速环路。** 模块之间通过 AXLink 以 32 GT/s 交换数据，不占用 PC 插槽的带宽。
- **独立存储。** 每个模块都有一个 M.2 2230 SSD 插槽。
- **独立网络。** 两个 SFP+ 端口提供连接其他机器的 10 Gb/s 链路。模块 M0 和 M1 只能使用自己的 SSD 或 SFP+ 端口，不能同时使用。
- **低成本电路板。** 所有载板使用相同的 8 层叠层。每张卡的元器件和裸板成本约为 $396。桥接板的插座另加约 $39。不含模块、散热部件和桥接板裸板。

> [!NOTE]
> **元器件以后可能更换。** TorusCore 只有一个目标：用真正买得到的元器件，以尽可能低的价格做出一个 AI 推理平台。价格和库存随市场变化，所以后续版本可能会把某些元器件换成更便宜或更容易买到的型号。替代件必须保持原有功能，并通过同样的检查。[元器件清单](../bom_carrier_a4.md)列出了当前的选型和价格日期。

<a id="in-a-pc"></a>

## 装进 PC

<p><img src="../assets/renders/pc-one-card.webp" width="100%" alt="打开的 PC，内有一张 TorusCore 卡、电源、主板、内存和线缆"></p>

一张卡在普通 ATX 机箱中占两个槽位。它需要一根单独的电源线，从电源引出。

<a id="two-cards"></a>

### 两张卡

<p><img src="../assets/renders/pc-two-cards.webp" width="100%" alt="打开的 PC，内有两张 TorusCore 卡、电源、主板、内存和线缆"></p>

两张卡插在相邻的插槽中。每张卡有自己的桥接板、自己的四模块环路和自己的电源线。PC 把请求分配给两张卡。图片显示的是用提案中的 A8 桥接板连接的两张卡，见下方说明。

> [!NOTE]
> **TorusCore-A8 只是一个提案，尚待 Axera 批准。** 一块加高的桥接板将把两张卡连成一个八模块的单一环路。Axera 的公开文档只描述了两个和四个模块的系统，因此在 Axera 确认更大的环路之前，请勿制作这块桥接板。载板已经为它做好了准备。

<p align="center">
  <a href="../assets/renders/pc-cards.webp"><img src="../assets/renders/pc-cards.webp" width="400" alt="用提案中的 A8 桥接板连接的两张卡的近景"></a>
  <a href="../assets/renders/pc-rear.webp"><img src="../assets/renders/pc-rear.webp" width="400" alt="PC 背面和两块带通风孔的挡板"></a>
</p>

<a id="the-boards"></a>

## 电路板

两块载板面对面安装，中间夹着散热器。第三块小板把它们连接起来。

<a id="carriers"></a>

### 载板

<p><img src="../assets/renders/pcb-a-assembled.webp" width="100%" alt="装好元器件、未装模块的 PCB-A"></p>

**PCB-A，下板。** 312 x 111 mm，469 个元器件。有模块 M0 和 M1 的安装位、PCIe 金手指和交换芯片、12 V 输入、SFP+、USB-C。

<p><img src="../assets/renders/pcb-b-assembled.webp" width="100%" alt="装好元器件、未装模块的 PCB-B"></p>

**PCB-B，上板。** 245 x 98 mm，190 个元器件。有模块 M2 和 M3 的安装位和两个 M.2 硬盘。它正面朝下安装。

<a id="modules"></a>

### 模块

<p><img src="../assets/renders/module-mounting.webp" width="100%" alt="PCB-A 上方的两个模块，以及压接连接器、支撑柱和螺丝"></p>

每个模块用五颗 M2.5 螺丝固定在带螺纹的支撑柱上。模块与载板之间的连接器靠压接，不焊接：载板上只有镀金焊盘，所以模块可以更换。

<a id="bridge"></a>

### 桥接板

<p align="center">
  <a href="../assets/renders/bridge-a4.webp"><img src="../assets/renders/bridge-a4.webp" width="400" alt="单卡用桥接板，带八个插座"></a>
  <a href="../assets/renders/bridge-a8.webp"><img src="../assets/renders/bridge-a8.webp" width="400" alt="双卡用桥接板，带十六个插座"></a>
</p>

桥接板代替了电路板之间的线缆。它插压在顶边小凹槽内的镀金触点上。矮版连接一张卡的两块板。高版连接两张卡，目前是提案，尚待 Axera 批准。[桥接板的工作原理](../bridges.md)。

<a id="bare-boards"></a>

### 裸板

<p align="center">
  <a href="../assets/renders/pcb-a-bare-top.webp"><img src="../assets/renders/pcb-a-bare-top.webp" width="400" alt="PCB-A 裸板，顶面"></a>
  <a href="../assets/renders/pcb-a-bare-bottom.webp"><img src="../assets/renders/pcb-a-bare-bottom.webp" width="400" alt="PCB-A 裸板，底面"></a>
  <a href="../assets/renders/pcb-b-bare-top.webp"><img src="../assets/renders/pcb-b-bare-top.webp" width="400" alt="PCB-B 裸板，顶面"></a>
  <a href="../assets/renders/pcb-b-bare-bottom.webp"><img src="../assets/renders/pcb-b-bare-bottom.webp" width="400" alt="PCB-B 裸板，底面"></a>
</p>

依次为 PCB-A 的顶面和底面，然后是 PCB-B 的。开口为模块下方的内存芯片留出空间。点击图片可放大。

<a id="cooling"></a>

## 散热

<p><img src="../assets/renders/flow-3d.webp" width="100%" alt="气流动画：空气从风扇进入，在散热器中升温，从挡板的格栅排出"></p>

两个 40 mm 风扇把空气推过一个密封风道。一个铜[散热器](#heatsink)同时接触全部四个模块，两个在下面，两个在上面。空气通过挡板的格栅排出机箱。动画展示了隐藏盖板后的 [3D 流动计算](../simulations/airflow.md)。颜色表示空气温度。

<p><img src="../assets/renders/card-exploded.webp" width="100%" alt="整卡爆炸图"></p>

从上到下依次为：背板、PCB-B、带风道和风扇的散热器、PCB-A、背板。桥接板在顶边。

<p align="center">
  <a href="../assets/renders/card-bracket.webp"><img src="../assets/renders/card-bracket.webp" width="400" alt="从挡板一侧看整卡"></a>
  <a href="../assets/renders/bracket-grille.webp"><img src="../assets/renders/bracket-grille.webp" width="400" alt="带格栅、SFP+ 和 USB-C 开口的挡板"></a>
  <a href="../assets/renders/card-fans.webp"><img src="../assets/renders/card-fans.webp" width="400" alt="从风扇一侧看整卡"></a>
  <a href="../assets/renders/heatsink-fins.webp"><img src="../assets/renders/heatsink-fins.webp" width="400" alt="隐藏上板后的散热器鳍片"></a>
</p>

这些图片来自项目的 CAD 文件。印刷的标志仅为示意绘制。

<a id="heatsink"></a>

## 散热器

<p><img src="../assets/renders/heatsink.webp" width="100%" alt="单独的散热器：两块带扁平热管的铜板，为芯片和内存准备的凸起铜块，铜板之间是铝鳍片"></p>

模块的主芯片没有顶盖：散热器直接接触裸露的硅片，只有 12.8 x 10.0 mm。因此在发热的位置有**凸起的铜**：每个主芯片上有一个铜块，每两颗内存芯片上有一根铜条。**热管**是内部有少量水的密封铜管，把热量沿板卡的长度方向传开。薄铝鳍片再把热量传给空气。

<p><img src="../assets/renders/heatsink-parts.webp" width="100%" alt="拆开的散热器零件"></p>

| 零件 | 数量 | 尺寸（mm） |
| :--- | ---: | ---: |
| 扁平热管 | 8 | 2.0 x 8.3 x 174 |
| 主芯片的铜块 | 4 | 24 x 24 x 1.0 |
| 内存的铜条 | 8 | 12 x 40 x 1.0 |
| 铝鳍片 | 54 | 厚 0.2 |
| 完整散热器，567 g | 1 | 176 x 80 x 19 |

- **为低价格而设计。** 只需要常见零件、一次焊接和每面一次铣削，小型工厂也能制作。
- **热管固定牢固。** 热管全长焊接，一侧是鳍片，另一侧是铜条和铜块。计算中，50 g 的冲击给焊料带来的载荷最多为 1.0 MPa。在 100 °C 时焊料可以承受 15.6 MPa。这需要用样品确认。
- **给制造商的文件：** [图纸（PDF）](../../hardware/mechanical/toruscore_a4_heatsink_drawing.pdf)和 [3D 模型（STEP）](../../hardware/mechanical/toruscore_a4_heatsink.step)。

> [!WARNING]
> **暂时不要订购，样品也不要。** 主芯片的高度还没有确定：需要 Axera 确认，或者测量真实的模块。

[散热器页面](../heatsink.md)（英文）列出了全部零件、公差、温度以及应向制造商询问的内容。

<a id="simulations"></a>

## 仿真

| 检查项 | 结果 | 限值 |
| :--- | ---: | ---: |
| 芯片温度，215 W，35 °C 空气 | 77.8&nbsp;°C | 80&nbsp;°C |
| 风扇处最热空气，静音套件 215 W / 强力套件 200 W | 35 / 45&nbsp;°C | - |
| 模型回答时的风扇噪声 | 44&nbsp;dBA | 38&nbsp;dBA |
| 32 条高速通道中最小的眼图开口 | 56.7&nbsp;mV<br>0.53&nbsp;UI | 至少 15&nbsp;mV<br>0.30&nbsp;UI |
| 最差 32 GT/s 通道的损耗，单卡，标称值 | 26.2&nbsp;dB | 28&nbsp;dB |
| 同一通道，最差情况的板材 | 29.0&nbsp;dB | 28&nbsp;dB |
| 最大电压降 | 2.4% | 5% |
| 电路板规则错误（DRC 和 ERC） | 0 | 0 |
| 3D 中的元件干涉 | 0 | 0 |

**标称值**和**最差情况**描述的是板材。标称值指标准板材的典型批次。最差情况指同一种板材中损耗高 20% 的批次。这是本项目的假设，不是实测值（[确切含义](../simulations/signal-integrity.md#what-nominal-and-worst-case-mean)）。

目前还没有做过任何独立评审。表中有两行超出目标值。第一行是噪声：小尺寸的裸芯片、SSD 和 PCIe 交换芯片需要比计划更多的空气。第二行是损耗：在最差情况的板材下，PCB-A 与 PCB-B 之间的 16 条通道中有 4 条损耗超过 28 dB。在模型中，它们的眼图仍然张开。在提议的双卡环路中，有一条通道即使按标称值也超出目标值。在 10 Gb/s 时，按模型计算，使用标准板材时两个 SFP+ 端口的所有铜线路径都低于 8.2 dB 限值。[高速信号](../simulations/signal-integrity.md)说明了原因和可选方案。

### 高速通道

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/eye-diagram-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-dark.svg">
  <img src="../assets/charts/eye-diagram-light.svg" width="100%" alt="单块电路板上最弱通道和经过桥接板的最弱通道的眼图。两个眼图的开口都比红色的测试菱形大。">
</picture>
</p>

模块之间通过 32 条通道交换数据，每条通道的速率为 32 GT/s。图中是模型里最弱的两条。中间的空白区域就是**眼图的开口**：在这里，接收端能分清 1 和 0。PCIe 5.0 是速率相同的公开标准，红色菱形是它的接收端仍必须能工作的最小开口。全部 32 条通道的开口都比它大。[如何看眼图](../simulations/signal-integrity.md#eye-diagrams-of-the-32-lanes)。

### 温度和噪声

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/operating-points-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-dark.svg">
  <img src="../assets/charts/operating-points-light.svg" width="100%" alt="六种工作条件下的芯片和内存温度以及风扇噪声">
</picture>
</p>

**全部测试，附数据和命令：**

- [温度和噪声](../simulations/thermal.md)
- [风道内的气流](../simulations/airflow.md)
- [高速信号](../simulations/signal-integrity.md)
- [供电](../simulations/power-integrity.md)
- [电路板和装配检查](../simulations/board-checks.md)

<a id="project-status"></a>

## 项目状态

布线和 3D 装配已经完成。在以下问题解决之前，制造暂停：

- **主芯片高度。** Axera 的公开资料给出 2.00、2.44 和 3.97 mm。散热器取决于这个数值。
- **模块连接器和螺丝。** 需要 Axera 确认料号、焊盘图形和模块的固定方式。
- **32 GT/s 链路。** 桥接板会增加损耗。必须用 Axera 和插座厂商的电气模型检查信号，提议的双卡环路还需要更好的板材或更短的走线。
- **PCIe 交换芯片的时钟输出。** 公开的数据手册没有说明它们是否需要对地电阻。Diodes 必须在制造前答复，因为答复可能会改变电路板。
- **气流和温度。** 余量很小。需要在样机上实测。
- **制板厂。** 叠层、阻抗和金触点需要确认，并制作测试样条。
- **控制器固件。** 已编写完成，并通过了在电脑和仿真器中的测试，但从未在板卡上运行过。它的温度限值来自热模型，还需要通过实测确认。

完整列表见 [docs/status.md](../status.md)。向 Axera 提出的问题见 [docs/gate0_vendor_checklist.md](../gate0_vendor_checklist.md)。

<a id="help-the-project"></a>

## 参与项目

这个项目由一个人利用业余时间完成。任何帮助都有用，**非常欢迎独立评审**：原理图、电路板、电源、高速信号、散热、机械结构或文字都可以。

如果您发现需要改正的地方，请[提交 issue](https://github.com/ALENOC/TorusCore/issues/new/choose)，并选择合适的表单。表单会要求填写错误位置和依据来源，方便快速核对每份报告：

| 表单 | 用途 |
| :--- | :--- |
| Design error | 原理图、电路板、元器件清单或机械结构中的错误 |
| Independent review | 评审结果，即使全部正确也欢迎提交 |
| Simulation or calculation | 看起来不对的数字或模型 |
| Document or translation | 错误、含糊或翻译不好的文字 |
| Proposal | 改进想法 |

[CONTRIBUTING.md](../../CONTRIBUTING.md) 列出了需要遵守的几条规则。

<a id="documents"></a>

## 文档

- [DESIGN_SPEC.md](../../DESIGN_SPEC.md)：主规格书、决策和发现
- [docs/simulations](../simulations/README.md)：全部仿真结果
- [docs/bridges.md](../bridges.md)：单卡和双卡的桥接板
- [docs/toruscore_a4_spec.md](../toruscore_a4_spec.md)：板卡的工作原理和预期速度
- [docs/heatsink.md](../heatsink.md)：散热器（零件、图纸、委托制造）
- [docs/thermal_cooling_design_a4.md](../thermal_cooling_design_a4.md)：散热设计
- [docs/bom_carrier_a4.md](../bom_carrier_a4.md)：元器件清单和成本
- [docs/mcu_pinout_a4.md](../mcu_pinout_a4.md)：微控制器引脚和上电时序
- [docs/decisions_a4.md](../decisions_a4.md)：设计选择与版本
- [hardware](../../hardware/README.md)：KiCad 10 工程、3D 模型和 CAD
- [firmware](../../firmware/README.md)：控制器固件、测试和维护工具
- [LICENSING.md](../../LICENSING.md)：许可证详情

<details>
<summary><b>主要元器件</b></summary>

| 功能 | 型号 |
| :--- | :--- |
| AI 模块 | Axera A256S (AX8860P) |
| PCIe 交换芯片 | Diodes PI7C9X3G808GP |
| 控制器 | STM32G030C8T6 |
| 时钟 | LMK6H, 2x PI6CB33802, PI6CB33402 |
| 模块供电 | 4x TPS548B28, 5 V |
| 桥接插座 | TE 2327679-1 |
| 风扇 | 2x San Ace 40 9GA0412P3J01 |
| 电路板 | 8 层（桥接板 10 层），NP-175F，黑色，ENIG |

</details>

<details>
<summary><b>重复这些检查</b></summary>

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

电路板需要 KiCad 10。其他测试列在各个仿真页面上。

</details>

<a id="licensing"></a>

## 许可

TorusCore 是开源硬件。您可以使用、修改、制造和销售它。如果您分享修改后的硬件或文档版本，必须以相同的许可证公开您的修改。

| 内容 | 许可证 |
| :--- | :--- |
| 硬件 | [CERN-OHL-S-2.0](../../LICENSES/CERN-OHL-S-2.0.txt) |
| 固件 | [MIT](../../firmware/LICENSE) |
| 软件 | [Apache-2.0](../../software/LICENSE) |
| 文档、标志和图片 | [CC-BY-SA-4.0](../../LICENSES/CC-BY-SA-4.0.txt) |
| Axera 模块 3D 模型 | [MIT](../../LICENSES/MIT.txt)，版权归 Axera |

[LICENSING.md](../../LICENSING.md) 说明了您可以做什么、必须做什么，以及哪些材料来自他人。

<a id="support-the-project"></a>

## 支持项目

TorusCore 目前只是一个设计。下一步是做出真正的硬件：制造首批电路板，并购买四个 AI 模块进行测试。这是项目中最花钱的部分。如果您希望看到这张卡运行起来，任何金额的捐助都能帮助支付电路板和模块的费用。

<p align="center">
  <a href="https://buymeacoffee.com/alenoc">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/buy-me-a-coffee-dark.svg">
      <img src="../assets/logo/buy-me-a-coffee-light.svg" width="280" alt="请我喝杯咖啡">
    </picture>
  </a>
</p>

<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/designed-in-italy-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-wide-dark.svg">
    <img src="../assets/logo/designed-in-italy-wide-light.svg" width="100%" alt="意大利设计">
  </picture>
</p>
