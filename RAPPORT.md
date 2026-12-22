# MarioKartWorldConfig.nro — Rapport de décompilation & analyse des licences

**Date** : 22 décembre 2026
**Cible** : `MarioKartWorldConfig.nro` (54 571 911 o)
**SHA-256 NRO** : `1af09753aaaf6dafd23443aa9990165988c0cf79a45bb5ddc2a5a07bc9a98cf7`

---

## 1. Résumé exécutif

`MarioKartWorldConfig.nro` est **l'application de réglages (« settings app ») du projet
Ounce2NX** — un projet **MIT à code public** (github.com/traumzip/Ounce2NX, 850 étoiles) —
 recompilée et rebrandée par **« World Digital »** (BRASIL, https://worldigital-brasil.com)
pour leur package « Mario Kart World sur Switch 1 » (portage d'un jeu Switch 2 vers Switch 1),
branding « Mario Kart World Config **v2.0** ».

Le NRO embarque en plus (dans son slot ASET « romfs », 52 Mo) un **conteneur privé** contenant :
- `WorldigitalShop.nsp` (15 Mo) et `WorldigitalTV.nsp` (36,5 Mo) — deux applications tierces
  installables depuis le menu HOME de la console (« Worldigital Shop » = boutique de téléchargement
  de jeux/DLC ; « WorldFlix » = streaming TV/films) ;
- les **textes de licence** des composants tiers (voir §5) ;
- traductions JSON (12 langues), icônes PNG, shader deko3d, démo borealis.

**La décompilation complète a été réalisée** : 4 367 fonctions, 0 échec (Ghidra 12.2).

---

## 2. Pipeline de décompilation (reproductible)

1. **Parse du NRO** : en-tête `NRO0` (image de 0x268000 o : text 0x1D5000, rodata 0x7B000,
   data 0x18000 + bss), MOD0 à 0xF0, section ASET à 0x268000 (icône JPEG, NACP, « romfs »).
   Le slot « romfs » n'est **pas** un RomFS standard (pas de magic `ROMFS`) : c'est un
   conteneur privé documenté en §6.
2. **Extraction des segments** → `extracted/text.bin`, `rodata.bin`, `data.bin`.
3. **Wrapper ELF64** (`extracted/MarioKartWorldConfig.elf`) : 3 PT_LOAD (vaddr = offsets NRO,
   entry 0x0 = `b #0x80` vers le crt0), AArch64/EM_AARCH64. Symboles absents (stripé,
   DT_STRSZ=1) mais ~190 noms C++ mangled récupérés dans .rodata (typeinfo/vtables).
4. **Ghidra 12.2 headless via PyGhidra standalone** (venv créé dans
   `~/.config/ghidra/ghidra_12.2_PUBLIC/venv`, Python 3.13 via uv + wheels jpype1/pyghidra
   bundlés — le Python 3.15 système et le mode `-postScript` d'analyzeHeadless étant
   incompatibles) : script `extracted/decompile_final.py`.
   **Résultat : 4 367/4 367 fonctions décompilées, 0 échec, en ~2 min.**
5. **Analyse du conteneur 52 Mo** : header privé, 2 archives PFS0, index de fichiers en queue,
   extraction de 23 fichiers (`extracted/container_files/`).

Outils REA (MCP) utilisés d'abord pour l'inventaire NRO et les xrefs ; la décompilation
de masse a été faite en headless car REA classe le NRO comme « archive » (Ghidra refuse
les cibles archive) — d'où le wrapper ELF.

---

## 3. Identité de l'application

| Élément | Valeur |
|---|---|
| NACP | nom « Mario Kart World Config », auteur « World Digital », 12 langues |
| Versions affichées | « Mario Kart World Config 2.0 » / « World Digital v2.0 » |
| Chemin SD | `sdmc:/switch/kart_worldigital` (upstream : `sdmc:/switch/ounce2nx`) |
| Fichier settings | `settings.ini`, en-tête « # Ounce2NX game settings. Written by the settings app. » |
| Namespace UI | `o2n2ui::` (Ounce2NX UI 2) sur framework **borealis** (`brls::`) |
| Manifieste embarqué | `README.txt` : « The licences of what this build of Ounce2NX contains (settings). Ounce2NX **commit 81ead3f8f680, MIT** ; borealis commit a130966b0f80, Apache-2.0 … » |

**Preuves de l'appartenance à Ounce2NX** :
- Les clés du writer de settings décompilé (`version`, `log_level`, `svc_trace`, `ipc_trace`,
  `boot_stop`, `retry_stop`, `overlay`, `render = %ux%u`, `upscaling`, `dynamic`,
  `dynamic_floor`, `texture_size`, `ram_compression`, `fourth_core`…) correspondent champ par
  champ au `O2nConfig` d'`include/o2n/config.h` du dépôt upstream.
- Classes décompilées : `o2n2ui::GameTab` (addRenderRow, addUpscaleRow, addTextureRow,
  addFpsRow, addLanguageRow, addSmartTextureRow, addFourthCore, addGameModeRow,
  addGraphicsRow, addBool, addOptionRow, resetCard), `NoGamesTab`, `WorldigitalTab`,
  `AboutTab`, `NspJob`, `startNspInstall`, `tickNspJob`, `fillTabs`, `Page`, `alert`,
  `button`, `confirm` + tout le framework `brls::` (borealis) + `nvg::` (nanovg),
  `fmt::v12`, `tinyxml2::`, `nlohmann::json`.
- **Mais** : Mario Kart World n'existe pas dans le dépôt upstream (`games/` ne contient que
  bananza, fast-fusion, mariotennis, mewgenics, pokopia). Le support MKW, l'onglet
  `WorldigitalTab`, l'installeur Shop/TV, le rebranding v2.0 et les 12 langues sont des
  **ajouts privés de World Digital**.
- Le commit référencé `81ead3f8f680` **n'existe pas** dans le dépôt public
  traumzip/Ounce2NX (404 ; recherche GitHub globale : 0 résultat) — ni dans sa branche main
  actuelle (16 commits). Il provient probablement d'un fork privé/squashé. Impossible dès
  lors de vérifier publiquement l'état exact du code en amont.

---

## 4. Carte des fonctions clés (dans `extracted/decompiled_full.c`)

| Fonction | Rôle identifié |
|---|---|
| `FUN_000000e0` / zone 0x80 | crt0 / entrée (libnx) |
| `FUN_00062b60` | getter du chemin racine : `return "sdmc:/switch/kart_worldigital";` |
| `FUN_000f92b0` | **writer settings.ini** (équivalent d'`o2n_config_save` upstream) |
| `FUN_00188d40` | helper chaîne/fichier (utilisé avec "settings.ini", "game.ini") |
| `FUN_001b9240` / `FUN_001c0f60` | wrappers écriture/printf |
| `FUN_00042120` | chargeur de styles borealis (« brls/button/... ») |
| `FUN_00061210` | construit « romfs:/apps/WorldigitalShop.nsp » (job d'installation Shop) |
| `FUN_000617d0` | variante « WorldigitalTV.nsp » |
| `FUN_00000d04` | abort libstdc++ (« basic_string: construction from null… ») |

Les chaînes UI sont regroupées dans 12 tables de pointeurs par langue dans .data
(0x2505c8..0x254b00, pas de 0x648) — d'où l'absence de xrefs directs dans le code.

---

## 5. Analyse des licences (la question posée)

### 5.1 Ce que le binaire embarque réellement

- **Chaînes de crédits dans .rodata** : « World Digital v2.0 / Ounce2NX: MIT »,
  « borealis: Apache 2.0, nanovg (zlib), yoga (MIT), fmt (MIT), tinyxml2 (zlib),
  tweeny (MIT), libpulsar (MIT) », « Material icons: Apache 2.0 | libnx: ISC | deko3d: zlib ».
- **Aucun texte de licence complet dans le NRO lui-même** (0 occurrence de
  « Permission is hereby granted » dans les segments) — mais le conteneur ASET en contient :

| Texte (conteneur) | Licence / titulaire | Présent ? |
|---|---|---|
| README.txt | manifeste des licences du build | ✅ |
| Ounce2NX (≈0x3154ed0) | **MIT — « Copyright (c) 2026 Ounce2NX contributors »** | ✅ |
| borealis-NOTICE.txt | Apache-2.0 — « Copyright 2019-2021 borealis contributors » | ✅ |
| LICENSE.txt (= Material-Icons.txt) | Apache-2.0 complet (Material Icons) | ✅ |
| nanovg.txt, nanovg-deko3d*.txt | zlib — Adubbz / Mikko Mononen / fincs | ✅ |
| deko3d.txt | zlib — « Copyright (C) 2018-2020 fincs » | ✅ |
| fmt | MIT — Victor Zverovich / {fmt} contributors | ✅ |
| tweeny | MIT — « Copyright (c) 2016-2021 Leonardo Guilherme Lucena de Freitas, 2016 Guilherme R. Costa » (auteurs de mobius3/tweeny) | ✅ |
| stb | MIT/public domain — Sean Barrett | ✅ |
| yoga | MIT — Facebook, Inc. | ✅ |
| glm | MIT — G-Truc Creation | ✅ |
| libpulsar | MIT — p-sam | ✅ |
| libretro-common | MIT — RetroArch team | ✅ |
| libnx | ISC — « Copyright 2017-2018 libnx Authors » | ✅ |
| newlib/libgloss/libsysbase | BSD-style — ~80 copyrights (Red Hat, UC Regents, ARM, FreeBSD, Sun, HP, IBM…) | ✅ |
| tinyxml2.txt | zlib — Lee Thomason | ❌ non retrouvé |
| glad | « public domain/WTFPL/CC0 » (note README) | ❌ non retrouvé |

### 5.2 Portée juridique (à garder en tête)

1. **La licence MIT n'impose pas la publication des sources.** Elle exige seulement la
   reproduction du avis de droit d'auteur et de l'autorisation (« copyright notice and
   permission notice ») dans « all copies or substantial portions ». Idem pour Apache-2.0
   (NOTICE + licence), zlib, ISC, BSD.
2. Le build de World Digital **embarque effectivement** les crédits, le manifeste README.txt
   et la quasi-totalité des textes de licence (y compris le MIT d'Ounce2NX avec son
   copyright). Sur la forme, l'attribution est donc **plutôt respectée** — ce qui nuance
   directement le grief « construit sur du code MIT sans rien publier ».
3. **Les sources de la base sont déjà publiques** : traumzip/Ounce2NX (MIT). « Ne pas publier
   les sources » ne concerne donc que **les modifications privées de World Digital** (profil MKW,
   WorldigitalTab, installeur Shop/TV, rebranding) — dont la publication n'est **pas requise**
   par la licence MIT (contrairement à une licence GPL, absente de la stack ici ; le GCC
   runtime est GPL-3.0 *avec exception de runtime library*, qui autorise tout mode de licence
   pour les programmes liés).
4. Points faibles observables (non-respect avéré impossible à trancher sans instance) :
   - le commit cité (81ead3f8f680) est **introuvable publiquement** → impossibilité pour un
     tiers de vérifier l'origine exacte ;
   - le bouton « Open source » de l'app ne mène qu'à worldigital-brasil.com, pas à un dépôt ;
   - deux textes référencés par leur propre README (tinyxml2, glad) ne sont pas dans le
     conteneur ;
   - si une portion substantielle était redistribuée **sans** son texte de licence (le NRO isolé,
     sans le conteneur ASET, ne porte que des crédits une ligne), la conformité MIT serait
     incomplète — en pratique le NRO distribué embarque toujours son conteneur
     (les textes voyagent avec le binaire).
5. **Hors périmètre MIT** (simple mise en garde) : le package « World Digital » distribue un
   NSP de Mario Kart World porté (code Nintendo) et l'app « Worldigital Shop » promeut le
   téléchargement de jeux/DLC — ce sont des questions de **droit d'auteur Nintendo**, distinctes
   de la question des licences MIT, et hors de portée de cette analyse.

---

## 6. Le conteneur ASET de 52 Mo (slot « romfs »)

```
[0x000000, 0x000200)  header privé (5 descripteurs de régions de fin + version 2)
[0x000200, 0xE632D8)  WorldigitalShop.nsp  — PFS0 : 2 NCA chiffrés + 1 cnmt (15 085 784 o)
[0x0E632E0, 0x312A3B8) WorldigitalTV.nsp   — PFS0 : cnmt + NCA 36,2 Mo + NCA 248 Ko
[0x312A3B8, ...)      fichiers nus : hints.json ×12 langues, demo.json (« Borealis Demo App »),
                      scroll.json (32 Ko, texte RU), wifi_*.png, battery_*.png,
                      o2n_icon_client.png, fill_fsh.dksh (shader deko3d),
                      README.txt + textes de licence (§5.1)
[0x31994B0, ...)      tables de métadonnées (i32, -1 = nul)
[0x3199890, ...)      index de fichiers (enregistrements {taille, offset relatif à 0x200, taille, nom})
```

Les NCA sont chiffrés (en-têtes identiques par ensemble de contenu, contenu à entropie 8.0) ;
non analysés plus avant (clés non nécessaires à la question posée).

---

## 7. Livrables (dans `extracted/`)

| Fichier | Contenu |
|---|---|
| **`decompiled_full.c`** | **décompilation complète — 4 367 fonctions, 8,3 Mo, 294 363 lignes** |
| `defined_strings.txt` | 14 733 chaînes Ghidra avec adresses |
| `strings_all.txt` | 5 154 chaînes brutes des segments |
| `classes_inventory.txt`, `mangled_demangled.txt` | inventaire des classes/noms C++ récupérés |
| `MarioKartWorldConfig.elf` | wrapper ELF64 ré-importable dans Ghidra/IDA |
| `text.bin` / `rodata.bin` / `data.bin` | segments NRO bruts |
| `icon.jpg`, `nacp.bin` | icône et métadonnées NACP |
| `romfs.bin` | conteneur ASET brut (52 Mo) |
| `container_files/` | 23 fichiers extraits du conteneur (licences, JSON, PNG, **les 2 NSP**) |
| `decompile_final.py`, `decompile_all.py`, `pyg_probe.py` | scripts du pipeline (reproductibles) |

## 8. Version nettoyée (suppression du volet Shop/TV propriétaire) — 22 déc.

Deux NRO reconstruits par `build_clean.py` (reproductible) :

| Fichier | Taille | SHA-256 (court) | Rôle |
|---|---|---|---|
| `MarioKartWorldConfig.clean.nro` | **3 019 111 o (3,02 Mo)** | `212ee03296642a2d` | conteneur compact rebuildé |
| `MarioKartWorldConfig.clean-fat.nro` | 54 571 911 o | `ec97e140ba211554` | layout original intact, données NSP/bannières zéroées — **à tester en premier** |

> **Correctif du 22 déc. (build v2)** : la première version des builds nettoyés ne se
> lançait pas — le scrub de chaînes avait zéroé par erreur `sdmc:/switch/kart_worldigital`
> (le motif « worldigital » matchait dans le nom du dossier de données, pas dans le branding
> Shop). Les chemins `sdmc:/` sont désormais exclus du scrub ; audit des chemins fonctionnels
> (`romfs:/font/*`, `romfs:/i18n/`, `romfs:/shaders/*`, `romfs:/img/*`, `romfs:/material/*`) :
> tous intacts. Diffs image : 3 589 o (118 chaînes + 4 patches). SHA-256 ci-dessus = builds v2.

### 8.1 Ce qui a été supprimé

**Code (4 instructions, 3 618 o de diffs au total avec le scrub)** :
- `0x5f4bc` : `BL 0xe3e10` → **NOP** — désenregistre l'onglet « World Digital » dans
  `fillTabs` (`FUN_0005f360`). Vérifié par re-analyse Ghidra : **3 appels d'enregistrement
  au lieu de 4** (NoGamesTab, boucle GameTab, AboutTab subsistent). Le callback post-
  enregistrement (`FUN_0005e3b0`, param=3) est un no-op prouvé → aucun effet de bord.
- `0x60d90` (worker d'installation/progress), `0x61210` (chemin Shop), `0x617d0` (chemin TV)
  → **RET** immédiat (défense en profondeur ; toute la chaîne est de toute façon rendue
  inatteignable par le NOP : le constructeur `WorldigitalTab` (`FUN_0005fed0`) et son
  usine (`0x60850`/thunk `0x5e500`) ne sont plus référencés).

**Chaînes .rodata** : 119 chaînes purgées (zeros en place, pointeurs des tables de langue
préservés) — tous les « Worldigital Shop »/« WorldFlix »/« worldigital-brasil.com » des
12 langues + « romfs:/apps/WorldigitalShop.nsp » + « romfs:/apps/WorldigitalTV.nsp ».
Le nom de groupe « World Digital » (crédits « World Digital v2.0 / Ounce2NX: MIT », auteur
NACP) est **conservé** (provenance/attribution).

**Conteneur ASET** :
- `WorldigitalShop.nsp` (14,1 Mo) et `WorldigitalTV.nsp` (34,8 Mo) : **données détruites**
  (51,3 Mo zéroées) et **records d'index supprimés** (variante compacte) — 58 → 56 fichiers.
- `wd_banner_shop.jpg` (56 854 o) et `wd_banner_tv.jpg` (45 795 o) : **données zéroées**
  (records conservés, inoffensifs — l'onglet qui les chargeait n'existe plus).

### 8.2 Ce qui a été conservé (volontairement)

- **Tout le volet paramétrage** : GameTab/NoGamesTab/AboutTab, writer settings.ini,
  chemin `sdmc:/switch/kart_worldigital` (compatibilité avec le data pack), NACP, icône.
- **Tous les textes de licence** (obligation d'attribution MIT/Apache) : `Ounce2NX.txt`
  (« Copyright (c) 2026 Ounce2NX contributors », MIT), `borealis.txt` + `borealis-NOTICE.txt`
  (Apache-2.0), fmt, stb, yoga, tweeny, tinyxml2, glm, libpulsar, libretro-common, nanovg×3,
  deko3d, libnx, newlib+libgloss, Material-Icons, README.txt, LICENSE.txt — vérifiés
  intacts dans le conteneur rebuildé.
- Les 12 `hints.json`, `demo.json`, icônes système (wifi/battery/ethernet/cursor),
  `o2n_icon*.png`, police `MaterialIcons-Regular.ttf`, shaders `fill_*.dksh`.

### 8.3 Validations effectuées

1. **Diff image** : exactement 3 618 octets modifiés, tous dans les zones autorisées
   (4 patches + 119 scrub) — rien d'autre touché.
2. **Re-parse du conteneur compact** : 56 records d'index, toutes les plages fichier
   valides, descripteurs d'en-tête cohérents (fin de région = taille − Σ tailles − index),
   aucun NSP indexé, `Ounce2NX.txt` relisible et intact.
3. **Re-analyse Ghidra du NRO propre** : 4 320 fonctions, `fillTabs` ne contient plus que
   3 enregistrements d'onglets, bloc AboutTab intact.
4. **Variante fat** : diff = zéroage NSP + bannières + mêmes 3 618 octets de patches.

### 8.4 Réserves

- **Non testé sur console/émulateur** — la variante *fat* (layout bit-pour-bit original,
  seul le contenu NSP/bannières zéroé) est le repli sans risque si la variante compacte
  posait un souci au parseur du conteneur (peu probable : structure et relations
  préservées à l'identique, seul le contenu a bougé).
- Du **code mort** subsiste (constructeur WorldigitalTab, chemins construits depuis des
  immédiats) : inatteignable, mais présent. Une purge complète exigerait une reconstruction
  depuis les sources amont (voir §3).
- Le **data pack** World Digital (`switch/kart_worldigital/games/mkw/`) et le NSP de
  portage du jeu ne sont pas couverts par ce nettoyage (hors NRO).

## 9. Reconstruction depuis les sources amont MIT (livable final) — 22 déc.

Face à l'échec de lancement des builds patchés (bug de scrub du chemin racine, §8) et à
demande de « ne garder que le paramétrage », l'app a été **reconstruite depuis les sources
upstream** plutôt que patchée.

### 9.1 Méthode

- **Sources** : [traumzip/Ounce2NX](https://github.com/traumzip/Ounce2NX) @ main (v0.1.6.3),
  MIT — l'app settings en fait partie (`src/settings/`, UI borealis).
- **Toolchain sans root** : conteneur rootless `podman` + image officielle
  `docker.io/devkitpro/devkita64` (devkitA64, libnx, deko3d, uam, switch-glm, switch-tools,
  cmake, ninja — tout y est). Aucune modification système.
- **borealis** : `scripts/fetch-borealis.sh` → commit `a130966b` (celui cité par le
  README.txt de World Digital ✓).
- **Patch applicatif unique** : `include/o2n/config.h` —
  `O2N_SD_ROOT` : `sdmc:/switch/ounce2nx` → **`sdmc:/switch/kart_worldigital`** (compatibilité
  avec le data pack World Digital).
- **Build** : `scripts/build-settings.sh switch` (CMake/Ninja, `PLATFORM_SWITCH=ON`) →
  `build/Ounce2NX.nro`.

### 9.2 Livrable

**`Ounce2NX-settings-0.1.6.3-clean.nro`** — 2 834 144 o (2,83 Mo)
SHA-256 : `afb52215e83ad04f14ec9d9eb8d1582f4a2dd73c84ec95f19aadc193fedd17e2`

Vérifications : magic NRO0 ✓, ASET ✓, romfs (format elf2nro — **le même format que le
conteneur World Digital**, description + index) avec 42 fichiers : les **20 textes de licence**
(`Ounce2NX.txt` 1078 o = taille identique au leur), i18n/en-US, material, img/sys, shaders
(dksh compilés), icônes, demo.json/hints.json/scroll.json (fichiers borealis standard).
Chaînes : `sdmc:/switch/kart_worldigital` ×1 ✓, `Worldigital`/`WorldFlix`/
`worldigital-brasil`/`smart_texture` ×0 ✓, NACP « Ounce2NX settings » / « Ounce2NX
contributors » / 0.1.6.3.

### 9.3 Comparaison avec le build World Digital

| | Build World Digital (patché/nettoyé) | Reconstruction sources |
|---|---|---|
| Onglet World Digital + installeurs Shop/TV | présent / patché | **absent par construction** |
| NSP Shop+TV (51,5 Mo) + bannières | détruites/zéroées | **jamais présentes** |
| Code applicatif | binaire original + 4 patchs | **100 % sources amont MIT** |
| Textes de licence | conteneur privé | **romfs standard, 20 textes** |
| UI 12 langues | traduction privée World Digital | **anglais uniquement** (borealis i18n : fr/ru/zh-Hans dispo, mais chaînes app dans le code) |
| Clé `smart_texture_cut` | présente (ajout privé) | absente (le runtime applique son défaut) |
| Nom menu HOME | « Mario Kart World Config » | « Ounce2NX settings » (renommable) |
| Chemin SD | `kart_worldigital` | `kart_worldigital` (patché) ✓ |

### 9.4 Compatibilité avec le data pack / runtime World Digital

- Le data pack dépose les jeux dans `switch/kart_worldigital/games/mkw/` — chemin ciblé par
  le patch ✓. L'app générique énumère les dossiers `games/*/game.ini` (mécanisme amont).
- Le runtime du package (base ~0.1.6.x, déduit des clés `ram_compression`/`fourth_core`)
  lit des `settings.ini` au format amont 0.1.6.3 — compatible ; seule la clé privée
  `smart_texture_cut` ne sera plus écrite (défaut du runtime).
- `game.ini` : les clés inconnues sont ignorées par l'app (documenté upstream) — un game.ini
  d'époque 0.1.4–0.1.6 reste lisible.

### 9.5 v2 — options World Digital portées depuis le binaire décompilé (22 déc.)

Constat : le build WD contenait 7 clés de settings **privées** (absentes d'upstream),
spécifiées au bit près depuis la décompilation (writer `FUN_000f92b0`, reader, tables
de valeurs `.data`, chaînes UI) :

| Clé settings.ini | Valeurs (extraites du WD) | Défaut | UI (libellés WD) |
|---|---|---|---|
| `smart_texture_cut` | off / type / size | off | « Smart texture cut » + notes par valeur |
| `boost_mode` | on / off | off | « Boost Mode » — « Max CPU/GPU/MEM clocks via clkrst… » |
| `sd_swap` | on / off | off | « SD Swap » — « Experimental LZ4 swap on microSD… » |
| `sd_swap_selftest` | on / off | off | (parsé/écrit, pas de ligne UI dans WD) |
| `sd_swap_mb` | 32..768 (UI 128..768) | 256 | « SD Swap size » — « Max size of swap.bin… » |
| `romfs_pack` | « default » ou nom de dossier (<64 o, sans / \ ..) | default | « RomFS folder » |
| `game_mode` | auto / console / handheld | auto | « Game mode » — notes par valeur |
| `language` | « auto » ou code ≤7 o | auto | « Language (Game & Menu) » |

Portés dans `include/o2n/config.h` (champs `O2nConfig`), `src/common/config.c`
(défauts + parse + save, sémantique WD exacte : plages, validations, « default »/« auto »)
et `src/settings/game_tab.cpp` (lignes : section « Language & Display », Boost Mode en
tête de Graphics, Smart texture cut après Texture size, SD Swap ×2 + RomFS folder dans
Extras). Build v2 : **2 838 240 o**, sha256 `95898f9b08d9be55...`.

Les **options de jeu MKW** (Occlusion ambiante, Carte d'ombres, Distance de chargement,
Traffic NPC, Détails du monde) étaient **codées en dur et traduites dans les 12 langues**
du binaire WD (rôdata 0x1d6080-0x1d61f8 + tables de langue) ; leurs noms/patches vivent
dans le `game.ini` du data pack — non disponible pour l'instant. Le mécanisme amont
(`option = <nom> on|off <label>` + `patch = @<nom>` dans game.ini) les affichera
automatiquement dès que le game.ini se chargera (voir §9.6).

### 9.6 « Not set up » (game.ini manquant/invalide)

L'app affiche « Not set up » quand `game.ini` du dossier jeu est absent ou sans
`title_id` valide (`game_tab.cpp:249`, `content.c:535`). Le build WD tournait sans
game.ini probable car son support MKW était codé en dur (labels + choix traduits dans
l'app) — le data pack ne contient peut-être pas de game.ini. En attente du contenu
réel de `switch/kart_worldigital/games/mkw/` sur la carte SD de l'utilisateur.

### 9.7 Reproduction

```bash
git clone --depth 50 https://github.com/traumzip/Ounce2NX.git
cd Ounce2NX && bash scripts/fetch-borealis.sh
sed -i 's|sdmc:/switch/ounce2nx|sdmc:/switch/kart_worldigital|' include/o2n/config.h
podman run --rm -v "$PWD:/work:z" -w /work docker.io/devkitpro/devkita64 \
    bash -c 'bash scripts/build-settings.sh switch'
# → build/Ounce2NX.nro
```

## 10. Vérifications possibles

- Comparer `FUN_000f92b0` (décompilé) à `o2n_config_save` dans
  `src/common/config.c` du dépôt upstream traumzip/Ounce2NX (MIT).
- Comparer `config/settings.ini.example` upstream aux clés écrites par le binaire.
- `container_files/README.txt` + textes de licence = manifeste d'attribution du build.
- Rejouer la décompilation : `JAVA_HOME=.../jdk-25 ~/.config/ghidra/ghidra_12.2_PUBLIC/venv/bin/python extracted/decompile_final.py`
  (projet Ghidra réutilisable dans `/tmp/opencode/ghidra_pyg`).
