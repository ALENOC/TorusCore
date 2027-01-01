<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/banner-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/banner-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/banner-wide-dark.svg">
    <img src="../assets/logo/banner-wide-light.svg" width="100%" alt="TorusCore. Четыре ИИ-модуля, 512 GB памяти LPDDR5X, одна карта PCIe.">
  </picture>
</p>

<p align="center">
  <a href="#project-status"><img src="../assets/badges/status.svg" height="28" alt="Статус: стадия проектирования"></a>
  <a href="../decisions_a4.md"><img src="../assets/badges/revision.svg" height="28" alt="Ревизия 1.8"></a>
  <a href="../../hardware/README.md"><img src="../assets/badges/kicad.svg" height="28" alt="KiCad 10"></a>
  <a href="../../LICENSES/CERN-OHL-S-2.0.txt"><img src="../assets/badges/hardware.svg" height="28" alt="Лицензия на аппаратную часть: CERN-OHL-S-2.0"></a>
  <a href="../../firmware/LICENSE"><img src="../assets/badges/firmware.svg" height="28" alt="Лицензия на прошивку: MIT"></a>
  <a href="../../software/LICENSE"><img src="../assets/badges/software.svg" height="28" alt="Лицензия на программное обеспечение: Apache-2.0"></a>
  <a href="../../LICENSES/CC-BY-SA-4.0.txt"><img src="../assets/badges/docs.svg" height="28" alt="Лицензия на документы: CC BY-SA 4.0"></a>
</p>

<p align="center">
  <a href="../../README.md">English</a> ·
  <a href="README.it.md">Italiano</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.pt-BR.md">Português</a> ·
  <b>Русский</b> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a> ·
  <a href="README.hi.md">हिन्दी</a> ·
  <a href="README.ar.md">العربية</a>
</p>

> [!WARNING]
> **Прототип ещё ни разу не был собран. Не заказывайте и не собирайте платы.** Стадия проектирования, ревизия 1.8. Все платы разведены, но ни одной карты ещё не существует. Все числа на этих страницах получены расчётом, а не измерением, а картинки нарисованы на компьютере. См. [статус проекта](#project-status).

TorusCore представляет собой несущую плату с открытым аппаратным обеспечением, на которой большие языковые модели работают в обычном ПК. На ней стоят четыре [модуля Axera A256S](https://www.axera-tech.com/en/product/3296.html). Карта соединяет их в кольцо и охлаждает в объёме стандартной двухслотовой карты PCIe.

<p align="center">
  <a href="#the-card">Карта</a> &nbsp;·&nbsp;
  <a href="#the-boards">Платы</a> &nbsp;·&nbsp;
  <a href="#cooling">Охлаждение</a> &nbsp;·&nbsp;
  <a href="#heatsink">Радиатор</a> &nbsp;·&nbsp;
  <a href="../simulations/README.md">Симуляции</a> &nbsp;·&nbsp;
  <a href="#project-status">Статус</a> &nbsp;·&nbsp;
  <a href="#help-the-project">Помощь</a> &nbsp;·&nbsp;
  <a href="#documents">Документы</a>
</p>

<p><img src="../assets/renders/card-front.webp" width="100%" alt="Карта TorusCore-A4 в сборе: радиатор, воздуховод, два вентилятора и мост на верхней кромке"></p>

<a id="the-card"></a>

## Карта

| | Одна карта | Две карты |
| :--- | :---: | :---: |
| ИИ-модули | 4 | 8 |
| Память LPDDR5X, до | 512&nbsp;GB | 2&nbsp;x 512&nbsp;GB |
| Модулей, доступ&shy;ных одной модели | 4 | 4 на карту |
| Пропуск&shy;ная способ&shy;ность, GB/s | 1 092 | 2 184 |
| Вычис&shy;ления, TOPS (FP4) | 1 024 | 2 048 |
| Тепло при номиналь&shy;ной нагрузке | 234&nbsp;W | 468&nbsp;W |

LPDDR5X относится к энергоэкономичным типам памяти DDR5. Объём памяти, пропускная способность и производительность указаны как пиковые значения из даташита модуля. Для максимального объёма памяти нужны модули на 128&nbsp;GB. У таких модулей нет встроенного накопителя. Поэтому первые карты планируются с модулями на 32 или 64&nbsp;GB, то есть до 256&nbsp;GB на карту.

**Номинальная нагрузка** означает, что каждый модуль работает на своей максимальной длительной мощности, 50&nbsp;W. Остальные части карты добавляют 34&nbsp;W.

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/blocks-dark.svg">
  <img src="../assets/charts/blocks-light.svg" width="100%" alt="Блок-схема: четыре модуля в кольце, коммутатор PCIe к слоту ПК, SFP+ и USB-C">
</picture>
</p>

- **Через слот ПК идёт мало данных.** Модули обмениваются большими объёмами данных напрямую, по кольцу на карте. ПК только отправляет вопрос и получает текст ответа, а это очень мало данных. Поэтому достаточно одного подключения PCIe 3.0 x4, около 3,5 GB/s. Его скорость важна в основном при загрузке модели, но модули могут загрузить её и со своих SSD.
- **Подходит для обычных ПК.** У карты полноразмерный разъём PCIe, но она использует только четыре линии. Коммутатор на карте делит их между модулями, поэтому материнской плате не нужно делить слот.
- **Быстрое кольцо.** Модули обмениваются данными по AXLink на скорости 32 GT/s и не нагружают слот ПК.
- **Собственные накопители.** У каждого модуля есть слот для SSD M.2 2230.
- **Собственная сеть.** Два порта SFP+ дают соединения 10 Gb/s с другими машинами. Модули M0 и M1 используют либо свой SSD, либо свой порт SFP+, но не оба сразу.
- **Недорогие платы.** Все несущие платы используют один и тот же 8-слойный стек. Компоненты и платы без монтажа стоят около $396 на карту. Разъёмы моста добавляют около $39. Модули, охлаждение и сама плата моста без монтажа не включены.

> [!NOTE]
> **Компоненты со временем могут меняться.** У TorusCore одна цель: платформа для инференса ИИ по минимально возможной цене из компонентов, которые действительно можно купить. Цены и наличие меняются вместе с рынком, поэтому в следующих ревизиях часть компонентов могут заменить на более дешёвые или доступные. Замена должна сохранять функцию и проходить те же проверки. В [перечне компонентов](../bom_carrier_a4.md) указаны текущий выбор и дата цен.

<a id="in-a-pc"></a>

## В компьютере

<p><img src="../assets/renders/pc-one-card.webp" width="100%" alt="Открытый ПК с одной картой TorusCore, блоком питания, материнской платой, памятью и кабелями"></p>

Одна карта занимает два слота в обычном корпусе ATX. Ей нужен отдельный кабель питания от блока питания.

<a id="two-cards"></a>

### Две карты

<p><img src="../assets/renders/pc-two-cards.webp" width="100%" alt="Открытый ПК с двумя картами TorusCore, блоком питания, материнской платой, памятью и кабелями"></p>

Две карты стоят в соседних слотах. У каждой свой мост, своё кольцо из четырёх модулей и свой кабель питания. ПК распределяет запросы между двумя картами. На изображениях две карты соединены предлагаемым мостом A8, см. примечание ниже.

> [!NOTE]
> **TorusCore-A8 пока только предложение, ожидающее одобрения Axera.** Один высокий мост объединил бы две карты в общее кольцо из восьми модулей. В открытых документах Axera описаны только системы из двух и четырёх модулей, поэтому не изготавливайте этот мост, пока Axera не подтвердит большое кольцо. Несущие платы уже подготовлены для него.

<p align="center">
  <a href="../assets/renders/pc-cards.webp"><img src="../assets/renders/pc-cards.webp" width="400" alt="Две карты, соединённые предлагаемым мостом A8, крупным планом"></a>
  <a href="../assets/renders/pc-rear.webp"><img src="../assets/renders/pc-rear.webp" width="400" alt="Задняя панель ПК с двумя вентилируемыми планками"></a>
</p>

<a id="the-boards"></a>

## Платы

Две несущие платы стоят лицом друг к другу, между ними находится радиатор. Их соединяет третья, маленькая плата.

<a id="carriers"></a>

### Несущие платы

<p><img src="../assets/renders/pcb-a-assembled.webp" width="100%" alt="PCB-A с компонентами, без модулей"></p>

**PCB-A, нижняя плата.** 312 x 111 mm, 469 компонентов. Места для модулей M0 и M1, краевой разъём и коммутатор PCIe, вход 12 V, SFP+, USB-C.

<p><img src="../assets/renders/pcb-b-assembled.webp" width="100%" alt="PCB-B с компонентами, без модулей"></p>

**PCB-B, верхняя плата.** 245 x 98 mm, 190 компонентов. Места для модулей M2 и M3 и два накопителя M.2. Плата устанавливается компонентами вниз.

<a id="modules"></a>

### Модули

<p><img src="../assets/renders/module-mounting.webp" width="100%" alt="Два модуля над PCB-A с прижимным разъёмом, стойками и винтами"></p>

Каждый модуль крепится пятью винтами M2.5 в резьбовых стойках. Разъём между модулем и несущей платой прижимной, без пайки: на несущей плате есть только позолоченные площадки, поэтому модуль можно заменить.

<a id="bridge"></a>

### Мост

<p align="center">
  <a href="../assets/renders/bridge-a4.webp"><img src="../assets/renders/bridge-a4.webp" width="400" alt="Мост для одной карты с восемью разъёмами"></a>
  <a href="../assets/renders/bridge-a8.webp"><img src="../assets/renders/bridge-a8.webp" width="400" alt="Мост для двух карт с шестнадцатью разъёмами"></a>
</p>

Мост заменяет кабели между платами. Он надевается на позолоченные контакты в небольших углублениях верхней кромки. Короткая версия соединяет две платы одной карты. Высокая версия соединяет две карты и является предложением, ожидающим одобрения Axera. [Как работает мост](../bridges.md).

<a id="bare-boards"></a>

### Платы без компонентов

<p align="center">
  <a href="../assets/renders/pcb-a-bare-top.webp"><img src="../assets/renders/pcb-a-bare-top.webp" width="400" alt="PCB-A без компонентов, верхняя сторона"></a>
  <a href="../assets/renders/pcb-a-bare-bottom.webp"><img src="../assets/renders/pcb-a-bare-bottom.webp" width="400" alt="PCB-A без компонентов, нижняя сторона"></a>
  <a href="../assets/renders/pcb-b-bare-top.webp"><img src="../assets/renders/pcb-b-bare-top.webp" width="400" alt="PCB-B без компонентов, верхняя сторона"></a>
  <a href="../assets/renders/pcb-b-bare-bottom.webp"><img src="../assets/renders/pcb-b-bare-bottom.webp" width="400" alt="PCB-B без компонентов, нижняя сторона"></a>
</p>

Верх и низ PCB-A, затем PCB-B. Вырезы освобождают место для микросхем памяти под модулями. Нажмите на картинку, чтобы увеличить её.

<a id="cooling"></a>

## Охлаждение

<p><img src="../assets/renders/flow-3d.webp" width="100%" alt="Анимация воздушного потока: воздух входит через вентиляторы, нагревается в радиаторе и выходит через решётку планки"></p>

Два вентилятора 40 mm прогоняют воздух через герметичный воздуховод. Медный [радиатор](#heatsink) касается сразу всех четырёх модулей: двух снизу и двух сверху. Воздух выходит из ПК через решётку планки. На анимации показан [3D-расчёт потока](../simulations/airflow.md) со скрытыми крышками. Цвет обозначает температуру воздуха.

<p><img src="../assets/renders/card-exploded.webp" width="100%" alt="Разнесённый вид карты"></p>

Сверху вниз: задняя пластина, PCB-B, радиатор с воздуховодом и вентиляторами, PCB-A, задняя пластина. Мост находится на верхней кромке.

<p align="center">
  <a href="../assets/renders/card-bracket.webp"><img src="../assets/renders/card-bracket.webp" width="400" alt="Карта со стороны планки"></a>
  <a href="../assets/renders/bracket-grille.webp"><img src="../assets/renders/bracket-grille.webp" width="400" alt="Планка с решёткой и отверстиями для SFP+ и USB-C"></a>
  <a href="../assets/renders/card-fans.webp"><img src="../assets/renders/card-fans.webp" width="400" alt="Карта со стороны вентиляторов"></a>
  <a href="../assets/renders/heatsink-fins.webp"><img src="../assets/renders/heatsink-fins.webp" width="400" alt="Рёбра радиатора со скрытой верхней пластиной"></a>
</p>

Картинки построены из CAD-файлов проекта. Напечатанный логотип нарисован для иллюстрации.

<a id="heatsink"></a>

## Радиатор

<p><img src="../assets/renders/heatsink.webp" width="100%" alt="Радиатор отдельно: две медные пластины с плоскими тепловыми трубками, медные выступы для чипов и памяти, алюминиевые рёбра между пластинами"></p>

У главных чипов модулей нет крышки: радиатор касается открытого кристалла размером всего 12,8 x 10,0 mm. Поэтому у него есть **медные выступы** там, где возникает тепло: блок на каждом главном чипе и планка на каждых двух чипах памяти. **Тепловые трубки**, закрытые медные трубки с небольшим количеством воды внутри, переносят тепло вдоль карты. Тонкие алюминиевые рёбра отдают его воздуху.

<p><img src="../assets/renders/heatsink-parts.webp" width="100%" alt="Детали радиатора по отдельности"></p>

| Деталь | Число | Размеры, mm |
| :--- | ---: | ---: |
| Плоские тепловые трубки | 8 | 2,0 x 8,3 x 174 |
| Медные блоки для главных чипов | 4 | 24 x 24 x 1,0 |
| Медные планки для памяти | 8 | 12 x 40 x 1,0 |
| Алюми&shy;ниевые рёбра | 54 | толщина 0,2 |
| Радиатор целиком, 567 g | 1 | 176 x 80 x 19 |

- **Рассчитан на низкую цену.** Нужны только распространённые детали, одна пайка и одна фрезеровка с каждой стороны, поэтому его могут предложить и небольшие мастерские.
- **Тепловые трубки держатся прочно.** Они припаяны по всей длине: с одной стороны к рёбрам, с другой к медным планкам и блокам. В расчёте удар 50 g нагружает припой не больше чем на 1,0 MPa. При 100 °C припой выдерживает 15,6 MPa. Это должен подтвердить образец.
- **Файлы для изготовителя:** [чертёж (PDF)](../../hardware/mechanical/toruscore_a4_heatsink_drawing.pdf) и [3D-модель (STEP)](../../hardware/mechanical/toruscore_a4_heatsink.step).

> [!WARNING]
> **Пока не заказывайте его, даже как образец.** Высота главного чипа ещё не подтверждена: это должна сделать Axera, или нужно измерить настоящий модуль.

На [странице радиатора](../heatsink.md) есть все детали, допуски, температуры и вопросы к изготовителю (на английском).

<a id="simulations"></a>

## Симуляции

| Проверка | Расчёт | Предел |
| :--- | ---: | ---: |
| Темпера&shy;тура чипов, 215 W, воздух 35 °C | 77,8&nbsp;°C | 80&nbsp;°C |
| Самый горячий воздух у вентиля&shy;торов, тихий комплект при 215 W / мощный при 200 W | 35 / 45&nbsp;°C | - |
| Шум вентиля&shy;торов, пока модель отвечает | 44&nbsp;dBA | 38&nbsp;dBA |
| Наимень&shy;ший «глаз» 32 быстрых линий | 56,7&nbsp;mV<br>0,53&nbsp;UI | не менее 15&nbsp;mV<br>0,30&nbsp;UI |
| Потери в худшей линии 32 GT/s, одна карта, номинал | 26,2&nbsp;dB | 28&nbsp;dB |
| Та же линия, худший случай материала платы | 29,0&nbsp;dB | 28&nbsp;dB |
| Наиболь&shy;шее падение напря&shy;жения | 2,4% | 5% |
| Ошибки проверки правил плат (DRC и ERC) | 0 | 0 |
| Пересе&shy;чения деталей в 3D | 0 | 0 |

**Номинал** и **худший случай** описывают материал платы. Номинал означает типичную партию стандартного материала. Худший случай означает партию того же материала с потерями на 20% больше. Это допущение проекта, а не измеренное значение ([точное значение](../simulations/signal-integrity.md#what-nominal-and-worst-case-mean)).

Независимой проверки пока не было. Две строки таблицы выходят за целевое значение. Первая касается шума: маленьким открытым чипам, SSD и коммутатору PCIe нужно больше воздуха, чем планировалось. Вторая касается потерь: при худшем случае материала 4 из 16 линий между PCB-A и PCB-B теряют больше 28 dB. В модели их «глаза» остаются открытыми. В предложенном кольце из двух карт одна линия выходит за целевое значение и при номинальных параметрах. При 10 Gb/s все медные участки двух портов SFP+ в модели ниже предела 8,2 дБ, со стандартным материалом платы. В разделе [Быстрые сигналы](../simulations/signal-integrity.md) объясняются причины и варианты решения.

### Быстрые линии

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/eye-diagram-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-dark.svg">
  <img src="../assets/charts/eye-diagram-light.svg" width="100%" alt="Глазковые диаграммы самой слабой линии на одной плате и самой слабой линии через мост. Оба «глаза» больше красного тестового.">
</picture>
</p>

Модули обмениваются данными по 32 линиям, каждая на 32 GT/s. На рисунке показаны две самые слабые линии в модели. Пустая область в центре называется **«глазом»**: в ней приёмник отличает 1 от 0. Красный ромб показывает наименьший «глаз», с которым ещё должен работать приёмник PCIe 5.0, общедоступного стандарта с той же скоростью. У всех 32 линий «глаз» больше. [Как читать глазковую диаграмму](../simulations/signal-integrity.md#eye-diagrams-of-the-32-lanes).

### Температура и шум

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/operating-points-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-dark.svg">
  <img src="../assets/charts/operating-points-light.svg" width="100%" alt="Температура чипов и памяти и шум вентиляторов в шести режимах работы">
</picture>
</p>

**Все тесты с данными и командами:**

- [Температура и шум](../simulations/thermal.md)
- [Поток воздуха в воздуховоде](../simulations/airflow.md)
- [Быстрые сигналы](../simulations/signal-integrity.md)
- [Питание](../simulations/power-integrity.md)
- [Проверки плат и сборки](../simulations/board-checks.md)

<a id="project-status"></a>

## Статус проекта

Трассировка и 3D-сборка завершены. Производство отложено, пока не закрыты следующие вопросы:

- **Высота главного чипа.** В открытых документах Axera указаны 2,00, 2,44 и 3,97 mm. От этого значения зависит радиатор.
- **Разъём модуля и винты.** Axera должна подтвердить артикул, посадочное место и способ крепления модуля.
- **Соединения 32 GT/s.** Мост добавляет потери. Сигнал нужно проверить на электрических моделях Axera и производителя разъёма, а для предложенного кольца из двух карт нужен лучший материал или более короткие дорожки.
- **Тактовые выходы коммутатора PCIe.** В открытой документации не сказано, нужны ли им резисторы на землю. Diodes должна ответить до производства, потому что ответ может изменить платы.
- **Поток воздуха и температура.** Запасы малы. Нужны измерения на образце.
- **Производитель плат.** Стек, импеданс и позолоченные контакты требуют подтверждения и тестового купона.
- **Прошивка контроллера.** Она написана и проходит тесты на ПК и в эмуляторе, но ещё ни разу не работала на карте. Её температурные пределы взяты из тепловой модели, и их нужно подтвердить измерениями.

Полный список есть в [docs/status.md](../status.md). Вопросы к Axera собраны в [docs/gate0_vendor_checklist.md](../gate0_vendor_checklist.md).

<a id="help-the-project"></a>

## Помогите проекту

Этот проект делает один человек в свободное время. Полезна любая помощь, и **независимые проверки очень приветствуются**: принципиальные схемы, платы, питание, быстрые сигналы, охлаждение, механика или тексты.

Если вы нашли, что исправить, [создайте issue](https://github.com/ALENOC/TorusCore/issues/new/choose) и выберите подходящую форму. В формах нужно указать место ошибки и источник, чтобы каждое сообщение можно было быстро проверить:

| Форма | Для чего |
| :--- | :--- |
| Ошибка проекта (Design error) | Ошибка в схемах, платах, перечне компонентов или механике |
| Независимая проверка (Independent review) | Результат проверки, даже если всё верно |
| Симуляция или расчёт (Simulation or calculation) | Число или модель, которые выглядят неправильно |
| Документ или перевод (Document or translation) | Неверный, непонятный или плохо переведённый текст |
| Предложение (Proposal) | Идея изменения |

В [CONTRIBUTING.md](../../CONTRIBUTING.md) описаны несколько правил, которые нужно соблюдать.

<a id="documents"></a>

## Документы

- [DESIGN_SPEC.md](../../DESIGN_SPEC.md): главная спецификация, решения и замечания
- [docs/simulations](../simulations/README.md): все результаты симуляций
- [docs/bridges.md](../bridges.md): платы мостов для одной и двух карт
- [docs/toruscore_a4_spec.md](../toruscore_a4_spec.md): как работает карта, ожидаемая скорость
- [docs/heatsink.md](../heatsink.md): радиатор: детали, чертёж, как заказать изготовление
- [docs/thermal_cooling_design_a4.md](../thermal_cooling_design_a4.md): конструкция охлаждения
- [docs/bom_carrier_a4.md](../bom_carrier_a4.md): перечень компонентов и стоимость
- [docs/mcu_pinout_a4.md](../mcu_pinout_a4.md): выводы микроконтроллера и последовательность включения питания
- [docs/decisions_a4.md](../decisions_a4.md): проектные решения и ревизии
- [hardware](../../hardware/README.md): проекты KiCad 10, 3D-модели и CAD
- [firmware](../../firmware/README.md): прошивка контроллера, тесты и сервисная утилита
- [LICENSING.md](../../LICENSING.md): подробно о лицензиях

<details>
<summary><b>Основные компоненты</b></summary>

| Функция | Компонент |
| :--- | :--- |
| ИИ-модуль | Axera A256S (AX8860P) |
| Коммутатор PCIe | Diodes PI7C9X3G808GP |
| Контроллер | STM32G030C8T6 |
| Тактирование | LMK6H, 2x PI6CB33802, PI6CB33402 |
| Питание модулей | 4x TPS548B28, 5 V |
| Разъёмы моста | TE 2327679-1 |
| Вентиляторы | 2x San Ace 40 9GA0412P3J01 |
| Платы | 8 слоёв (мост 10), NP-175F, чёрные, ENIG |

</details>

<details>
<summary><b>Как повторить проверки</b></summary>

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

Для плат нужен KiCad 10. Остальные тесты перечислены на странице каждой симуляции.

</details>

<a id="licensing"></a>

## Лицензии

TorusCore является открытым аппаратным обеспечением. Вы можете использовать, изменять, производить и продавать его. Если вы распространяете изменённую версию аппаратной части или документов, вы обязаны опубликовать свои изменения под той же лицензией.

| Содержимое | Лицензия |
| :--- | :--- |
| Hardware | [CERN-OHL-S-2.0](../../LICENSES/CERN-OHL-S-2.0.txt) |
| Firmware | [MIT](../../firmware/LICENSE) |
| Программное обеспечение | [Apache-2.0](../../software/LICENSE) |
| Документы, логотип и картинки | [CC-BY-SA-4.0](../../LICENSES/CC-BY-SA-4.0.txt) |
| 3D-модель модуля Axera | [MIT](../../LICENSES/MIT.txt), copyright Axera |

В [LICENSING.md](../../LICENSING.md) объясняется, что вам разрешено, что вы обязаны делать и какие материалы принадлежат другим авторам.

<a id="support-the-project"></a>

## Поддержите проект

Сегодня TorusCore существует только в виде проекта. Следующий шаг: настоящее железо, то есть изготовить первые платы и купить четыре ИИ-модуля для их проверки. Это самая дорогая часть проекта. Если вы хотите увидеть эту карту в работе, пожертвование любого размера поможет оплатить платы и модули.

<p align="center">
  <a href="https://buymeacoffee.com/alenoc">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/buy-me-a-coffee-dark.svg">
      <img src="../assets/logo/buy-me-a-coffee-light.svg" width="280" alt="Угостите меня кофе">
    </picture>
  </a>
</p>

<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/designed-in-italy-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-wide-dark.svg">
    <img src="../assets/logo/designed-in-italy-wide-light.svg" width="100%" alt="Разработано в Италии">
  </picture>
</p>
