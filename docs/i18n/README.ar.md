<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
<div dir="rtl">

<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/banner-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/banner-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/banner-wide-dark.svg">
    <img src="../assets/logo/banner-wide-light.svg" width="100%" alt="TorusCore. أربع وحدات ذكاء اصطناعي، وذاكرة LPDDR5X بسعة 512 GB، وبطاقة PCIe واحدة.">
  </picture>
</p>

<p align="center">
  <a href="#project-status"><img src="../assets/badges/status.svg" height="28" alt="الحالة: مرحلة التصميم"></a>
  <a href="../decisions_a4.md"><img src="../assets/badges/revision.svg" height="28" alt="المراجعة 1.8"></a>
  <a href="../../hardware/README.md"><img src="../assets/badges/kicad.svg" height="28" alt="KiCad 10"></a>
  <a href="../../LICENSES/CERN-OHL-S-2.0.txt"><img src="../assets/badges/hardware.svg" height="28" alt="رخصة العتاد: CERN-OHL-S-2.0"></a>
  <a href="../../firmware/LICENSE"><img src="../assets/badges/firmware.svg" height="28" alt="رخصة البرنامج الثابت: MIT"></a>
  <a href="../../software/LICENSE"><img src="../assets/badges/software.svg" height="28" alt="رخصة البرمجيات: Apache-2.0"></a>
  <a href="../../LICENSES/CC-BY-SA-4.0.txt"><img src="../assets/badges/docs.svg" height="28" alt="رخصة المستندات: CC BY-SA 4.0"></a>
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
  <a href="README.ko.md">한국어</a> ·
  <a href="README.hi.md">हिन्दी</a> ·
  <b>العربية</b>
</p>

> [!WARNING]
> **نموذج أولي لم يُصنع قط. لا تطلب اللوحات ولا تصنعها.** مرحلة التصميم، المراجعة 1.8. جميع اللوحات مكتملة التوجيه، لكن لا توجد أي بطاقة حتى الآن. كل رقم في هذه الصفحات ناتج عن حساب وليس عن قياس، والصور رسومات حاسوبية. راجع [حالة المشروع](#project-status).

TorusCore بطاقة حاملة مفتوحة العتاد تشغّل النماذج اللغوية الكبيرة على حاسوب عادي. تحمل أربع [وحدات Axera A256S](https://www.axera-tech.com/en/product/3296.html)، وتربطها في حلقة، وتبرّدها ضمن حيز بطاقة PCIe قياسية تشغل فتحتين.

<p align="center">
  <a href="#the-card">البطاقة</a> &nbsp;·&nbsp;
  <a href="#the-boards">اللوحات</a> &nbsp;·&nbsp;
  <a href="#cooling">التبريد</a> &nbsp;·&nbsp;
  <a href="#heatsink">المشتت الحراري</a> &nbsp;·&nbsp;
  <a href="../simulations/README.md">المحاكاة</a> &nbsp;·&nbsp;
  <a href="#project-status">الحالة</a> &nbsp;·&nbsp;
  <a href="#help-the-project">المساعدة</a> &nbsp;·&nbsp;
  <a href="#documents">المستندات</a>
</p>

<p><img src="../assets/renders/card-front.webp" width="100%" alt="بطاقة TorusCore-A4 كاملة مع المشتت الحراري ومجرى الهواء ومروحتين والجسر على الحافة العلوية"></p>

<a id="the-card"></a>

## البطاقة

| | بطاقة واحدة | بطاقتان |
| :--- | :---: | :---: |
| وحدات الذكاء الاصطناعي | 4 | 8 |
| ذاكرة LPDDR5X، حتى | 512&nbsp;GB | 2&nbsp;x 512&nbsp;GB |
| الوحدات التي يمكن لنموذج واحد استخدامها | 4 | 4 لكل بطاقة |
| عرض النطاق، GB/s | 1,092 | 2,184 |
| قدرة الحوسبة، TOPS (FP4) | 1,024 | 2,048 |
| الحرارة عند الحمل الاسمي | 234&nbsp;W | 468&nbsp;W |

LPDDR5X هي النوع منخفض استهلاك الطاقة من ذاكرة DDR5. قيم الذاكرة وعرض النطاق والحوسبة هي قيم قصوى من ورقة بيانات الوحدة. تحتاج أكبر سعة ذاكرة إلى وحدات بسعة 128&nbsp;GB. لا تحتوي هذه الوحدات على تخزين داخلي، لذلك من المخطط أن تُزوَّد البطاقات الأولى بوحدات بسعة 32 أو 64&nbsp;GB، أي حتى 256&nbsp;GB لكل بطاقة.

يعني **الحمل الاسمي** أن كل وحدة تعمل بأعلى قدرة مستمرة لها، وهي 50&nbsp;W. وتضيف بقية أجزاء البطاقة 34&nbsp;W.

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/blocks-dark.svg">
  <img src="../assets/charts/blocks-light.svg" width="100%" alt="مخطط صندوقي: أربع وحدات في حلقة، ومبدّل PCIe إلى فتحة الحاسوب، وSFP+ وUSB-C">
</picture>
</p>

- **يمر القليل من البيانات عبر فتحة الحاسوب.** تتبادل الوحدات البيانات الكبيرة مباشرة عبر الحلقة الموجودة على البطاقة. يرسل الحاسوب السؤال فقط ويستقبل نص الإجابة، وهي بيانات قليلة جداً. لذلك يكفي اتصال PCIe 3.0 x4 واحد، أي نحو 3.5 GB/s. تهم سرعته أساساً أثناء تحميل النموذج، ويمكن للوحدات أيضاً تحميله من أقراص SSD الخاصة بها.
- **تناسب الحواسيب الشائعة.** للبطاقة موصل PCIe بالحجم الكامل لكنها تستخدم أربعة مسارات فقط. يتقاسم هذه المسارات مبدّل على البطاقة بين الوحدات، لذلك لا تحتاج اللوحة الأم إلى تقسيم الفتحة.
- **حلقة سريعة.** تتبادل الوحدات البيانات عبر AXLink بسرعة 32 GT/s ولا تحمّل فتحة الحاسوب.
- **تخزين خاص.** لكل وحدة فتحة SSD من نوع M.2 2230.
- **شبكة خاصة.** يوفر منفذا SFP+ وصلات بسرعة 10 Gb/s إلى أجهزة أخرى. تستخدم الوحدتان M0 وM1 إما قرص SSD أو منفذ SFP+ الخاص بكل منهما، لا الاثنين معاً.
- **لوحات منخفضة التكلفة.** تستخدم جميع اللوحات الحاملة البنية نفسها ذات 8 طبقات. تكلف المكونات واللوحات العارية نحو $396 لكل بطاقة. وتضيف مقابس الجسر نحو $39. لا تشمل هذه التكلفة الوحدات ولا التبريد ولا لوحة الجسر العارية.

> [!NOTE]
> **قد تتغير المكونات مع الوقت.** لمشروع TorusCore هدف واحد: منصة لاستدلال الذكاء الاصطناعي بأقل سعر ممكن، مبنية من مكونات يمكنك شراؤها فعلاً. تتغير الأسعار والمخزون مع السوق، لذلك قد تستبدل المراجعات اللاحقة بعض المكونات بأخرى أرخص أو أسهل توفراً. يجب أن يحافظ البديل على الوظيفة وأن يجتاز الفحوص نفسها. تعرض [قائمة المكونات](../bom_carrier_a4.md) الاختيار الحالي وتاريخ سعره.

<a id="in-a-pc"></a>

## داخل الحاسوب

<p><img src="../assets/renders/pc-one-card.webp" width="100%" alt="حاسوب مفتوح فيه بطاقة TorusCore واحدة، ومزود الطاقة، واللوحة الأم، والذاكرة، والكابلات"></p>

تشغل البطاقة الواحدة فتحتين في صندوق ATX عادي. وتحتاج إلى كابل طاقة خاص بها من مزود الطاقة.

<a id="two-cards"></a>

### بطاقتان

<p><img src="../assets/renders/pc-two-cards.webp" width="100%" alt="حاسوب مفتوح فيه بطاقتا TorusCore، ومزود الطاقة، واللوحة الأم، والذاكرة، والكابلات"></p>

تُركّب البطاقتان في فتحتين متجاورتين. لكل منهما جسرها الخاص، وحلقتها الخاصة من أربع وحدات، وكابل طاقة خاص بها. يوزع الحاسوب الطلبات بين البطاقتين. تُظهر الصور البطاقتين موصولتين بجسر A8 المقترح، انظر الملاحظة أدناه.

> [!NOTE]
> **TorusCore-A8 مقترح بانتظار موافقة Axera.** سيجمع جسر مرتفع واحد البطاقتين في حلقة واحدة من ثماني وحدات. تصف وثائق Axera العامة أنظمة من وحدتين وأربع وحدات فقط، لذلك لا تصنع هذا الجسر قبل أن تؤكد Axera الحلقة الأكبر. اللوحات الحاملة مجهزة له مسبقاً.

<p align="center">
  <a href="../assets/renders/pc-cards.webp"><img src="../assets/renders/pc-cards.webp" width="400" alt="البطاقتان موصولتان بجسر A8 المقترح، منظر قريب"></a>
  <a href="../assets/renders/pc-rear.webp"><img src="../assets/renders/pc-rear.webp" width="400" alt="الجزء الخلفي من الحاسوب مع حاملي التثبيت المهوّيين"></a>
</p>

<a id="the-boards"></a>

## اللوحات

لوحتان حاملتان متقابلتان وبينهما المشتت الحراري. وتربطهما لوحة ثالثة صغيرة.

<a id="carriers"></a>

### اللوحات الحاملة

<p><img src="../assets/renders/pcb-a-assembled.webp" width="100%" alt="PCB-A مع مكوناتها، دون الوحدات"></p>

**PCB-A، اللوحة السفلية.** <span dir="ltr">312 x 111 mm</span>، وفيها 469 مكوناً. أماكن للوحدتين M0 وM1، وحافة PCIe والمبدّل، ومدخل 12 V، وSFP+، وUSB-C.

<p><img src="../assets/renders/pcb-b-assembled.webp" width="100%" alt="PCB-B مع مكوناتها، دون الوحدات"></p>

**PCB-B، اللوحة العلوية.** <span dir="ltr">245 x 98 mm</span>، وفيها 190 مكوناً. أماكن للوحدتين M2 وM3 ولقرصي M.2. تُركّب ووجهها إلى الأسفل.

<a id="modules"></a>

### الوحدات

<p><img src="../assets/renders/module-mounting.webp" width="100%" alt="وحدتان فوق PCB-A مع الموصل المركب بالضغط والدعامات والبراغي"></p>

تُثبَّت كل وحدة بخمسة براغٍ M2.5 في دعامات ملولبة. الموصل بين الوحدة واللوحة الحاملة يُركّب بالضغط دون لحام: ليس على اللوحة الحاملة سوى وسادات ذهبية، لذلك يمكن استبدال الوحدة.

<a id="bridge"></a>

### الجسر

<p align="center">
  <a href="../assets/renders/bridge-a4.webp"><img src="../assets/renders/bridge-a4.webp" width="400" alt="جسر لبطاقة واحدة بثمانية مقابس"></a>
  <a href="../assets/renders/bridge-a8.webp"><img src="../assets/renders/bridge-a8.webp" width="400" alt="جسر لبطاقتين بستة عشر مقبساً"></a>
</p>

يحل الجسر محل الكابلات بين اللوحات. يُركّب بالضغط على ملامسات ذهبية داخل تجاويف صغيرة في الحافة العلوية. تربط النسخة القصيرة لوحتي البطاقة الواحدة. أما النسخة المرتفعة فتربط بطاقتين، وهي مقترح بانتظار موافقة Axera. [كيف يعمل الجسر](../bridges.md).

<a id="bare-boards"></a>

### اللوحات العارية

<p align="center">
  <a href="../assets/renders/pcb-a-bare-top.webp"><img src="../assets/renders/pcb-a-bare-top.webp" width="400" alt="لوحة PCB-A العارية، الوجه العلوي"></a>
  <a href="../assets/renders/pcb-a-bare-bottom.webp"><img src="../assets/renders/pcb-a-bare-bottom.webp" width="400" alt="لوحة PCB-A العارية، الوجه السفلي"></a>
  <a href="../assets/renders/pcb-b-bare-top.webp"><img src="../assets/renders/pcb-b-bare-top.webp" width="400" alt="لوحة PCB-B العارية، الوجه العلوي"></a>
  <a href="../assets/renders/pcb-b-bare-bottom.webp"><img src="../assets/renders/pcb-b-bare-bottom.webp" width="400" alt="لوحة PCB-B العارية، الوجه السفلي"></a>
</p>

الوجهان العلوي والسفلي للوحة PCB-A، ثم للوحة PCB-B. تفسح الفتحات مكاناً لرقاقات الذاكرة الموجودة تحت الوحدات. اختر صورة لتكبيرها.

<a id="cooling"></a>

## التبريد

<p><img src="../assets/renders/flow-3d.webp" width="100%" alt="رسم متحرك للهواء: يدخل من المروحتين، ويسخن في المشتت الحراري، ويخرج من شبكة حامل التثبيت"></p>

تدفع مروحتان قياس 40 mm الهواء عبر مجرى محكم الإغلاق. يلامس [مشتت حراري](#heatsink) نحاسي الوحدات الأربع معاً، اثنتين من الأسفل واثنتين من الأعلى. يخرج الهواء من الحاسوب عبر شبكة حامل التثبيت. يعرض الرسم المتحرك [حساب تدفق 3D](../simulations/airflow.md) مع إخفاء الأغطية. يمثل اللون درجة حرارة الهواء.

<p><img src="../assets/renders/card-exploded.webp" width="100%" alt="منظر مفكك لأجزاء البطاقة"></p>

من الأعلى إلى الأسفل: اللوح الخلفي، وPCB-B، والمشتت الحراري مع مجرى الهواء والمروحتين، وPCB-A، واللوح الخلفي. يوجد الجسر على الحافة العلوية.

<p align="center">
  <a href="../assets/renders/card-bracket.webp"><img src="../assets/renders/card-bracket.webp" width="400" alt="البطاقة من جهة حامل التثبيت"></a>
  <a href="../assets/renders/bracket-grille.webp"><img src="../assets/renders/bracket-grille.webp" width="400" alt="حامل التثبيت مع الشبكة وفتحات SFP+ وUSB-C"></a>
  <a href="../assets/renders/card-fans.webp"><img src="../assets/renders/card-fans.webp" width="400" alt="البطاقة من جهة المروحتين"></a>
  <a href="../assets/renders/heatsink-fins.webp"><img src="../assets/renders/heatsink-fins.webp" width="400" alt="زعانف المشتت الحراري مع إخفاء الصفيحة العلوية"></a>
</p>

الصور مأخوذة من ملفات CAD الخاصة بالمشروع. الشعار المطبوع مرسوم للتوضيح فقط.

<a id="heatsink"></a>

## المشتت الحراري

<p><img src="../assets/renders/heatsink.webp" width="100%" alt="المشتت الحراري وحده: لوحان نحاسيان بأنابيب حرارية مسطحة، ونحاس بارز للرقائق والذاكرة، وزعانف ألمنيوم بين اللوحين"></p>

ليس للرقائق الرئيسية في الوحدات غطاء: يلامس المشتت السيليكون المكشوف مباشرة، ومقاسه <span dir="ltr">12.8 x 10.0 mm</span> فقط. لذلك يوجد **نحاس بارز** حيث تنشأ الحرارة: كتلة على كل رقاقة رئيسية وقضيب على كل رقاقتي ذاكرة. تنقل **الأنابيب الحرارية**، وهي أنابيب نحاسية مغلقة بداخلها قليل من الماء، الحرارة على طول البطاقة. ثم تنقلها زعانف رقيقة من الألمنيوم إلى الهواء.

<p><img src="../assets/renders/heatsink-parts.webp" width="100%" alt="أجزاء المشتت الحراري مفصولة"></p>

| الجزء | العدد | المقاس، mm |
| :--- | ---: | ---: |
| أنابيب حرارية مسطحة | 8 | <span dir="ltr">2.0 x 8.3 x 174</span> |
| كتل نحاسية للرقائق الرئيسية | 4 | <span dir="ltr">24 x 24 x 1.0</span> |
| قضبان نحاسية للذاكرة | 8 | <span dir="ltr">12 x 40 x 1.0</span> |
| زعانف ألمنيوم | 54 | السماكة 0.2 |
| المشتت الكامل، 567 g | 1 | <span dir="ltr">176 x 80 x 19</span> |

- **مصمم لسعر منخفض.** لا يحتاج إلا إلى أجزاء شائعة ولحام واحد وتفريز واحد لكل وجه، لذلك يمكن للورش الصغيرة أن تصنعه أيضاً.
- **تبقى الأنابيب الحرارية ثابتة في مكانها.** فهي ملحومة على كامل طولها، بين الزعانف من جهة والقضبان والكتل النحاسية من الجهة الأخرى. في الحساب تضع صدمة مقدارها 50 g على اللحام حملاً لا يتجاوز 1.0 MPa. وعند 100 °C يتحمل اللحام 15.6 MPa. ويجب أن تؤكد ذلك عينة.
- **ملفات للمصنّع:** [الرسم (PDF)](../../hardware/mechanical/toruscore_a4_heatsink_drawing.pdf) و[نموذج 3D (STEP)](../../hardware/mechanical/toruscore_a4_heatsink.step).

> [!WARNING]
> **لا تطلبه بعد، ولا حتى كعينة.** ارتفاع الرقاقة الرئيسية لم يُحسم بعد: يجب أن تؤكده Axera أو أن تُقاس وحدة حقيقية.

تحتوي [صفحة المشتت الحراري](../heatsink.md) (بالإنجليزية) على جميع الأجزاء والتفاوتات ودرجات الحرارة وما يجب أن تسأل المصنّع عنه.

<a id="simulations"></a>

## المحاكاة

| الفحص | النتيجة | الحد |
| :--- | ---: | ---: |
| درجة حرارة الرقائق، 215 W، هواء 35 °C | 77.8&nbsp;°C | 80&nbsp;°C |
| أسخن هواء عند المروحتين، الطقم الهادئ مع 215 W / القوي مع 200 W | 35 / 45&nbsp;°C | - |
| ضجيج المروحتين أثناء إجابة النموذج | 44&nbsp;dBA | 38&nbsp;dBA |
| أصغر عين في المسارات السريعة وعددها 32 | 56.7&nbsp;mV<br>0.53&nbsp;UI | 15&nbsp;mV<br>0.30&nbsp;UI<br>على الأقل |
| الفقد في أسوأ مسار 32 GT/s، بطاقة واحدة، القيم الاسمية | 26.2&nbsp;dB | 28&nbsp;dB |
| المسار نفسه، أسوأ حالة لمادة اللوحة | 29.0&nbsp;dB | 28&nbsp;dB |
| أكبر هبوط في الجهد | 2.4% | 5% |
| أخطاء قواعد اللوحة (DRC وERC) | 0 | 0 |
| التعارضات بين الأجزاء في النموذج 3D | 0 | 0 |

تصف **القيم الاسمية** و**أسوأ حالة** مادة اللوحة. تخص القيم الاسمية دفعة عادية من المادة القياسية. أما أسوأ حالة فهي دفعة من المادة نفسها بفقد أعلى بنسبة 20%. هذا افتراض من المشروع وليس قيمة مقاسة ([المعنى الدقيق](../simulations/signal-integrity.md#what-nominal-and-worst-case-mean)).

لم تُجرَ أي مراجعة مستقلة بعد. سطران في الجدول يتجاوزان القيمة المستهدفة. الأول هو الضجيج: تحتاج الرقائق المكشوفة الصغيرة وأقراص SSD ومبدّل PCIe إلى هواء أكثر مما كان مخططاً. والثاني هو الفقد: مع أسوأ حالة للمادة يتجاوز الفقد 28 dB في 4 من المسارات الـ 16 بين PCB-A و PCB-B. وتبقى عيون هذه المسارات مفتوحة في النموذج. وفي الحلقة المقترحة من بطاقتين يتجاوز مسار واحد القيمة المستهدفة حتى مع القيم الاسمية. وعند 10 Gb/s تقع جميع المسارات النحاسية لمنفذي SFP+ تحت حد 8.2 dB في النموذج، مع مادة اللوحة القياسية. تشرح صفحة [الإشارات السريعة](../simulations/signal-integrity.md) الأسباب والخيارات.

### المسارات السريعة

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/eye-diagram-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-dark.svg">
  <img src="../assets/charts/eye-diagram-light.svg" width="100%" alt="مخططا العين لأضعف مسار على لوحة واحدة ولأضعف مسار يمر عبر الجسر. كلتا العينين أكبر من عين الاختبار الحمراء.">
</picture>
</p>

تتبادل الوحدات البيانات عبر 32 مساراً، سرعة كل منها 32 GT/s. تعرض الصورة أضعف مسارين في النموذج. المساحة الفارغة في الوسط هي **العين**: فيها يستطيع المستقبِل أن يميّز 1 من 0. المعيّن الأحمر هو أصغر عين يجب أن يظل مستقبِل PCIe 5.0 يعمل بها، وهو معيار عام بالسرعة نفسها. عين كل مسار من المسارات الـ 32 أكبر من ذلك. [كيف تقرأ مخطط العين](../simulations/signal-integrity.md#eye-diagrams-of-the-32-lanes).

### الحرارة والضوضاء

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/operating-points-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-dark.svg">
  <img src="../assets/charts/operating-points-light.svg" width="100%" alt="درجة حرارة الرقائق والذاكرة وضجيج المروحتين في ست حالات تشغيل">
</picture>
</p>

**جميع الاختبارات، مع البيانات والأوامر:**

- [الحرارة والضجيج](../simulations/thermal.md)
- [تدفق الهواء في المجرى](../simulations/airflow.md)
- [الإشارات السريعة](../simulations/signal-integrity.md)
- [التغذية بالطاقة](../simulations/power-integrity.md)
- [فحوص اللوحة والتجميع](../simulations/board-checks.md)

<a id="project-status"></a>

## حالة المشروع

اكتمل التوجيه والتجميع بنموذج 3D. التصنيع متوقف إلى أن تُحسم هذه النقاط:

- **ارتفاع الرقاقة الرئيسية.** تذكر مستندات Axera العامة 2.00 و2.44 و3.97 mm. ويعتمد المشتت الحراري على هذه القيمة.
- **موصل الوحدة والبراغي.** يجب أن تؤكد Axera رقم القطعة، ونمط اللحام على اللوحة (land pattern)، وطريقة تثبيت الوحدة.
- **وصلات 32 GT/s.** يضيف الجسر فقداً. يجب فحص الإشارة باستخدام النماذج الكهربائية من Axera ومن صانع المقابس، وتحتاج الحلقة المقترحة من بطاقتين إلى مادة أفضل أو مسارات أقصر.
- **مخارج الساعة في مبدّل PCIe.** لا تذكر ورقة البيانات العامة ما إذا كانت تحتاج إلى مقاومات نحو الأرضي. يجب أن تجيب شركة Diodes قبل التصنيع، لأن الإجابة قد تغيّر اللوحات.
- **تدفق الهواء والحرارة.** الهوامش صغيرة. وتحتاج إلى قياس على عينة.
- **مصنّع اللوحات.** تحتاج بنية الطبقات والممانعة والملامسات الذهبية إلى تأكيد وإلى عينة اختبار (test coupon).
- **البرنامج الثابت للمتحكم.** كُتب واجتاز اختباراته على حاسوب وفي محاكٍ، لكنه لم يعمل على بطاقة قط. وحدود الحرارة فيه مأخوذة من النموذج الحراري، ويجب تأكيدها بالقياس.

القائمة الكاملة في [docs/status.md](../status.md). والأسئلة الموجهة إلى Axera في [docs/gate0_vendor_checklist.md](../gate0_vendor_checklist.md).

<a id="help-the-project"></a>

## ساعد المشروع

يعمل على هذا المشروع شخص واحد بدوام جزئي. كل مساعدة مفيدة، و**المراجعات المستقلة مرحب بها جداً**: المخططات، أو اللوحات، أو الطاقة، أو الإشارات السريعة، أو التبريد، أو الميكانيكا، أو النصوص.

إذا وجدت ما يحتاج إلى تصحيح، فيرجى [فتح issue](https://github.com/ALENOC/TorusCore/issues/new/choose) واختيار النموذج المناسب. تطلب النماذج موضع الخطأ ومصدراً، حتى يمكن التحقق من كل بلاغ بسرعة:

| النموذج | استخدمه من أجل |
| :--- | :--- |
| خطأ في التصميم <span dir="ltr">(Design error)</span> | خطأ في المخططات أو اللوحات أو قائمة المكونات أو الميكانيكا |
| مراجعة مستقلة <span dir="ltr">(Independent review)</span> | نتيجة مراجعة، حتى عندما يكون كل شيء صحيحاً |
| محاكاة أو حساب <span dir="ltr">(Simulation or calculation)</span> | رقم أو نموذج لا يبدو صحيحاً |
| مستند أو ترجمة <span dir="ltr">(Document or translation)</span> | نص خاطئ أو غير واضح أو سيئ الترجمة |
| اقتراح <span dir="ltr">(Proposal)</span> | فكرة لإجراء تغيير |

يحتوي [CONTRIBUTING.md](../../CONTRIBUTING.md) على القواعد القليلة الواجب اتباعها.

<a id="documents"></a>

## المستندات

- [DESIGN_SPEC.md](../../DESIGN_SPEC.md): المواصفة الرئيسية والقرارات والملاحظات المكتشفة
- [docs/simulations](../simulations/README.md): جميع نتائج المحاكاة
- [docs/bridges.md](../bridges.md): لوحات الجسر لبطاقة واحدة ولبطاقتين
- [docs/toruscore_a4_spec.md](../toruscore_a4_spec.md): كيف تعمل البطاقة والسرعة المتوقعة
- [docs/heatsink.md](../heatsink.md): المشتت الحراري: الأجزاء والرسم وكيفية تصنيعه
- [docs/thermal_cooling_design_a4.md](../thermal_cooling_design_a4.md): تصميم التبريد
- [docs/bom_carrier_a4.md](../bom_carrier_a4.md): قائمة المكونات والتكلفة
- [docs/mcu_pinout_a4.md](../mcu_pinout_a4.md): أطراف المتحكم الدقيق وتسلسل تشغيل الطاقة
- [docs/decisions_a4.md](../decisions_a4.md): خيارات التصميم والمراجعات
- [hardware](../../hardware/README.md): مشاريع KiCad 10 ونماذج 3D وملفات CAD
- [firmware](../../firmware/README.md): البرنامج الثابت للمتحكم واختباراته وأداة الخدمة
- [LICENSING.md](../../LICENSING.md): الرخص بالتفصيل

<details>
<summary><b>المكونات الرئيسية</b></summary>

| الوظيفة | القطعة |
| :--- | :--- |
| وحدة الذكاء الاصطناعي | Axera A256S (AX8860P) |
| مبدّل PCIe | Diodes PI7C9X3G808GP |
| المتحكم | STM32G030C8T6 |
| الساعات | LMK6H, 2x PI6CB33802, PI6CB33402 |
| تغذية الوحدات | 4x TPS548B28, 5 V |
| مقابس الجسر | TE 2327679-1 |
| المراوح | 2x San Ace 40 9GA0412P3J01 |
| اللوحات | 8 طبقات (الجسر 10)، NP-175F، سوداء، ENIG |

</details>

<details>
<summary><b>أعد تشغيل الفحوص</b></summary>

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

تحتاج اللوحات إلى KiCad 10. الاختبارات الأخرى مذكورة في كل صفحة محاكاة.

</details>

<a id="licensing"></a>

## الترخيص

TorusCore عتاد مفتوح. يمكنك استخدامه وتعديله وتصنيعه وبيعه. وإذا شاركت نسخة معدلة من العتاد أو المستندات، فيجب عليك نشر تعديلاتك بالرخصة نفسها.

| المحتوى | الرخصة |
| :--- | :--- |
| العتاد | [CERN-OHL-S-2.0](../../LICENSES/CERN-OHL-S-2.0.txt) |
| البرنامج الثابت | [MIT](../../firmware/LICENSE) |
| البرمجيات | [Apache-2.0](../../software/LICENSE) |
| المستندات والشعار والصور | [CC-BY-SA-4.0](../../LICENSES/CC-BY-SA-4.0.txt) |
| النموذج 3D لوحدة Axera | [MIT](../../LICENSES/MIT.txt)، حقوق النشر لشركة Axera |

يوضح [LICENSING.md](../../LICENSING.md) ما يمكنك فعله، وما يجب عليك فعله، وأي المواد مصدرها آخرون.

<a id="support-the-project"></a>

## ادعم المشروع

لا يوجد TorusCore اليوم إلا على شكل تصميم. الخطوة التالية هي العتاد الحقيقي: تصنيع اللوحات الأولى وشراء وحدات الذكاء الاصطناعي الأربع لاختبارها. هذا هو الجزء الأغلى في المشروع. إذا أردت أن ترى هذه البطاقة تعمل، فإن أي تبرع مهما كان حجمه يساعد في دفع ثمن اللوحات والوحدات.

<p align="center">
  <a href="https://buymeacoffee.com/alenoc">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/buy-me-a-coffee-dark.svg">
      <img src="../assets/logo/buy-me-a-coffee-light.svg" width="280" alt="اشترِ لي قهوة">
    </picture>
  </a>
</p>

<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/designed-in-italy-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-wide-dark.svg">
    <img src="../assets/logo/designed-in-italy-wide-light.svg" width="100%" alt="صُمّم في إيطاليا">
  </picture>
</p>

</div>
