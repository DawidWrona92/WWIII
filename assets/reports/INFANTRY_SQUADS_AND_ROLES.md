# Alpenfront 1985 — Składy drużyn piechoty, role, umiejętności i warianty wizualne

**Zakres:** wszystkie **23 karty piechoty i zespołów wsparcia** (12 USA + 11 ZSRR/WDW = **89 indywidualnych żołnierzy**).  
**Manifest silnika:** [`assets/squad-compositions.json`](file:///home/antigravity/DawidWrona92/WWIII/assets/squad-compositions.json)  
**Modele 3D:** 23 bazowe archetypy (`assets/out/characters/*.glb`) + **13 nowych modeli ról i wariantów wizualnych** (`assets/out/characters/variants/*.glb`) = **36 unikalnych modeli żołnierzy**, eliminujących efekt „ataku klonów”.  
*(Animacje piechoty pozostają celowo nienaruszone — czekają na nadchodzący moduł animacji piechoty w Kuźni).*

---

## 1. Nowe role i detale anty-klonowe (13 nowych modeli 3D)

### USA — 101st Airborne Division (7 nowych wariantów)
| Model | Rola | Kluczowe cechy wizualne i wyposażenie |
|---|---|---|
| `us_sl` | Dowódca drużyny (SL) | Czapka patrolowa M81, **okulary przeciwsłoneczne aviator**, **lornetka** na piersi, **radiostacja PRC-77 z anteną**, M16A1 |
| `us_rifle_v2` | Strzelec (wariant B) | Hełm PASGT z **goglami przeciwpyłowymi SWDG**, zarost, M16A1 |
| `us_rifle_v3` | Strzelec weteran (wariant C) | **Kapelusz boonie M81**, **okulary przeciwsłoneczne**, lekkie oporządzenie ALICE (bez kamizelki PASGT), M16A1 |
| `us_grenadier` | Grenadier M203 | Hełm PASGT z goglami, **pas amunicyjny 40 mm przez pierś**, M16A1 + granatnik M203 |
| `us_mg_asst` | Amunicyjny M60 | Hełm PASGT, **skrzyżowane mosiężne taśmy 7.62 mm na piersi**, metalowa skrzynka amunicyjna na plecach, M16A1 |
| `us_mortar_loader` | Ładowaczy broni wsparcia / moździerza | Hełm PASGT z goglami, **zasobnik z granatami/tubami na plecach**, M16A1 |
| `us_spotter` | Obserwator (Spotter / Zwiad) | **Kapelusz boonie M81**, **buty sportowe (adidasy zwiadu)**, **lornetka**, kamuflaż twarzy, M16A1 |

### ZSRR — WDW Desantniki (6 nowych wariantów)
| Model | Rola | Kluczowe cechy wizualne i wyposażenie |
|---|---|---|
| `vdv_sl` | Dowódca drużyny WDW | **Błękitny beret WDW z gwiazdą**, **lornetka**, **radiostacja R-107 z anteną**, Afghanka, AKS-74 |
| `vdv_rifle_v2` | Desantnik (weteran z Afganistanu) | **Afgańska panamka**, **okulary przeciwsłoneczne**, **kultowe niebiesko-białe adidasy „Moskwa”**, lekki ekwipunek, AKS-74 |
| `vdv_rifle_v3` | Desantnik KZS | Kombinezon maskujący KZS Bieriezka, **adidasy „Moskwa”**, hełm SSh-68 z goglami, AKS-74 |
| `vdv_mg_asst` | Amunicyjny PKM / Szturmowiec | Hełm SSh-68, **skrzyżowane mosiężne taśmy 7.62×54R na piersi**, skrzynka PKM na plecach, AKS-74 |
| `vdv_at_loader` | Ładowaczy PPK Fagot / moździerza | **Czapka polowa kepi Afghanka**, **zapasowa tuba PPK 9K111 Fagot na plecach**, AKS-74 |
| `vdv_spotter` | Obserwator Razwiedki / Snajpera | KZS Bieriezka, **błękitny beret WDW**, **adidasy „Moskwa”**, **lornetka**, kamuflaż twarzy, AKS-74 |

---

## 2. Składy wszystkich 23 drużyn i powiązane umiejętności taktyczne

### Frakcja USA (12 drużyn — 50 żołnierzy)
| Karta | Stan | Skład ról (modele) | Umiejętności taktyczne oddziału |
|---|---:|---|---|
| `us_rifle` | 9 | 1× `us_sl` (SL), 1× `us_grenadier` + 1× `us_assault` (2× M203), 2× `us_rifle`, 2× `us_rifle_v2`, 2× `us_rifle_v3` | Salwa granatników M203 40 mm (HE/dym), zasłona dymna, ogień skupiony, przejmowanie sektorów |
| `us_scout` | 4 | 1× `us_sl`, 1× `us_spotter`, 1× `us_scout`, 1× `us_rifle_v3` | Daleki zwiad optyczny (lornetka), oznaczanie celów artylerii, skryty marsz, zasłona dymna |
| `us_assault` | 8 | 1× `us_sl`, 1× `us_assault_mg` (M60), 1× `us_mg_asst`, 1× `us_grenadier`, 1× `us_assault`, 1× `us_rifle_v2`, 1× `us_rifle_v3`, 1× `us_rifle` | **Ogień zaporowy M60**, salwa granatników M203, szturm bliski, zasłona dymna |
| `us_mg` | 3 | 1× `us_mg` (M60), 1× `us_mg_asst`, 1× `us_sl` | **Ogień zaporowy M60**, rozstawienie dwójnogu, przygwożdżenie piechoty, wymiana lufy |
| `us_sniper` | 2 | 1× `us_sniper` (M21), 1× `us_spotter` | Strzał precyzyjny, daleki zwiad optyczny, maskowanie terenowe |
| `us_dragon` | 3 | 1× `us_dragon` (M47), 1× `us_at_loader`, 1× `us_rifle_v2` | Ogień ppanc. M47 Dragon, zasadzka ppanc., przeładowanie PPK |
| `us_tow` | 3 | 1× `us_tow` (BGM-71), 1× `us_at_loader`, 1× `us_sl` | Ogień ppanc. TOW, rozstawienie trójnogu, dalekie zwalczanie pancerza |
| `us_aa` | 2 | 1× `us_aa` (Stinger), 1× `us_spotter` | Obrona plot. FIM-92A Stinger, wczesne ostrzeganie lotnicze |
| `us_mortar` | 4 | 1× `us_mortar` (M224 60 mm), 1× `us_mortar_loader`, 1× `us_rifle_v2`, 1× `us_sl` | Ogień pośredni 60 mm, salwa dymna moździerza, rozstawienie stanowiska |
| `us_engineer` | 5 | 1× `us_sl`, 2× `us_engineer`, 1× `us_rifle_v2`, 1× `us_rifle_v3` | Naprawa polowa pojazdów, rozminowanie i torowanie, ładunki wyburzeniowe, budowa umocnień |
| `us_medic` | 3 | 1× `us_medic`, 1× `us_medic_v2`, 1× `us_rifle_v2` | Opatrywanie polowe, ewakuacja rannych, zasłona dymna |
| `us_cmd` | 4 | 1× `us_cmd`, 1× `us_sl` (RTO), 1× `us_rifle_v2`, 1× `us_rifle_v3` | Aura dowodzenia C2, wezwanie wsparcia artylerii, wezwanie zrzutu zaopatrzenia |

### Frakcja ZSRR / WDW (11 drużyn — 45 żołnierzy)
| Karta | Stan | Skład ról (modele) | Umiejętności taktyczne oddziału |
|---|---:|---|---|
| `vdv_rifle` | 6 | 1× `vdv_sl` (SL), 1× `vdv_rpk` (RPKS-74), 2× `vdv_rifle`, 1× `vdv_rifle_v2`, 1× `vdv_rifle_v3` | **Ogień zaporowy RPK-74**, zasłona dymna, desant szturmowy, przejmowanie sektorów |
| `vdv_scout` | 4 | 1× `vdv_sl`, 1× `vdv_spotter`, 1× `vdv_scout`, 1× `vdv_assault_v2` | Daleki zwiad optyczny (lornetka), oznaczanie celów artylerii, skryty marsz, zasłona dymna |
| `vdv_assault` | 7 | 1× `vdv_sl`, 1× `vdv_assault` + 1× `vdv_rpk` (2× RPK-74), 1× `vdv_assault_v2`, 1× `vdv_rifle_v3`, 1× `vdv_rifle_v2`, 1× `vdv_rifle` | **Ogień zaporowy RPK-74**, szturm bliski, desant szturmowy, zasłona dymna |
| `vdv_mg` | 3 | 1× `vdv_mg` (PKM), 1× `vdv_mg_asst`, 1× `vdv_sl` | **Ogień zaporowy PKM**, rozstawienie dwójnogu, przygwożdżenie piechoty |
| `vdv_sniper` | 2 | 1× `vdv_sniper` (SWD), 1× `vdv_spotter` | Strzał precyzyjny SWD, daleki zwiad optyczny, maskowanie terenowe |
| `vdv_fagot` | 3 | 1× `vdv_fagot` (9K111), 1× `vdv_at_loader`, 1× `vdv_sl` | Ogień ppanc. Fagot, rozstawienie trójnogu, dalekie zwalczanie pancerza |
| `vdv_aa` | 2 | 1× `vdv_aa` (Strieła-3), 1× `vdv_spotter` | Obrona plot. 9K34 Strieła-3, wczesne ostrzeganie lotnicze |
| `vdv_mortar` | 4 | 1× `vdv_mortar` (2B14 82 mm), 1× `vdv_mortar_loader`, 1× `vdv_rifle_v2`, 1× `vdv_sl` | Ogień pośredni 82 mm, salwa dymna moździerza, rozstawienie stanowiska |
| `vdv_engineer` | 5 | 1× `vdv_sl`, 2× `vdv_engineer`, 1× `vdv_rifle_v2`, 1× `vdv_rifle_v3` | Naprawa polowa pojazdów, rozminowanie i torowanie, ładunki wyburzeniowe, budowa umocnień |
| `vdv_medic` | 3 | 1× `vdv_medic`, 1× `vdv_medic_v2`, 1× `vdv_rifle_v2` | Opatrywanie polowe, ewakuacja rannych, zasłona dymna |
| `vdv_cmd` | 4 | 1× `vdv_cmd`, 1× `vdv_sl` (RTO), 1× `vdv_rifle_v3`, 1× `vdv_rifle_v2` | Aura dowodzenia C2, wezwanie wsparcia artylerii, wezwanie zrzutu zaopatrzenia |
