<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/banner-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/banner-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/banner-wide-dark.svg">
    <img src="../assets/logo/banner-wide-light.svg" width="100%" alt="TorusCore. Quatre modules d'IA, 512 GB de mémoire LPDDR5X, une seule carte PCIe.">
  </picture>
</p>

<p align="center">
  <a href="#project-status"><img src="../assets/badges/status.svg" height="28" alt="État : phase de conception"></a>
  <a href="../decisions_a4.md"><img src="../assets/badges/revision.svg" height="28" alt="Révision 1.8"></a>
  <a href="../../hardware/README.md"><img src="../assets/badges/kicad.svg" height="28" alt="KiCad 10"></a>
  <a href="../../LICENSES/CERN-OHL-S-2.0.txt"><img src="../assets/badges/hardware.svg" height="28" alt="Licence du matériel : CERN-OHL-S-2.0"></a>
  <a href="../../firmware/LICENSE"><img src="../assets/badges/firmware.svg" height="28" alt="Licence du firmware : MIT"></a>
  <a href="../../software/LICENSE"><img src="../assets/badges/software.svg" height="28" alt="Licence du logiciel : Apache-2.0"></a>
  <a href="../../LICENSES/CC-BY-SA-4.0.txt"><img src="../assets/badges/docs.svg" height="28" alt="Licence des documents : CC BY-SA 4.0"></a>
</p>

<p align="center">
  <a href="../../README.md">English</a> ·
  <a href="README.it.md">Italiano</a> ·
  <a href="README.es.md">Español</a> ·
  <b>Français</b> ·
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
> **Prototype jamais construit. Ne commandez pas et ne fabriquez pas les cartes.** Phase de conception, révision 1.8. Tous les circuits sont routés, mais aucune carte n'existe. Chaque chiffre de ces pages est un calcul, pas une mesure, et les images sont des dessins par ordinateur. Voir [État du projet](#project-status).

TorusCore est une carte porteuse en matériel libre qui fait tourner de grands modèles de langage sur un PC ordinaire. Elle porte quatre [modules Axera A256S](https://www.axera-tech.com/en/product/3296.html), les relie en anneau et les refroidit dans l'encombrement d'une carte PCIe standard double slot.

<p align="center">
  <a href="#the-card">Carte</a> &nbsp;·&nbsp;
  <a href="#the-boards">Circuits imprimés</a> &nbsp;·&nbsp;
  <a href="#cooling">Refroidissement</a> &nbsp;·&nbsp;
  <a href="#heatsink">Dissipateur</a> &nbsp;·&nbsp;
  <a href="../simulations/README.md">Simulations</a> &nbsp;·&nbsp;
  <a href="#project-status">État</a> &nbsp;·&nbsp;
  <a href="#help-the-project">Aider</a> &nbsp;·&nbsp;
  <a href="#documents">Documents</a>
</p>

<p><img src="../assets/renders/card-front.webp" width="100%" alt="Carte TorusCore-A4 complète avec dissipateur, conduit, deux ventilateurs et le pont sur le bord supérieur"></p>

<a id="the-card"></a>

## La carte

| | Une carte | Deux cartes |
| :--- | :---: | :---: |
| Modules d'IA | 4 | 8 |
| Mémoire LPDDR5X, jusqu'à | 512&nbsp;GB | 2&nbsp;x 512&nbsp;GB |
| Modules utilisables par un seul modèle | 4 | 4 par carte |
| Bande passante, GB/s | 1 092 | 2 184 |
| Calcul, TOPS (FP4) | 1 024 | 2 048 |
| Chaleur à charge nominale | 234&nbsp;W | 468&nbsp;W |

LPDDR5X est la version basse consommation de la mémoire DDR5. La mémoire, la bande passante et le calcul sont les valeurs de crête de la fiche technique du module. La mémoire maximale demande des modules de 128&nbsp;GB. Ces modules n'ont pas de stockage interne. Les premières cartes sont donc prévues avec des modules de 32 ou 64&nbsp;GB, jusqu'à 256&nbsp;GB par carte.

**Charge nominale** signifie que chaque module travaille à sa puissance continue maximale, 50&nbsp;W. Les autres parties de la carte ajoutent 34&nbsp;W.

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/blocks-dark.svg">
  <img src="../assets/charts/blocks-light.svg" width="100%" alt="Schéma fonctionnel : quatre modules en anneau, un switch PCIe vers le slot du PC, SFP+ et USB-C">
</picture>
</p>

- **Peu de données passent par le port du PC.** Les modules échangent les données lourdes directement, par l'anneau de la carte. Le PC envoie seulement la question et reçoit le texte de la réponse : c'est très peu de données. Une liaison PCIe 3.0 x4, environ 3,5 GB/s, suffit donc. Sa vitesse compte surtout pendant le chargement d'un modèle, et les modules peuvent aussi le charger depuis leurs propres SSD.
- **Convient aux PC courants.** La carte a un connecteur PCIe pleine taille mais n'utilise que quatre lignes. Un switch sur la carte les partage entre les modules, la carte mère n'a donc pas à diviser le port.
- **Anneau rapide.** Les modules échangent leurs données par AXLink à 32 GT/s et ne chargent pas le slot du PC.
- **Stockage propre.** Chaque module a un emplacement pour SSD M.2 2230.
- **Réseau propre.** Deux ports SFP+ offrent des liens à 10 Gb/s vers d'autres machines. Les modules M0 et M1 utilisent soit leur SSD, soit leur port SFP+, pas les deux à la fois.
- **Circuits imprimés peu coûteux.** Toutes les cartes porteuses utilisent le même empilage à 8 couches. Les composants et les circuits nus coûtent environ $396 par carte. Les connecteurs du pont ajoutent environ $39. Les modules, le refroidissement et le circuit nu du pont ne sont pas inclus.

> [!NOTE]
> **Les composants peuvent changer avec le temps.** TorusCore a un seul but : une plateforme d'inférence IA au prix le plus bas possible, faite de composants que l'on peut réellement acheter. Les prix et les stocks suivent le marché, les révisions suivantes pourront donc remplacer certains composants par d'autres moins chers ou plus faciles à trouver. Un remplaçant doit garder la même fonction et passer les mêmes vérifications. La [liste des composants](../bom_carrier_a4.md) indique le choix actuel et la date du prix.

<a id="in-a-pc"></a>

## Dans un PC

<p><img src="../assets/renders/pc-one-card.webp" width="100%" alt="PC ouvert avec une carte TorusCore, alimentation, carte mère, mémoire et câbles"></p>

Une carte occupe deux slots d'un boîtier ATX normal. Elle a besoin de son propre câble d'alimentation venant du bloc d'alimentation.

<a id="two-cards"></a>

### Deux cartes

<p><img src="../assets/renders/pc-two-cards.webp" width="100%" alt="PC ouvert avec deux cartes TorusCore, alimentation, carte mère, mémoire et câbles"></p>

Les deux cartes occupent des slots voisins. Chacune a son propre pont, son propre anneau de quatre modules et son propre câble d'alimentation. Le PC répartit les requêtes entre les deux cartes. Les images montrent les deux cartes réunies par le pont A8 proposé, voir la note ci-dessous.

> [!NOTE]
> **TorusCore-A8 est une proposition, en attente de l'approbation d'Axera.** Un seul pont haut réunirait les deux cartes en un anneau unique de huit modules. Les documents publics d'Axera ne décrivent que des systèmes de deux et quatre modules : ne construisez pas ce pont avant qu'Axera ne confirme le grand anneau. Les cartes porteuses sont déjà prévues pour lui.

<p align="center">
  <a href="../assets/renders/pc-cards.webp"><img src="../assets/renders/pc-cards.webp" width="400" alt="Les deux cartes réunies par le pont A8 proposé, vue rapprochée"></a>
  <a href="../assets/renders/pc-rear.webp"><img src="../assets/renders/pc-rear.webp" width="400" alt="Arrière du PC avec les deux équerres ajourées"></a>
</p>

<a id="the-boards"></a>

## Les circuits imprimés

Deux cartes porteuses se font face, avec le dissipateur entre elles. Un troisième petit circuit les réunit.

<a id="carriers"></a>

### Cartes porteuses

<p><img src="../assets/renders/pcb-a-assembled.webp" width="100%" alt="PCB-A avec ses composants, sans les modules"></p>

**PCB-A, carte inférieure.** 312 x 111 mm, 469 composants. Emplacements pour les modules M0 et M1, connecteur de bord PCIe et switch, entrée 12 V, SFP+, USB-C.

<p><img src="../assets/renders/pcb-b-assembled.webp" width="100%" alt="PCB-B avec ses composants, sans les modules"></p>

**PCB-B, carte supérieure.** 245 x 98 mm, 190 composants. Emplacements pour les modules M2 et M3 et deux disques M.2. Elle est montée face vers le bas.

<a id="modules"></a>

### Modules

<p><img src="../assets/renders/module-mounting.webp" width="100%" alt="Deux modules au-dessus de PCB-A avec leur connecteur à pression, les entretoises et les vis"></p>

Chaque module est tenu par cinq vis M2.5 dans des entretoises filetées. Le connecteur entre le module et la porteuse est pressé, pas soudé : la porteuse n'a que des plages dorées, un module peut donc être remplacé.

<a id="bridge"></a>

### Pont

<p align="center">
  <a href="../assets/renders/bridge-a4.webp"><img src="../assets/renders/bridge-a4.webp" width="400" alt="Pont pour une carte avec huit connecteurs"></a>
  <a href="../assets/renders/bridge-a8.webp"><img src="../assets/renders/bridge-a8.webp" width="400" alt="Pont pour deux cartes avec seize connecteurs"></a>
</p>

Le pont remplace les câbles entre les circuits. Il s'enfiche sur des contacts dorés placés dans de petites encoches du bord supérieur. La version courte réunit les deux circuits d'une carte. La version haute réunit deux cartes et c'est une proposition, en attente de l'approbation d'Axera. [Comment fonctionne le pont](../bridges.md).

<a id="bare-boards"></a>

### Circuits nus

<p align="center">
  <a href="../assets/renders/pcb-a-bare-top.webp"><img src="../assets/renders/pcb-a-bare-top.webp" width="400" alt="Circuit nu PCB-A, face supérieure"></a>
  <a href="../assets/renders/pcb-a-bare-bottom.webp"><img src="../assets/renders/pcb-a-bare-bottom.webp" width="400" alt="Circuit nu PCB-A, face inférieure"></a>
  <a href="../assets/renders/pcb-b-bare-top.webp"><img src="../assets/renders/pcb-b-bare-top.webp" width="400" alt="Circuit nu PCB-B, face supérieure"></a>
  <a href="../assets/renders/pcb-b-bare-bottom.webp"><img src="../assets/renders/pcb-b-bare-bottom.webp" width="400" alt="Circuit nu PCB-B, face inférieure"></a>
</p>

Dessus et dessous de PCB-A, puis de PCB-B. Les ouvertures laissent la place aux puces mémoire sous les modules. Sélectionnez une image pour l'agrandir.

<a id="cooling"></a>

## Refroidissement

<p><img src="../assets/renders/flow-3d.webp" width="100%" alt="Animation de l'air : il entre par les ventilateurs, chauffe dans le dissipateur et sort par la grille de l'équerre"></p>

Deux ventilateurs de 40 mm poussent l'air dans un conduit étanche. Un [dissipateur](#heatsink) en cuivre touche les quatre modules à la fois, deux par-dessous et deux par-dessus. L'air sort du PC par la grille de l'équerre. L'animation montre un [calcul 3D de l'écoulement](../simulations/airflow.md) avec les capots masqués. La couleur indique la température de l'air.

<p><img src="../assets/renders/card-exploded.webp" width="100%" alt="Vue éclatée de la carte"></p>

De haut en bas : plaque arrière, PCB-B, dissipateur avec conduit et ventilateurs, PCB-A, plaque arrière. Le pont est sur le bord supérieur.

<p align="center">
  <a href="../assets/renders/card-bracket.webp"><img src="../assets/renders/card-bracket.webp" width="400" alt="Carte vue du côté de l'équerre"></a>
  <a href="../assets/renders/bracket-grille.webp"><img src="../assets/renders/bracket-grille.webp" width="400" alt="Équerre avec grille et ouvertures pour SFP+ et USB-C"></a>
  <a href="../assets/renders/card-fans.webp"><img src="../assets/renders/card-fans.webp" width="400" alt="Carte vue du côté des ventilateurs"></a>
  <a href="../assets/renders/heatsink-fins.webp"><img src="../assets/renders/heatsink-fins.webp" width="400" alt="Ailettes du dissipateur avec la plaque supérieure masquée"></a>
</p>

Les images proviennent des fichiers CAO du projet. Le logo imprimé est dessiné à titre d'illustration.

<a id="heatsink"></a>

## Dissipateur

<p><img src="../assets/renders/heatsink.webp" width="100%" alt="Le dissipateur seul : deux plaques de cuivre avec des caloducs plats, du cuivre surélevé pour les puces et la mémoire, des ailettes en aluminium entre les plaques"></p>

Les puces principales des modules n'ont pas de capot : le dissipateur touche le silicium nu, qui ne mesure que 12,8 x 10,0 mm. Il a donc du **cuivre surélevé** là où naît la chaleur : un bloc sur chaque puce principale et une barre pour deux puces de mémoire. Les **caloducs**, des tubes de cuivre fermés contenant un peu d'eau, transportent la chaleur le long de la carte. De fines ailettes en aluminium la cèdent à l'air.

<p><img src="../assets/renders/heatsink-parts.webp" width="100%" alt="Les pièces du dissipateur séparées"></p>

| Pièce | Qté | Taille en mm |
| :--- | ---: | ---: |
| Caloducs plats | 8 | 2,0 x 8,3 x 174 |
| Blocs de cuivre pour les puces principales | 4 | 24 x 24 x 1,0 |
| Barres de cuivre pour la mémoire | 8 | 12 x 40 x 1,0 |
| Ailettes en aluminium | 54 | épaisseur 0,2 |
| Dissipateur complet, 567 g | 1 | 176 x 80 x 19 |

- **Conçu pour un prix bas.** Il ne demande que des pièces courantes, une étape de soudure et un fraisage par face. De petits ateliers peuvent donc aussi le proposer.
- **Les caloducs restent bien en place.** Ils sont soudés sur toute leur longueur, entre les ailettes d'un côté et les barres et blocs de cuivre de l'autre. Dans le calcul, un choc de 50 g charge la soudure à 1,0 MPa au maximum. À 100 °C, elle tient 15,6 MPa. Un échantillon doit le confirmer.
- **Fichiers pour le fabricant :** [plan (PDF)](../../hardware/mechanical/toruscore_a4_heatsink_drawing.pdf) et [modèle 3D (STEP)](../../hardware/mechanical/toruscore_a4_heatsink.step).

> [!WARNING]
> **Ne le commandez pas encore, même comme échantillon.** La hauteur de la puce principale reste ouverte : Axera doit la confirmer, ou il faut mesurer un vrai module.

La [page du dissipateur](../heatsink.md) donne toutes les pièces, les tolérances, les températures et ce qu'il faut demander à un fabricant (en anglais).

<a id="simulations"></a>

## Simulations

| Essai | Valeur | Limite |
| :--- | ---: | ---: |
| Température des puces, 215 W, air à 35 °C | 77,8&nbsp;°C | 80&nbsp;°C |
| Air le plus chaud aux ventilateurs, kit silencieux avec 215 W / puissant avec 200 W | 35 / 45&nbsp;°C | - |
| Bruit des ventilateurs pendant qu'un modèle répond | 44&nbsp;dBA | 38&nbsp;dBA |
| Plus petit œil des 32 lignes rapides | 56,7&nbsp;mV<br>0,53&nbsp;UI | au moins 15&nbsp;mV<br>0,30&nbsp;UI |
| Perte de la pire ligne à 32 GT/s, une carte, nominal | 26,2&nbsp;dB | 28&nbsp;dB |
| La même ligne, matériau du circuit dans le pire cas | 29,0&nbsp;dB | 28&nbsp;dB |
| Plus grande chute de tension | 2,4% | 5% |
| Erreurs de règles du circuit (DRC et ERC) | 0 | 0 |
| Collisions entre pièces en 3D | 0 | 0 |

**Nominal** et **pire cas** décrivent le matériau du circuit. Nominal correspond à un lot typique du stratifié standard. Le pire cas correspond à un lot du même stratifié avec 20% de perte en plus. C'est une hypothèse du projet, pas une valeur mesurée ([sens exact](../simulations/signal-integrity.md#what-nominal-and-worst-case-mean)).

Aucune revue indépendante n'a encore été faite. Deux valeurs du tableau dépassent leur objectif. La première est le bruit : les petites puces nues, les SSD et le switch PCIe demandent plus d'air que prévu. La seconde est la perte : avec le matériau dans le pire cas, 4 des 16 lignes entre PCB-A et PCB-B perdent plus de 28 dB. Dans le modèle, leur œil reste ouvert. Dans l'anneau proposé de deux cartes, une ligne dépasse l'objectif aussi avec les valeurs nominales. À 10 Gb/s, tous les trajets de cuivre des deux ports SFP+ sont sous la limite de 8,2 dB dans le modèle, avec le stratifié standard. [Signaux rapides](../simulations/signal-integrity.md) explique les raisons et les options.

### Lignes rapides

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/eye-diagram-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/eye-diagram-dark.svg">
  <img src="../assets/charts/eye-diagram-light.svg" width="100%" alt="Diagrammes de l'œil de la ligne la plus faible sur un seul circuit et de la plus faible qui passe par le pont. Les deux yeux sont plus grands que l'œil de test rouge.">
</picture>
</p>

Les modules échangent leurs données sur 32 lignes, chacune à 32 GT/s. L'image montre les deux plus faibles dans le modèle. La zone vide au milieu est l'**œil** : là, le récepteur distingue un 1 d'un 0. Le losange rouge est le plus petit œil avec lequel un récepteur PCIe 5.0, une norme publique de même vitesse, doit encore fonctionner. Les 32 lignes ont toutes un œil plus grand. [Comment lire un diagramme de l'œil](../simulations/signal-integrity.md#eye-diagrams-of-the-32-lanes).

### Température et bruit

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/charts/operating-points-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/charts/operating-points-dark.svg">
  <img src="../assets/charts/operating-points-light.svg" width="100%" alt="Température des puces et de la mémoire et bruit des ventilateurs dans six conditions de fonctionnement">
</picture>
</p>

**Tous les essais, avec données et commandes :**

- [Température et bruit](../simulations/thermal.md)
- [Circulation de l'air dans le conduit](../simulations/airflow.md)
- [Signaux rapides](../simulations/signal-integrity.md)
- [Alimentation](../simulations/power-integrity.md)
- [Vérifications des circuits et de l'assemblage](../simulations/board-checks.md)

<a id="project-status"></a>

## État du projet

Le routage et l'assemblage 3D sont terminés. La fabrication est suspendue tant que ces points ne sont pas réglés :

- **Hauteur de la puce principale.** Les documents publics d'Axera donnent 2,00, 2,44 et 3,97 mm. Le dissipateur dépend de cette valeur.
- **Connecteur et vis du module.** Axera doit confirmer la référence, l'empreinte et la façon de fixer le module.
- **Liens à 32 GT/s.** Le pont ajoute des pertes. Le signal doit être vérifié avec les modèles électriques d'Axera et du fabricant des connecteurs, et l'anneau proposé à deux cartes demande un meilleur matériau ou des pistes plus courtes.
- **Sorties d'horloge du switch PCIe.** La fiche technique publique ne dit pas s'il faut des résistances vers la masse. Diodes doit répondre avant la fabrication, car la réponse peut changer les cartes.
- **Circulation de l'air et température.** Les marges sont faibles. Une mesure sur un échantillon est nécessaire.
- **Fabricant des circuits.** L'empilage, l'impédance et les contacts dorés demandent une confirmation et un coupon de test.
- **Firmware du contrôleur.** Il est écrit et réussit ses tests sur un PC et dans un émulateur, mais il n'a jamais tourné sur une carte. Ses limites de température viennent du modèle thermique et doivent être confirmées par des mesures.

La liste complète se trouve dans [docs/status.md](../status.md). Les questions pour Axera sont dans [docs/gate0_vendor_checklist.md](../gate0_vendor_checklist.md).

<a id="help-the-project"></a>

## Aider le projet

Ce projet est mené par une seule personne, sur son temps libre. Toute aide est utile, et **les revues indépendantes sont les bienvenues** : schémas, circuits imprimés, alimentation, signaux rapides, refroidissement, mécanique ou texte.

Si vous trouvez quelque chose à corriger, [ouvrez une issue](https://github.com/ALENOC/TorusCore/issues/new/choose) et choisissez le formulaire adapté. Les formulaires demandent l'endroit de l'erreur et une source, afin que chaque signalement puisse être vérifié rapidement :

| Formulaire | À utiliser pour |
| :--- | :--- |
| Erreur de conception (Design error) | Une faute dans les schémas, les circuits, la liste des composants ou la mécanique |
| Revue indépendante (Independent review) | Le résultat d'une revue, même quand tout est correct |
| Simulation ou calcul (Simulation or calculation) | Un nombre ou un modèle qui semble faux |
| Document ou traduction (Document or translation) | Un texte faux, peu clair ou mal traduit |
| Proposition (Proposal) | Une idée de modification |

[CONTRIBUTING.md](../../CONTRIBUTING.md) contient les quelques règles à suivre.

<a id="documents"></a>

## Documents

- [DESIGN_SPEC.md](../../DESIGN_SPEC.md) : spécification principale, décisions et constats
- [docs/simulations](../simulations/README.md) : tous les résultats de simulation
- [docs/bridges.md](../bridges.md) : cartes pont pour une et deux cartes
- [docs/toruscore_a4_spec.md](../toruscore_a4_spec.md) : fonctionnement de la carte, vitesse attendue
- [docs/heatsink.md](../heatsink.md) : dissipateur (pièces, plan, fabrication)
- [docs/thermal_cooling_design_a4.md](../thermal_cooling_design_a4.md) : conception du refroidissement
- [docs/bom_carrier_a4.md](../bom_carrier_a4.md) : liste des composants et coût
- [docs/mcu_pinout_a4.md](../mcu_pinout_a4.md) : broches du microcontrôleur et séquence d'allumage
- [docs/decisions_a4.md](../decisions_a4.md) : choix de conception et révisions
- [hardware](../../hardware/README.md) : projets KiCad 10, modèles 3D et CAO
- [firmware](../../firmware/README.md) : firmware du contrôleur, tests et outil de service
- [LICENSING.md](../../LICENSING.md) : les licences en détail

<details>
<summary><b>Composants principaux</b></summary>

| Fonction | Composant |
| :--- | :--- |
| Module d'IA | Axera A256S (AX8860P) |
| Switch PCIe | Diodes PI7C9X3G808GP |
| Contrôleur | STM32G030C8T6 |
| Horloges | LMK6H, 2x PI6CB33802, PI6CB33402 |
| Alimentation des modules | 4x TPS548B28, 5 V |
| Connecteurs du pont | TE 2327679-1 |
| Ventilateurs | 2x San Ace 40 9GA0412P3J01 |
| Circuits imprimés | 8 couches (pont 10), NP-175F, noir, ENIG |

</details>

<details>
<summary><b>Refaire les vérifications</b></summary>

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

Les circuits demandent KiCad 10. Les autres essais sont indiqués sur chaque page de simulation.

</details>

<a id="licensing"></a>

## Licences

TorusCore est du matériel libre. Vous pouvez l'utiliser, le modifier, le fabriquer et le vendre. Si vous partagez une version modifiée du matériel ou des documents, vous devez publier vos modifications sous la même licence.

| Contenu | Licence |
| :--- | :--- |
| Matériel | [CERN-OHL-S-2.0](../../LICENSES/CERN-OHL-S-2.0.txt) |
| Firmware | [MIT](../../firmware/LICENSE) |
| Logiciel | [Apache-2.0](../../software/LICENSE) |
| Documents, logo et images | [CC-BY-SA-4.0](../../LICENSES/CC-BY-SA-4.0.txt) |
| Modèle 3D du module Axera | [MIT](../../LICENSES/MIT.txt), copyright Axera |

[LICENSING.md](../../LICENSING.md) explique ce que vous pouvez faire, ce que vous devez faire et quels éléments viennent d'autres auteurs.

<a id="support-the-project"></a>

## Soutenir le projet

TorusCore n'existe aujourd'hui que sur le papier. La prochaine étape est le matériel réel : fabriquer les premiers circuits et acheter les quatre modules d'IA pour les tester. C'est la partie la plus chère du projet. Si vous voulez voir cette carte fonctionner, un don de n'importe quel montant aide à payer les circuits et les modules.

<p align="center">
  <a href="https://buymeacoffee.com/alenoc">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/buy-me-a-coffee-dark.svg">
      <img src="../assets/logo/buy-me-a-coffee-light.svg" width="280" alt="Offrez-moi un café">
    </picture>
  </a>
</p>

<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-narrow-dark.svg">
    <source media="(max-width: 600px)" srcset="../assets/logo/designed-in-italy-narrow-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo/designed-in-italy-wide-dark.svg">
    <img src="../assets/logo/designed-in-italy-wide-light.svg" width="100%" alt="Conçu en Italie">
  </picture>
</p>
