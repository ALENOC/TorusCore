<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/banner-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/banner-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/banner-wide-dark.svg">
    <img src="../assets/logo/banner-wide-light.svg" width="100%" alt="TorusCore。四つの AI モジュール、512 GB の LPDDR5X メモリ、一枚の PCIe カード。">
  </picture>
</p>

<p align="center">
  <a href="#project-status"><img src="../assets/badges/status.svg" height="28" alt="状況：設計段階"></a>
  <a href="../decisions_a4.md"><img src="../assets/badges/revision.svg" height="28" alt="リビジョン 1.8"></a>
  <a href="../../hardware/README.md"><img src="../assets/badges/kicad.svg" height="28" alt="KiCad 10"></a>
  <a href="../../LICENSES/CERN-OHL-S-2.0.txt"><img src="../assets/badges/hardware.svg" height="28" alt="ハードウェアのライセンス：CERN-OHL-S-2.0"></a>
  <a href="../../firmware/LICENSE"><img src="../assets/badges/firmware.svg" height="28" alt="ファームウェアのライセンス：MIT"></a>
  <a href="../../software/LICENSE"><img src="../assets/badges/software.svg" height="28" alt="ソフトウェアのライセンス：Apache-2.0"></a>
  <a href="../../LICENSES/CC-BY-SA-4.0.txt"><img src="../assets/badges/docs.svg" height="28" alt="文書のライセンス：CC BY-SA 4.0"></a>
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
  <b>日本語</b> ·
  <a href="README.ko.md">한국어</a> ·
  <a href="README.hi.md">हिन्दी</a> ·
  <a href="README.ar.md">العربية</a>
</p>

> [!WARNING]
> **試作品はまだ一度も製作されていません。基板を発注、製作しないでください。** 設計段階、リビジョン 1.8 です。すべての基板は配線済みですが、実物のカードはまだ存在しません。このページ群の数値はすべて計算値であり、実測値ではありません。画像はコンピュータで描いたものです。[プロジェクトの状況](#project-status)を参照してください。

TorusCore は、普通の PC で大規模言語モデルを動かすためのオープンハードウェアのキャリアカードです。四つの [Axera A256S モジュール](https://www.axera-tech.com/en/product/3296.html)を搭載し、リング状に接続して、標準的な二スロット PCIe カードのスペース内で冷却します。

<p align="center">
  <a href="#the-card">カード</a> &nbsp;·&nbsp;
  <a href="#the-boards">基板</a> &nbsp;·&nbsp;
  <a href="#cooling">冷却</a> &nbsp;·&nbsp;
  <a href="#heatsink">ヒートシンク</a> &nbsp;·&nbsp;
  <a href="../simulations/README.md">シミュレーション</a> &nbsp;·&nbsp;
  <a href="#project-status">状況</a> &nbsp;·&nbsp;
  <a href="#help-the-project">協力</a> &nbsp;·&nbsp;
  <a href="#documents">文書</a>
</p>

<p><img src="../assets/renders/card-front.webp" width="100%" alt="ヒートシンク、ダクト、二基のファン、上端のブリッジを備えた TorusCore-A4 カードの完成図"></p>

<a id="the-card"></a>

## カード

| | カード一枚 | カード二枚 |
| :--- | :---: | :---: |
| AI モジュール | 4 | 8 |
| LPDDR5X メモリ、最大 | 512&nbsp;GB | 2&nbsp;x 512&nbsp;GB |
| 一つのモデルが使えるモジュール数 | 4 | カードごとに 4 |
| 帯域幅、GB/s | 1,092 | 2,184 |
| 演算性能、TOPS (FP4) | 1,024 | 2,048 |
| 定格負荷時の発熱 | 234&nbsp;W | 468&nbsp;W |

LPDDR5X は DDR5 メモリの低消費電力タイプです。メモリ、帯域幅、演算性能はモジュールのデータシートに記載されたピーク値です。最大メモリ構成には 128&nbsp;GB のモジュールが必要です。このモジュールには内蔵ストレージがありません。そのため最初のカードは 32 または 64&nbsp;GB のモジュールで、カードあたり最大 256&nbsp;GB を予定しています。

**定格負荷**とは、各モジュールが最大の連続消費電力 50&nbsp;W で動作する状態です。カードのほかの部品が 34&nbsp;W を加えます。

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/blocks-dark.svg">
  <img src="../assets/charts/blocks-light.svg" width="100%" alt="ブロック図：リング状の四つのモジュール、PC のスロットにつながる PCIe スイッチ、SFP+ と USB-C">
</picture>
</p>

- **PC スロットを通るデータはわずかです。** 大量のデータは、モジュール同士がカード上のリングで直接やり取りします。PC は質問を送り、回答のテキストを受け取るだけなので、データ量はごくわずかです。そのため PCIe 3.0 x4 の接続一本（約 3.5 GB/s）で足ります。この速度が効くのは主にモデルの読み込み中で、モジュールは自分の SSD からも読み込めます。
- **一般的な PC に対応。** カードのコネクタはフルサイズの PCIe ですが、使うのは四レーンだけです。カード上のスイッチがレーンをモジュール間で共有するため、マザーボード側でスロットを分割する必要はありません。
- **高速リング。** モジュール間は AXLink を使って 32 GT/s でデータをやり取りし、PC のスロットに負荷をかけません。
- **専用ストレージ。** すべてのモジュールに M.2 2230 SSD スロットがあります。
- **専用ネットワーク。** 二つの SFP+ ポートで、他のマシンと 10 Gb/s で接続できます。モジュール M0 と M1 は、SSD か SFP+ ポートのどちらか一方を使います。同時には使えません。
- **低コストの基板。** すべてのキャリア基板は同じ 8 層構成です。部品と生基板の費用はカードあたり約 $396 です。ブリッジ用ソケットで約 $39 が加わります。モジュール、冷却部品、ブリッジの生基板は含みません。

> [!NOTE]
> **部品は今後変わる可能性があります。** TorusCore の目標は一つです。実際に購入できる部品で、できる限り低価格な AI 推論プラットフォームを作ることです。価格と在庫は市場で変動するため、後のリビジョンでは一部の部品を、より安いものや入手しやすいものに置き換える場合があります。代替品は同じ機能を保ち、同じチェックに合格しなければなりません。現在の選定と価格の日付は[部品表](../bom_carrier_a4.md)にあります。

<a id="in-a-pc"></a>

## PC に組み込んだ状態

<p><img src="../assets/renders/pc-one-card.webp" width="100%" alt="TorusCore カード一枚、電源、マザーボード、メモリ、ケーブルが入った開いた PC"></p>

カード一枚は、通常の ATX ケースで二スロットを占有します。電源ユニットからの専用電源ケーブルが必要です。

<a id="two-cards"></a>

### カード二枚

<p><img src="../assets/renders/pc-two-cards.webp" width="100%" alt="TorusCore カード二枚、電源、マザーボード、メモリ、ケーブルが入った開いた PC"></p>

二枚のカードは隣り合うスロットに挿します。それぞれが自分のブリッジ、四モジュールのリング、電源ケーブルを持ちます。PC がリクエストを二枚に振り分けます。画像は、提案中の A8 ブリッジで二枚のカードをつないだ状態です（下の注を参照）。

> [!NOTE]
> **TorusCore-A8 は提案段階で、Axera の承認待ちです。** 背の高いブリッジ一枚で二枚のカードをつなぎ、八モジュールの一つのリングにする案です。Axera の公開資料に記載されているのは二モジュールと四モジュールのシステムだけです。Axera が大きいリングを確認するまで、このブリッジを製作しないでください。キャリア基板はすでに対応できるように準備してあります。

<p align="center">
  <a href="../assets/renders/pc-cards.webp"><img src="../assets/renders/pc-cards.webp" width="400" alt="提案中の A8 ブリッジでつないだ二枚のカードの拡大図"></a>
  <a href="../assets/renders/pc-rear.webp"><img src="../assets/renders/pc-rear.webp" width="400" alt="通気孔付きブラケットが二つある PC の背面"></a>
</p>

<a id="the-boards"></a>

## 基板

二枚のキャリア基板が、ヒートシンクを挟んで向かい合います。三枚目の小さな基板が両者をつなぎます。

<a id="carriers"></a>

### キャリア基板

<p><img src="../assets/renders/pcb-a-assembled.webp" width="100%" alt="部品実装済みでモジュールのない PCB-A"></p>

**PCB-A、下側の基板。** 312 x 111 mm、部品数 469。モジュール M0 と M1 の搭載位置、PCIe エッジとスイッチ、12 V 入力、SFP+、USB-C。

<p><img src="../assets/renders/pcb-b-assembled.webp" width="100%" alt="部品実装済みでモジュールのない PCB-B"></p>

**PCB-B、上側の基板。** 245 x 98 mm、部品数 190。モジュール M2 と M3 の搭載位置と、二台の M.2 ドライブ。表面を下にして取り付けます。

<a id="modules"></a>

### モジュール

<p><img src="../assets/renders/module-mounting.webp" width="100%" alt="PCB-A の上にある二つのモジュールと、圧接コネクタ、スタンドオフ、ねじ"></p>

各モジュールは、ねじ付きスタンドオフに五本の M2.5 ねじで固定します。モジュールとキャリアの間のコネクタは、はんだ付けではなく圧接です。キャリア側には金パッドしかないので、モジュールは交換できます。

<a id="bridge"></a>

### ブリッジ

<p align="center">
  <a href="../assets/renders/bridge-a4.webp"><img src="../assets/renders/bridge-a4.webp" width="400" alt="八個のソケットを持つ一枚用ブリッジ"></a>
  <a href="../assets/renders/bridge-a8.webp"><img src="../assets/renders/bridge-a8.webp" width="400" alt="十六個のソケットを持つ二枚用ブリッジ"></a>
</p>

ブリッジは基板間のケーブルの代わりになります。上端の小さな凹部にある金接点に押し込んで取り付けます。短いタイプは一枚のカードの二枚の基板をつなぎます。長身タイプは二枚のカードをつなぐもので、提案段階であり、Axera の承認待ちです。[ブリッジのしくみ](../bridges.md)。

<a id="bare-boards"></a>

### 生基板

<p align="center">
  <a href="../assets/renders/pcb-a-bare-top.webp"><img src="../assets/renders/pcb-a-bare-top.webp" width="400" alt="PCB-A の生基板、表面"></a>
  <a href="../assets/renders/pcb-a-bare-bottom.webp"><img src="../assets/renders/pcb-a-bare-bottom.webp" width="400" alt="PCB-A の生基板、裏面"></a>
  <a href="../assets/renders/pcb-b-bare-top.webp"><img src="../assets/renders/pcb-b-bare-top.webp" width="400" alt="PCB-B の生基板、表面"></a>
  <a href="../assets/renders/pcb-b-bare-bottom.webp"><img src="../assets/renders/pcb-b-bare-bottom.webp" width="400" alt="PCB-B の生基板、裏面"></a>
</p>

PCB-A の表面と裏面、続いて PCB-B です。開口部は、モジュール下面のメモリチップを逃がすためのものです。画像を選ぶと拡大できます。

<a id="cooling"></a>

## 冷却

<p><img src="../assets/renders/flow-3d.webp" width="100%" alt="空気の流れのアニメーション。ファンから入り、ヒートシンクで温まり、ブラケットのグリルから出ます"></p>

二基の 40 mm ファンが、密閉ダクトを通して空気を送ります。銅の[ヒートシンク](#heatsink)が、下から二つ、上から二つ、四つのモジュールすべてに同時に接触します。空気はブラケットのグリルから PC の外へ出ます。アニメーションは、カバーを非表示にした [3D 流体計算](../simulations/airflow.md)です。色は空気の温度を表します。

<p><img src="../assets/renders/card-exploded.webp" width="100%" alt="カードの分解図"></p>

上から順に、バックプレート、PCB-B、ダクトとファンを備えたヒートシンク、PCB-A、バックプレートです。ブリッジは上端にあります。

<p align="center">
  <a href="../assets/renders/card-bracket.webp"><img src="../assets/renders/card-bracket.webp" width="400" alt="ブラケット側から見たカード"></a>
  <a href="../assets/renders/bracket-grille.webp"><img src="../assets/renders/bracket-grille.webp" width="400" alt="グリル、SFP+、USB-C の開口があるブラケット"></a>
  <a href="../assets/renders/card-fans.webp"><img src="../assets/renders/card-fans.webp" width="400" alt="ファン側から見たカード"></a>
  <a href="../assets/renders/heatsink-fins.webp"><img src="../assets/renders/heatsink-fins.webp" width="400" alt="上側のプレートを非表示にしたヒートシンクのフィン"></a>
</p>

画像はプロジェクトの CAD ファイルから作成しています。印刷ロゴはイメージとして描いたものです。

<a id="heatsink"></a>

## ヒートシンク

<p><img src="../assets/renders/heatsink.webp" width="100%" alt="ヒートシンク単体：平らなヒートパイプを持つ二枚の銅プレート、チップとメモリ用の盛り上がった銅、プレートの間のアルミフィン"></p>

モジュールのメインチップには蓋がありません。ヒートシンクは、わずか 12.8 x 10.0 mm のむき出しのシリコンに直接触れます。そのため、熱が出る場所に**盛り上がった銅**があります。メインチップごとに銅ブロックが一つ、メモリチップ二つごとに銅バーが一本です。**ヒートパイプ**は中に少量の水が入った密閉銅管で、熱をカードの長さ方向に運びます。薄いアルミフィンがその熱を空気に渡します。

<p><img src="../assets/renders/heatsink-parts.webp" width="100%" alt="分解したヒートシンクの部品"></p>

| 部品 | 数 | 寸法（mm） |
| :--- | ---: | ---: |
| 平らなヒートパイプ | 8 | 2.0 x 8.3 x 174 |
| メインチップ用の銅ブロック | 4 | 24 x 24 x 1.0 |
| メモリ用の銅バー | 8 | 12 x 40 x 1.0 |
| アルミフィン | 54 | 厚さ 0.2 |
| ヒートシンク全体、567 g | 1 | 176 x 80 x 19 |

- **低価格で作れる設計。** 一般的な部品、一回のはんだ付け、片面一回の切削だけで作れるので、小さな工場でも対応できます。
- **ヒートパイプはしっかり固定されます。** 全長にわたってはんだ付けされ、片側はフィン、反対側は銅バーと銅ブロックに固定されています。計算では、50 g の衝撃ではんだにかかる負荷は最大 1.0 MPa です。100 °C でもはんだは 15.6 MPa に耐えます。試作品での確認が必要です。
- **メーカー向けファイル：** [図面（PDF）](../../hardware/mechanical/toruscore_a4_heatsink_drawing.pdf)と [3D モデル（STEP）](../../hardware/mechanical/toruscore_a4_heatsink.step)。

> [!WARNING]
> **試作品も含めて、まだ注文しないでください。** メインチップの高さがまだ確定していません。Axera による確認か、実物のモジュールの測定が必要です。

[ヒートシンクのページ](../heatsink.md)（英語）に、すべての部品、公差、温度、メーカーに確認する内容があります。

<a id="simulations"></a>

## シミュレーション

| 確認項目 | 結果 | 限度値 |
| :--- | ---: | ---: |
| チップ温度、215 W、35 °C の空気 | 77.8&nbsp;°C | 80&nbsp;°C |
| ファン位置で最も熱い空気、静音キット 215 W / 強力キット 200 W | 35 / 45&nbsp;°C | - |
| モデルが応答中のファン騒音 | 44&nbsp;dBA | 38&nbsp;dBA |
| 32 本の高速レーンで最も小さいアイ | 56.7&nbsp;mV<br>0.53&nbsp;UI | 15&nbsp;mV<br>0.30&nbsp;UI 以上 |
| 最悪の 32 GT/s レーンの損失、カード一枚、公称値 | 26.2&nbsp;dB | 28&nbsp;dB |
| 同じレーン、基板材料が最悪条件の場合 | 29.0&nbsp;dB | 28&nbsp;dB |
| 最大電圧降下 | 2.4% | 5% |
| 基板ルールエラー（DRC と ERC） | 0 | 0 |
| 3D 上の部品干渉 | 0 | 0 |

**公称値**と**最悪条件**は基板材料の状態を表します。公称値は標準の基板材料の典型的なロットです。最悪条件は、同じ材料で損失が 20% 大きいロットです。これはプロジェクトの仮定であり、測定値ではありません（[正確な意味](../simulations/signal-integrity.md#what-nominal-and-worst-case-mean)）。

独立したレビューはまだ行われていません。表の二行は目標値を超えています。一つ目は騒音です。小さなむき出しのチップ、SSD、PCIe スイッチには、計画より多くの空気が必要です。二つ目は損失です。基板材料が最悪条件の場合、PCB-A と PCB-B の間の 16 本のレーンのうち 4 本で、損失が 28 dB を超えます。モデルでは、これらのレーンのアイは開いたままです。提案中の二枚リングでは、公称値でも一つのレーンが目標値を超えます。10 Gb/s では、標準の基板材料を使ったモデル計算で、二つの SFP+ ポートのすべての銅の経路が 8.2 dB の限度値を下回ります。理由と対策案は[高速信号](../simulations/signal-integrity.md)で説明しています。

### 高速レーン

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/eye-diagram-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-dark.svg">
  <img src="../assets/charts/eye-diagram-light.svg" width="100%" alt="一枚の基板上で最も弱いレーンと、ブリッジを通る最も弱いレーンのアイダイアグラム。どちらのアイも赤いテスト用のアイより大きい。">
</picture>
</p>

モジュールは 32 本のレーンでデータをやり取りします。各レーンの速度は 32 GT/s です。図は、モデルで最も弱い二本のレーンです。中央の空いた部分が**アイ**（目）で、ここで受信側は 1 と 0 を見分けられます。赤いひし形は、同じ速度の公開規格である PCIe 5.0 の受信側が、まだ動作しなければならない最も小さいアイです。32 本すべてのレーンのアイは、これより大きくなっています。[アイダイアグラムの読み方](../simulations/signal-integrity.md#eye-diagrams-of-the-32-lanes)。

### 温度と騒音

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/operating-points-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-dark.svg">
  <img src="../assets/charts/operating-points-light.svg" width="100%" alt="六つの動作条件におけるチップとメモリの温度とファン騒音">
</picture>
</p>

**すべてのテスト（データとコマンド付き）：**

- [温度と騒音](../simulations/thermal.md)
- [ダクト内の気流](../simulations/airflow.md)
- [高速信号](../simulations/signal-integrity.md)
- [電源](../simulations/power-integrity.md)
- [基板と組み立ての確認](../simulations/board-checks.md)

<a id="project-status"></a>

## プロジェクトの状況

配線と 3D アセンブリは完了しています。次の点が解決するまで、製造は保留です。

- **メインチップの高さ。** Axera の公開資料には 2.00、2.44、3.97 mm という値があります。ヒートシンクはこの値に左右されます。
- **モジュールのコネクタとねじ。** 型番、ランドパターン、モジュールの固定方法を Axera に確認する必要があります。
- **32 GT/s リンク。** ブリッジで損失が増えます。Axera とソケットメーカーの電気モデルで信号を確認する必要があります。提案中の二枚リングには、より良い材料か短い配線が必要です。
- **PCIe スイッチのクロック出力。** 公開データシートには、グラウンドへの抵抗が必要かどうかが書かれていません。答えによって基板が変わる可能性があるため、製造の前に Diodes の回答が必要です。
- **気流と温度。** 余裕は小さいです。試作機で実測する必要があります。
- **基板メーカー。** 層構成、インピーダンス、金接点の確認と、テストクーポンが必要です。
- **コントローラのファームウェア。** 作成済みで、PC とエミュレータでのテストに合格していますが、実際のカードではまだ一度も動かしていません。温度の限度値は熱モデルから求めたもので、実測による確認が必要です。

完全な一覧は [docs/status.md](../status.md) にあります。Axera への質問は [docs/gate0_vendor_checklist.md](../gate0_vendor_checklist.md) にあります。

<a id="help-the-project"></a>

## プロジェクトに協力する

このプロジェクトは、一人が空き時間で進めています。どんな協力も役に立ちます。**独立したレビューは大歓迎です**。回路図、基板、電源、高速信号、冷却、機構、文章のどれでもかまいません。

修正すべき点を見つけたら、[issue を作成](https://github.com/ALENOC/TorusCore/issues/new/choose)し、合ったフォームを選んでください。フォームでは誤りの場所と根拠の記入を求めます。これにより各報告をすばやく確認できます。

| フォーム | 用途 |
| :--- | :--- |
| Design error | 回路図、基板、部品表、機構の誤り |
| Independent review | レビューの結果。すべて正しい場合も含みます |
| Simulation or calculation | 正しくないと思われる数値やモデル |
| Document or translation | 誤り、分かりにくい文章、翻訳の不備 |
| Proposal | 変更のアイデア |

守っていただく少数のルールは [CONTRIBUTING.md](../../CONTRIBUTING.md) にあります。

<a id="documents"></a>

## 文書

- [DESIGN_SPEC.md](../../DESIGN_SPEC.md)：基本仕様、決定事項、調査結果
- [docs/simulations](../simulations/README.md)：すべてのシミュレーション結果
- [docs/bridges.md](../bridges.md)：一枚用と二枚用のブリッジ基板
- [docs/toruscore_a4_spec.md](../toruscore_a4_spec.md)：カードの仕組みと予想速度
- [docs/heatsink.md](../heatsink.md)：ヒートシンク（部品、図面、製作の依頼）
- [docs/thermal_cooling_design_a4.md](../thermal_cooling_design_a4.md)：冷却設計
- [docs/bom_carrier_a4.md](../bom_carrier_a4.md)：部品表と費用
- [docs/mcu_pinout_a4.md](../mcu_pinout_a4.md)：マイコンのピン配置と電源シーケンス
- [docs/decisions_a4.md](../decisions_a4.md)：設計上の選択とリビジョン
- [hardware](../../hardware/README.md)：KiCad 10 プロジェクト、3D モデル、CAD
- [firmware](../../firmware/README.md)：コントローラのファームウェア、テスト、保守ツール
- [LICENSING.md](../../LICENSING.md)：ライセンスの詳細

<details>
<summary><b>主な部品</b></summary>

| 機能 | 部品 |
| :--- | :--- |
| AI モジュール | Axera A256S (AX8860P) |
| PCIe スイッチ | Diodes PI7C9X3G808GP |
| コントローラ | STM32G030C8T6 |
| クロック | LMK6H, 2x PI6CB33802, PI6CB33402 |
| モジュール電源 | 4x TPS548B28, 5 V |
| ブリッジ用ソケット | TE 2327679-1 |
| ファン | 2x San Ace 40 9GA0412P3J01 |
| 基板 | 8 層（ブリッジは 10 層）、NP-175F、黒、ENIG |

</details>

<details>
<summary><b>チェックを再実行する</b></summary>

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

基板には KiCad 10 が必要です。その他のテストは各シミュレーションのページに記載しています。

</details>

<a id="licensing"></a>

## ライセンス

TorusCore はオープンハードウェアです。使用、改変、製作、販売ができます。ハードウェアや文書の改変版を共有する場合は、同じライセンスで変更内容を公開しなければなりません。

| 対象 | ライセンス |
| :--- | :--- |
| ハードウェア | [CERN-OHL-S-2.0](../../LICENSES/CERN-OHL-S-2.0.txt) |
| ファームウェア | [MIT](../../firmware/LICENSE) |
| ソフトウェア | [Apache-2.0](../../software/LICENSE) |
| 文書、ロゴ、画像 | [CC-BY-SA-4.0](../../LICENSES/CC-BY-SA-4.0.txt) |
| Axera モジュールの 3D モデル | [MIT](../../LICENSES/MIT.txt)、著作権 Axera |

できること、しなければならないこと、他者由来の素材については [LICENSING.md](../../LICENSING.md) で説明しています。

<a id="support-the-project"></a>

## プロジェクトを支援する

TorusCore は、今のところ設計だけの存在です。次の段階は実機です。最初の基板を製作し、テスト用に四つの AI モジュールを購入します。これはプロジェクトで最も費用のかかる部分です。このカードが動くところを見たい方は、金額を問わずご寄付いただければ、基板とモジュールの費用の助けになります。

<p align="center">
  <a href="https://buymeacoffee.com/alenoc">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/buy-me-a-coffee-dark.svg">
      <img src="../assets/logo/buy-me-a-coffee-light.svg" width="280" alt="コーヒーをおごる">
    </picture>
  </a>
</p>

<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/designed-in-italy-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-wide-dark.svg">
    <img src="../assets/logo/designed-in-italy-wide-light.svg" width="100%" alt="イタリアで設計">
  </picture>
</p>
