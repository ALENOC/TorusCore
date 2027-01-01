<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/banner-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/banner-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/banner-wide-dark.svg">
    <img src="../assets/logo/banner-wide-light.svg" width="100%" alt="TorusCore. चार AI मॉड्यूल, 512 GB LPDDR5X मेमोरी, एक PCIe कार्ड।">
  </picture>
</p>

<p align="center">
  <a href="#project-status"><img src="../assets/badges/status.svg" height="28" alt="स्थिति: डिज़ाइन चरण"></a>
  <a href="../decisions_a4.md"><img src="../assets/badges/revision.svg" height="28" alt="रिविज़न 1.8"></a>
  <a href="../../hardware/README.md"><img src="../assets/badges/kicad.svg" height="28" alt="KiCad 10"></a>
  <a href="../../LICENSES/CERN-OHL-S-2.0.txt"><img src="../assets/badges/hardware.svg" height="28" alt="हार्डवेयर लाइसेंस: CERN-OHL-S-2.0"></a>
  <a href="../../firmware/LICENSE"><img src="../assets/badges/firmware.svg" height="28" alt="फ़र्मवेयर लाइसेंस: MIT"></a>
  <a href="../../software/LICENSE"><img src="../assets/badges/software.svg" height="28" alt="सॉफ़्टवेयर लाइसेंस: Apache-2.0"></a>
  <a href="../../LICENSES/CC-BY-SA-4.0.txt"><img src="../assets/badges/docs.svg" height="28" alt="दस्तावेज़ लाइसेंस: CC BY-SA 4.0"></a>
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
  <b>हिन्दी</b> ·
  <a href="README.ar.md">العربية</a>
</p>

> [!WARNING]
> **प्रोटोटाइप अभी तक कभी नहीं बना है। बोर्ड ऑर्डर न करें और न बनाएँ।** डिज़ाइन चरण, रिविज़न 1.8। सभी बोर्ड की राउटिंग हो चुकी है, लेकिन अभी कोई कार्ड मौजूद नहीं है। इन पृष्ठों का हर आँकड़ा एक गणना है, माप नहीं, और तस्वीरें कंप्यूटर से बनी ड्रॉइंग हैं। देखें [प्रोजेक्ट की स्थिति](#project-status)।

TorusCore एक ओपन हार्डवेयर कैरियर कार्ड है जो सामान्य PC पर बड़े भाषा मॉडल (large language models) चलाता है। इस पर चार [Axera A256S मॉड्यूल](https://www.axera-tech.com/en/product/3296.html) लगते हैं। यह उन्हें एक रिंग में जोड़ता है और एक मानक डुअल-स्लॉट PCIe कार्ड जितनी जगह के अंदर ठंडा रखता है।

<p align="center">
  <a href="#the-card">कार्ड</a> &nbsp;·&nbsp;
  <a href="#the-boards">बोर्ड</a> &nbsp;·&nbsp;
  <a href="#cooling">कूलिंग</a> &nbsp;·&nbsp;
  <a href="#heatsink">हीटसिंक</a> &nbsp;·&nbsp;
  <a href="../simulations/README.md">सिमुलेशन</a> &nbsp;·&nbsp;
  <a href="#project-status">स्थिति</a> &nbsp;·&nbsp;
  <a href="#help-the-project">मदद</a> &nbsp;·&nbsp;
  <a href="#documents">दस्तावेज़</a>
</p>

<p><img src="../assets/renders/card-front.webp" width="100%" alt="हीटसिंक, डक्ट, दो पंखों और ऊपरी किनारे पर ब्रिज के साथ पूरा TorusCore-A4 कार्ड"></p>

<a id="the-card"></a>

## कार्ड

| | एक कार्ड | दो कार्ड |
| :--- | :---: | :---: |
| AI मॉड्यूल | 4 | 8 |
| LPDDR5X मेमोरी, अधिकतम | 512&nbsp;GB | 2&nbsp;x 512&nbsp;GB |
| एक मॉडल कितने मॉड्यूल इस्तेमाल कर सकता है | 4 | हर कार्ड पर 4 |
| बैंडविड्थ, GB/s | 1,092 | 2,184 |
| कंप्यूट, TOPS (FP4) | 1,024 | 2,048 |
| सामान्य लोड पर गर्मी | 234&nbsp;W | 468&nbsp;W |

LPDDR5X, DDR5 मेमोरी का कम बिजली खाने वाला प्रकार है। मेमोरी, बैंडविड्थ और कंप्यूट के आँकड़े मॉड्यूल की डेटा शीट के पीक मान हैं। सबसे बड़ी मेमोरी के लिए 128&nbsp;GB वाले मॉड्यूल चाहिए। इन मॉड्यूल में अंदरूनी स्टोरेज नहीं है। इसलिए पहले कार्ड 32 या 64&nbsp;GB मॉड्यूल के साथ, यानी प्रति कार्ड 256&nbsp;GB तक, बनाने की योजना है।

**सामान्य लोड** का मतलब है कि हर मॉड्यूल अपनी सबसे ज़्यादा लगातार पावर, 50&nbsp;W, पर काम करता है। कार्ड के बाकी हिस्से 34&nbsp;W और जोड़ते हैं।

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/blocks-dark.svg">
  <img src="../assets/charts/blocks-light.svg" width="100%" alt="ब्लॉक डायग्राम: रिंग में चार मॉड्यूल, PC स्लॉट तक एक PCIe स्विच, SFP+ और USB-C">
</picture>
</p>

- **PC स्लॉट से बहुत कम डेटा गुज़रता है।** भारी डेटा मॉड्यूल आपस में सीधे, कार्ड की रिंग से बदलते हैं। PC केवल सवाल भेजता है और जवाब का टेक्स्ट पाता है, जो बहुत कम डेटा है। इसीलिए एक PCIe 3.0 x4 लिंक, लगभग 3.5 GB/s, काफ़ी है। इसकी गति मुख्य रूप से मॉडल लोड होते समय मायने रखती है, और मॉड्यूल उसे अपने SSD से भी लोड कर सकते हैं।
- **आम PC में चलता है।** कार्ड में पूरे आकार का PCIe कनेक्टर है, पर वह केवल चार लेन इस्तेमाल करता है। कार्ड पर लगा स्विच इन्हें मॉड्यूल के बीच बाँटता है, इसलिए मदरबोर्ड को स्लॉट बाँटने की ज़रूरत नहीं।
- **तेज़ रिंग।** मॉड्यूल AXLink पर 32 GT/s की गति से डेटा का आदान-प्रदान करते हैं और PC स्लॉट पर लोड नहीं डालते।
- **अपना स्टोरेज।** हर मॉड्यूल के लिए एक M.2 2230 SSD स्लॉट है।
- **अपना नेटवर्क।** दो SFP+ पोर्ट दूसरी मशीनों तक 10 Gb/s लिंक देते हैं। मॉड्यूल M0 और M1 या तो अपना SSD इस्तेमाल करते हैं या अपना SFP+ पोर्ट, दोनों एक साथ नहीं।
- **सस्ते बोर्ड।** सभी कैरियर बोर्ड एक ही 8-लेयर स्टैक इस्तेमाल करते हैं। पार्ट्स और खाली बोर्ड की लागत प्रति कार्ड लगभग $396 है। ब्रिज के सॉकेट लगभग $39 और जोड़ते हैं। मॉड्यूल, कूलिंग और ब्रिज का खाली बोर्ड इसमें शामिल नहीं हैं।

> [!NOTE]
> **पार्ट्स समय के साथ बदल सकते हैं।** TorusCore का एक ही लक्ष्य है: AI inference के लिए सबसे कम संभव कीमत का प्लेटफ़ॉर्म, ऐसे पार्ट्स से बना जिन्हें आप वाकई खरीद सकें। कीमतें और स्टॉक बाज़ार के साथ बदलते हैं, इसलिए आगे के रिविज़न कुछ पार्ट्स को सस्ते या आसानी से मिलने वाले पार्ट्स से बदल सकते हैं। नए पार्ट को वही काम करना होगा और वही जाँच पास करनी होंगी। [पार्ट्स सूची](../bom_carrier_a4.md) मौजूदा चुनाव और उसकी कीमत की तारीख दिखाती है।

<a id="in-a-pc"></a>

## PC के अंदर

<p><img src="../assets/renders/pc-one-card.webp" width="100%" alt="खुला PC जिसमें एक TorusCore कार्ड, पावर सप्लाई, मदरबोर्ड, मेमोरी और केबल हैं"></p>

एक कार्ड सामान्य ATX केस के दो स्लॉट लेता है। इसे पावर सप्लाई से अपनी अलग पावर केबल चाहिए।

<a id="two-cards"></a>

### दो कार्ड

<p><img src="../assets/renders/pc-two-cards.webp" width="100%" alt="खुला PC जिसमें दो TorusCore कार्ड, पावर सप्लाई, मदरबोर्ड, मेमोरी और केबल हैं"></p>

दो कार्ड पास-पास के स्लॉट में लगते हैं। हर कार्ड का अपना ब्रिज, चार मॉड्यूल की अपनी रिंग और अपनी पावर केबल होती है। PC अनुरोधों को दोनों कार्ड के बीच बाँटता है। चित्रों में दोनों कार्ड प्रस्तावित A8 ब्रिज से जुड़े दिखते हैं, नीचे का नोट देखें।

> [!NOTE]
> **TorusCore-A8 एक प्रस्ताव है, जिसे Axera की मंज़ूरी का इंतज़ार है।** एक ऊँचा ब्रिज दोनों कार्ड को आठ मॉड्यूल की एक ही रिंग में जोड़ेगा। Axera के सार्वजनिक दस्तावेज़ केवल दो और चार मॉड्यूल वाले सिस्टम बताते हैं, इसलिए जब तक Axera बड़ी रिंग की पुष्टि न करे, यह ब्रिज न बनाएँ। कैरियर बोर्ड इसके लिए पहले से तैयार हैं।

<p align="center">
  <a href="../assets/renders/pc-cards.webp"><img src="../assets/renders/pc-cards.webp" width="400" alt="प्रस्तावित A8 ब्रिज से जुड़े दोनों कार्ड, पास से दृश्य"></a>
  <a href="../assets/renders/pc-rear.webp"><img src="../assets/renders/pc-rear.webp" width="400" alt="दो हवादार ब्रैकेट के साथ PC का पिछला हिस्सा"></a>
</p>

<a id="the-boards"></a>

## बोर्ड

दो कैरियर बोर्ड एक-दूसरे के सामने होते हैं और उनके बीच हीटसिंक होता है। एक तीसरा छोटा बोर्ड उन्हें जोड़ता है।

<a id="carriers"></a>

### कैरियर बोर्ड

<p><img src="../assets/renders/pcb-a-assembled.webp" width="100%" alt="PCB-A अपने पार्ट्स के साथ, मॉड्यूल के बिना"></p>

**PCB-A, निचला बोर्ड।** 312 x 111 mm, 469 पार्ट्स। मॉड्यूल M0 और M1 की जगह, PCIe एज और स्विच, 12 V इनपुट, SFP+, USB-C।

<p><img src="../assets/renders/pcb-b-assembled.webp" width="100%" alt="PCB-B अपने पार्ट्स के साथ, मॉड्यूल के बिना"></p>

**PCB-B, ऊपरी बोर्ड।** 245 x 98 mm, 190 पार्ट्स। मॉड्यूल M2 और M3 तथा दो M.2 ड्राइव की जगह। यह उलटा (नीचे की ओर मुँह करके) लगाया जाता है।

<a id="modules"></a>

### मॉड्यूल

<p><img src="../assets/renders/module-mounting.webp" width="100%" alt="PCB-A के ऊपर दो मॉड्यूल, उनके प्रेस-ऑन कनेक्टर, स्टैंडऑफ़ और स्क्रू के साथ"></p>

हर मॉड्यूल थ्रेड वाले स्टैंडऑफ़ में पाँच M2.5 स्क्रू से कसा जाता है। मॉड्यूल और कैरियर के बीच का कनेक्टर दबाकर लगाया जाता है, सोल्डर नहीं किया जाता: कैरियर पर केवल गोल्ड पैड हैं, इसलिए मॉड्यूल बदला जा सकता है।

<a id="bridge"></a>

### ब्रिज

<p align="center">
  <a href="../assets/renders/bridge-a4.webp"><img src="../assets/renders/bridge-a4.webp" width="400" alt="आठ सॉकेट वाला एक कार्ड का ब्रिज"></a>
  <a href="../assets/renders/bridge-a8.webp"><img src="../assets/renders/bridge-a8.webp" width="400" alt="सोलह सॉकेट वाला दो कार्ड का ब्रिज"></a>
</p>

ब्रिज बोर्डों के बीच केबल की जगह लेता है। यह ऊपरी किनारे के छोटे खाँचों में बने गोल्ड कॉन्टैक्ट पर दबाकर लगाया जाता है। छोटा संस्करण एक कार्ड के दोनों बोर्ड जोड़ता है। ऊँचा संस्करण दो कार्ड जोड़ता है और यह एक प्रस्ताव है, जिसे Axera की मंज़ूरी का इंतज़ार है। [ब्रिज कैसे काम करता है](../bridges.md)।

<a id="bare-boards"></a>

### खाली बोर्ड

<p align="center">
  <a href="../assets/renders/pcb-a-bare-top.webp"><img src="../assets/renders/pcb-a-bare-top.webp" width="400" alt="PCB-A खाली बोर्ड, ऊपरी सतह"></a>
  <a href="../assets/renders/pcb-a-bare-bottom.webp"><img src="../assets/renders/pcb-a-bare-bottom.webp" width="400" alt="PCB-A खाली बोर्ड, निचली सतह"></a>
  <a href="../assets/renders/pcb-b-bare-top.webp"><img src="../assets/renders/pcb-b-bare-top.webp" width="400" alt="PCB-B खाली बोर्ड, ऊपरी सतह"></a>
  <a href="../assets/renders/pcb-b-bare-bottom.webp"><img src="../assets/renders/pcb-b-bare-bottom.webp" width="400" alt="PCB-B खाली बोर्ड, निचली सतह"></a>
</p>

PCB-A की ऊपरी और निचली सतह, फिर PCB-B की। खुले हिस्से मॉड्यूल के नीचे लगी मेमोरी चिप के लिए जगह बनाते हैं। तस्वीर बड़ी करने के लिए उस पर क्लिक करें।

<a id="cooling"></a>

## कूलिंग

<p><img src="../assets/renders/flow-3d.webp" width="100%" alt="हवा का एनिमेशन: यह पंखों से अंदर आती है, हीटसिंक में गर्म होती है और ब्रैकेट की ग्रिल से बाहर निकलती है"></p>

दो 40 mm पंखे एक सीलबंद डक्ट में हवा धकेलते हैं। एक कॉपर [हीटसिंक](#heatsink) चारों मॉड्यूल को एक साथ छूता है, दो को नीचे से और दो को ऊपर से। हवा ब्रैकेट की ग्रिल से PC के बाहर निकलती है। एनिमेशन में ढक्कन छिपाकर एक [3D फ़्लो गणना](../simulations/airflow.md) दिखाई गई है। रंग हवा का तापमान बताता है।

<p><img src="../assets/renders/card-exploded.webp" width="100%" alt="कार्ड का एक्सप्लोडेड व्यू"></p>

ऊपर से नीचे: बैकप्लेट, PCB-B, डक्ट और पंखों के साथ हीटसिंक, PCB-A, बैकप्लेट। ब्रिज ऊपरी किनारे पर है।

<p align="center">
  <a href="../assets/renders/card-bracket.webp"><img src="../assets/renders/card-bracket.webp" width="400" alt="ब्रैकेट की ओर से दिखता कार्ड"></a>
  <a href="../assets/renders/bracket-grille.webp"><img src="../assets/renders/bracket-grille.webp" width="400" alt="ग्रिल, SFP+ और USB-C के खुले स्थानों वाला ब्रैकेट"></a>
  <a href="../assets/renders/card-fans.webp"><img src="../assets/renders/card-fans.webp" width="400" alt="पंखों की ओर से दिखता कार्ड"></a>
  <a href="../assets/renders/heatsink-fins.webp"><img src="../assets/renders/heatsink-fins.webp" width="400" alt="हीटसिंक के फ़िन, ऊपरी प्लेट छिपी हुई"></a>
</p>

तस्वीरें प्रोजेक्ट की CAD फ़ाइलों से बनी हैं। छपा हुआ लोगो केवल दिखाने के लिए बनाया गया है।

<a id="heatsink"></a>

## हीटसिंक

<p><img src="../assets/renders/heatsink.webp" width="100%" alt="अकेला हीटसिंक: चपटी हीट पाइप वाली दो कॉपर प्लेट, चिप और मेमोरी के लिए उभरा हुआ कॉपर, प्लेटों के बीच एल्युमिनियम फ़िन"></p>

मॉड्यूल की मुख्य चिप पर कोई ढक्कन नहीं है: हीटसिंक सीधे खुले सिलिकॉन को छूता है, जो सिर्फ़ 12.8 x 10.0 mm का है। इसलिए जहाँ गर्मी बनती है, वहाँ **उभरा हुआ कॉपर** है: हर मुख्य चिप पर एक ब्लॉक और हर दो मेमोरी चिप पर एक पट्टी। **हीट पाइप**, यानी थोड़े पानी वाली बंद कॉपर ट्यूब, गर्मी को कार्ड की लंबाई में फैलाती हैं। पतली एल्युमिनियम फ़िन उसे हवा को दे देती हैं।

<p><img src="../assets/renders/heatsink-parts.webp" width="100%" alt="हीटसिंक के अलग किए हुए हिस्से"></p>

| हिस्सा | संख्या | आकार, mm |
| :--- | ---: | ---: |
| चपटी हीट पाइप | 8 | 2.0 x 8.3 x 174 |
| मुख्य चिप के लिए कॉपर ब्लॉक | 4 | 24 x 24 x 1.0 |
| मेमोरी के लिए कॉपर पट्टियाँ | 8 | 12 x 40 x 1.0 |
| एल्युमिनियम फ़िन | 54 | 0.2 मोटी |
| पूरा हीटसिंक, 567 g | 1 | 176 x 80 x 19 |

- **कम कीमत के लिए बना।** इसमें सिर्फ़ आम हिस्से, एक बार सोल्डरिंग और हर तरफ़ एक बार मिलिंग चाहिए, इसलिए छोटी वर्कशॉप भी इसे बना सकती हैं।
- **हीट पाइप अपनी जगह पर मज़बूती से टिकी रहती हैं।** वे पूरी लंबाई में सोल्डर की गई हैं, एक तरफ़ फ़िन से और दूसरी तरफ़ कॉपर की पट्टियों और ब्लॉक से। गणना में 50 g का झटका सोल्डर पर ज़्यादा से ज़्यादा 1.0 MPa का भार डालता है। 100 °C पर सोल्डर 15.6 MPa सह सकता है। किसी सैंपल से इसकी पुष्टि ज़रूरी है।
- **निर्माता के लिए फ़ाइलें:** [ड्रॉइंग (PDF)](../../hardware/mechanical/toruscore_a4_heatsink_drawing.pdf) और [3D मॉडल (STEP)](../../hardware/mechanical/toruscore_a4_heatsink.step)।

> [!WARNING]
> **इसे अभी ऑर्डर न करें, सैंपल के तौर पर भी नहीं।** मुख्य चिप की ऊँचाई अभी तय नहीं है: Axera को इसकी पुष्टि करनी होगी, या किसी असली मॉड्यूल को मापना होगा।

[हीटसिंक पेज](../heatsink.md) (अंग्रेज़ी में) पर सभी हिस्से, टॉलरेंस, तापमान और निर्माता से पूछने वाली बातें हैं।

<a id="simulations"></a>

## सिमुलेशन

| जाँच | नतीजा | सीमा |
| :--- | ---: | ---: |
| चिप का तापमान, 215 W, 35 °C हवा | 77.8&nbsp;°C | 80&nbsp;°C |
| पंखों पर सबसे गर्म हवा, 215 W के साथ शांत किट / 200 W के साथ तेज़ किट | 35 / 45&nbsp;°C | - |
| मॉडल के जवाब देते समय पंखे का शोर | 44&nbsp;dBA | 38&nbsp;dBA |
| 32 तेज़ लेन में सबसे छोटी आई | 56.7&nbsp;mV<br>0.53&nbsp;UI | कम से कम 15&nbsp;mV<br>0.30&nbsp;UI |
| सबसे खराब 32 GT/s लेन का लॉस, एक कार्ड, नॉमिनल | 26.2&nbsp;dB | 28&nbsp;dB |
| वही लेन, बोर्ड मटीरियल की सबसे खराब स्थिति में | 29.0&nbsp;dB | 28&nbsp;dB |
| सबसे बड़ा वोल्टेज ड्रॉप | 2.4% | 5% |
| बोर्ड नियम की त्रुटियाँ (DRC और ERC) | 0 | 0 |
| 3D में पार्ट्स के बीच टकराव | 0 | 0 |

**नॉमिनल** और **सबसे खराब स्थिति** बोर्ड मटीरियल के बारे में हैं। नॉमिनल यानी मानक लैमिनेट का एक सामान्य लॉट। सबसे खराब स्थिति यानी उसी लैमिनेट का ऐसा लॉट जिसमें लॉस 20% ज़्यादा है। यह प्रोजेक्ट का अनुमान है, मापा हुआ मान नहीं ([सटीक अर्थ](../simulations/signal-integrity.md#what-nominal-and-worst-case-mean))।

अभी तक कोई स्वतंत्र समीक्षा नहीं हुई है। तालिका की दो पंक्तियाँ अपने लक्ष्य से ऊपर हैं। पहली है शोर: छोटी खुली चिप, SSD और PCIe स्विच को योजना से ज़्यादा हवा चाहिए। दूसरी है लॉस: मटीरियल की सबसे खराब स्थिति में PCB-A और PCB-B के बीच की 16 में से 4 लेन में लॉस 28 dB से ज़्यादा है। मॉडल में उनकी आई फिर भी खुली रहती है। दो कार्ड की प्रस्तावित रिंग में एक लेन नॉमिनल मानों पर भी लक्ष्य से ऊपर है। 10 Gb/s पर मॉडल में, मानक लैमिनेट के साथ, दोनों SFP+ पोर्ट के सभी तांबे के पथ 8.2 dB सीमा से नीचे हैं। [तेज़ सिग्नल](../simulations/signal-integrity.md) में कारण और विकल्प समझाए गए हैं।

### तेज़ लेन

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/eye-diagram-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-dark.svg">
  <img src="../assets/charts/eye-diagram-light.svg" width="100%" alt="एक ही बोर्ड की सबसे कमज़ोर लेन और ब्रिज से गुज़रने वाली सबसे कमज़ोर लेन के आई डायग्राम। दोनों आई लाल परीक्षण आई से बड़ी हैं।">
</picture>
</p>

मॉड्यूल 32 लेन पर डेटा का आदान-प्रदान करते हैं, हर लेन की गति 32 GT/s है। चित्र में मॉडल की दो सबसे कमज़ोर लेन हैं। बीच का खाली हिस्सा **आई** (आँख) है: वहाँ रिसीवर 1 और 0 में फ़र्क कर सकता है। PCIe 5.0 इसी गति का एक सार्वजनिक मानक है। लाल समचतुर्भुज वह सबसे छोटी आई है जिसके साथ उसके रिसीवर को भी काम करना चाहिए। सभी 32 लेन की आई इससे बड़ी है। [आई डायग्राम कैसे पढ़ें](../simulations/signal-integrity.md#eye-diagrams-of-the-32-lanes)।

### तापमान और शोर

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/operating-points-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-dark.svg">
  <img src="../assets/charts/operating-points-light.svg" width="100%" alt="छह ऑपरेटिंग स्थितियों में चिप और मेमोरी का तापमान और पंखे का शोर">
</picture>
</p>

**सभी टेस्ट, डेटा और कमांड के साथ:**

- [तापमान और शोर](../simulations/thermal.md)
- [डक्ट में एयरफ़्लो](../simulations/airflow.md)
- [तेज़ सिग्नल](../simulations/signal-integrity.md)
- [पावर सप्लाई](../simulations/power-integrity.md)
- [बोर्ड और असेंबली की जाँच](../simulations/board-checks.md)

<a id="project-status"></a>

## प्रोजेक्ट की स्थिति

राउटिंग और 3D असेंबली पूरी हो चुकी हैं। जब तक ये बिंदु सुलझ नहीं जाते, निर्माण (fabrication) रुका हुआ है:

- **मुख्य चिप की ऊँचाई।** Axera के सार्वजनिक दस्तावेज़ 2.00, 2.44 और 3.97 mm बताते हैं। हीटसिंक इसी मान पर निर्भर है।
- **मॉड्यूल कनेक्टर और स्क्रू।** Axera को पार्ट नंबर, लैंड पैटर्न और मॉड्यूल को कसने के तरीके की पुष्टि करनी होगी।
- **32 GT/s लिंक।** ब्रिज से लॉस बढ़ता है। सिग्नल की जाँच Axera और सॉकेट निर्माता के इलेक्ट्रिकल मॉडल से करनी होगी, और दो कार्ड की प्रस्तावित रिंग को बेहतर मटीरियल या छोटी ट्रेस चाहिए।
- **PCIe स्विच के क्लॉक आउटपुट।** सार्वजनिक डेटाशीट में यह नहीं लिखा है कि इन्हें ग्राउंड की ओर रेसिस्टर चाहिए या नहीं। निर्माण से पहले Diodes का जवाब ज़रूरी है, क्योंकि जवाब से बोर्ड बदल सकते हैं।
- **एयरफ़्लो और तापमान।** मार्जिन कम है। इन्हें एक सैंपल पर मापना ज़रूरी है।
- **बोर्ड निर्माता।** स्टैक, इम्पीडेंस और गोल्ड कॉन्टैक्ट के लिए पुष्टि और एक टेस्ट कूपन चाहिए।
- **कंट्रोलर फ़र्मवेयर।** यह लिखा जा चुका है और PC तथा एमुलेटर में अपने टेस्ट पास करता है, लेकिन अभी तक किसी कार्ड पर नहीं चला है। इसकी तापमान सीमाएँ थर्मल मॉडल से ली गई हैं और माप से इनकी पुष्टि करनी होगी।

पूरी सूची [docs/status.md](../status.md) में है। Axera के लिए सवाल [docs/gate0_vendor_checklist.md](../gate0_vendor_checklist.md) में हैं।

<a id="help-the-project"></a>

## प्रोजेक्ट की मदद करें

यह प्रोजेक्ट एक व्यक्ति अपने खाली समय में बना रहा है। हर मदद काम की है, और **स्वतंत्र समीक्षाओं का बहुत स्वागत है**: स्कीमैटिक, बोर्ड, पावर, तेज़ सिग्नल, कूलिंग, मैकेनिक्स या टेक्स्ट।

अगर आपको कुछ सुधारने लायक मिले, तो कृपया [एक issue खोलें](https://github.com/ALENOC/TorusCore/issues/new/choose) और सही फ़ॉर्म चुनें। फ़ॉर्म में गलती की जगह और स्रोत पूछा जाता है, ताकि हर रिपोर्ट जल्दी जाँची जा सके:

| फ़ॉर्म | कब इस्तेमाल करें |
| :--- | :--- |
| डिज़ाइन की गलती (Design error) | स्कीमैटिक, बोर्ड, पार्ट्स सूची या मैकेनिक्स में कोई गलती |
| स्वतंत्र समीक्षा (Independent review) | समीक्षा का नतीजा, सब कुछ सही हो तब भी |
| सिमुलेशन या गणना (Simulation or calculation) | कोई संख्या या मॉडल जो सही न लगे |
| दस्तावेज़ या अनुवाद (Document or translation) | गलत, अस्पष्ट या खराब अनुवाद वाला टेक्स्ट |
| प्रस्ताव (Proposal) | किसी बदलाव का विचार |

[CONTRIBUTING.md](../../CONTRIBUTING.md) में पालन करने के कुछ नियम हैं।

<a id="documents"></a>

## दस्तावेज़

- [DESIGN_SPEC.md](../../DESIGN_SPEC.md): मुख्य स्पेसिफ़िकेशन, निर्णय और निष्कर्ष
- [docs/simulations](../simulations/README.md): सभी सिमुलेशन नतीजे
- [docs/bridges.md](../bridges.md): एक और दो कार्ड के लिए ब्रिज बोर्ड
- [docs/toruscore_a4_spec.md](../toruscore_a4_spec.md): कार्ड कैसे काम करता है, अपेक्षित गति
- [docs/heatsink.md](../heatsink.md): हीटसिंक: हिस्से, ड्रॉइंग, इसे कैसे बनवाएँ
- [docs/thermal_cooling_design_a4.md](../thermal_cooling_design_a4.md): कूलिंग डिज़ाइन
- [docs/bom_carrier_a4.md](../bom_carrier_a4.md): पार्ट्स सूची और लागत
- [docs/mcu_pinout_a4.md](../mcu_pinout_a4.md): माइक्रोकंट्रोलर पिन और पावर सीक्वेंस
- [docs/decisions_a4.md](../decisions_a4.md): डिज़ाइन के चुनाव और रिविज़न
- [hardware](../../hardware/README.md): KiCad 10 प्रोजेक्ट, 3D मॉडल और CAD
- [firmware](../../firmware/README.md): कंट्रोलर का फ़र्मवेयर, टेस्ट और सर्विस टूल
- [LICENSING.md](../../LICENSING.md): लाइसेंस विस्तार से

<details>
<summary><b>मुख्य पार्ट्स</b></summary>

| काम | पार्ट |
| :--- | :--- |
| AI मॉड्यूल | Axera A256S (AX8860P) |
| PCIe स्विच | Diodes PI7C9X3G808GP |
| कंट्रोलर | STM32G030C8T6 |
| क्लॉक | LMK6H, 2x PI6CB33802, PI6CB33402 |
| मॉड्यूल सप्लाई | 4x TPS548B28, 5 V |
| ब्रिज सॉकेट | TE 2327679-1 |
| पंखे | 2x San Ace 40 9GA0412P3J01 |
| बोर्ड | 8 लेयर (ब्रिज 10), NP-175F, काला, ENIG |

</details>

<details>
<summary><b>जाँच दोबारा चलाएँ</b></summary>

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

बोर्ड के लिए KiCad 10 चाहिए। बाकी टेस्ट हर सिमुलेशन पेज पर दिए गए हैं।

</details>

<a id="licensing"></a>

## लाइसेंस

TorusCore ओपन हार्डवेयर है। आप इसे इस्तेमाल कर सकते हैं, बदल सकते हैं, बना सकते हैं और बेच सकते हैं। अगर आप हार्डवेयर या दस्तावेज़ों का बदला हुआ संस्करण साझा करते हैं, तो आपको अपने बदलाव उसी लाइसेंस के तहत प्रकाशित करने होंगे।

| सामग्री | लाइसेंस |
| :--- | :--- |
| हार्डवेयर | [CERN-OHL-S-2.0](../../LICENSES/CERN-OHL-S-2.0.txt) |
| फ़र्मवेयर | [MIT](../../firmware/LICENSE) |
| सॉफ़्टवेयर | [Apache-2.0](../../software/LICENSE) |
| दस्तावेज़, लोगो और तस्वीरें | [CC-BY-SA-4.0](../../LICENSES/CC-BY-SA-4.0.txt) |
| Axera मॉड्यूल का 3D मॉडल | [MIT](../../LICENSES/MIT.txt), कॉपीराइट Axera |

[LICENSING.md](../../LICENSING.md) बताता है कि आप क्या कर सकते हैं, आपको क्या करना ज़रूरी है और कौन-सी सामग्री दूसरों से आई है।

<a id="support-the-project"></a>

## प्रोजेक्ट को सहयोग दें

TorusCore आज केवल एक डिज़ाइन के रूप में मौजूद है। अगला कदम असली हार्डवेयर है: पहले बोर्ड बनवाना और उन्हें टेस्ट करने के लिए चार AI मॉड्यूल खरीदना। यह प्रोजेक्ट का सबसे महँगा हिस्सा है। अगर आप इस कार्ड को काम करते देखना चाहते हैं, तो किसी भी राशि का दान बोर्ड और मॉड्यूल का खर्च उठाने में मदद करता है।

<p align="center">
  <a href="https://buymeacoffee.com/alenoc">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/buy-me-a-coffee-dark.svg">
      <img src="../assets/logo/buy-me-a-coffee-light.svg" width="280" alt="मुझे एक कॉफ़ी पिलाएँ">
    </picture>
  </a>
</p>

<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/designed-in-italy-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-wide-dark.svg">
    <img src="../assets/logo/designed-in-italy-wide-light.svg" width="100%" alt="इटली में डिज़ाइन किया गया">
  </picture>
</p>
