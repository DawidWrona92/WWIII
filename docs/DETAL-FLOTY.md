# Etap 4 · jakość modeli w zbliżeniu i w grze

[Plan grafiki](PLAN-GRAFIKI.md) · [Audyt 27 modeli](FLOTA-ETAP-4.md)

Punktem odniesienia jest sześć kadrów WARNO przekazanych przez Dawida. Poniżej są wyłącznie rendery WWIII z Godota 4.6.3, stan modeli z `654ccb7`. Kierunki widoku są zbliżone. Różne projekcje, tła i oświetlenie wykluczają porównanie jasności piksel po pikselu. Kadry pokazują oczekiwany poziom wykończenia. Historyczny wygląd wariantów wymaga źródeł z epoki.

## 01 · BMD-1

![WWIII, model 01 z dwóch stron i od góry](baselines/graphics/flota-01.webp)

| Ujęcie | Co widać w WARNO | Co zmienić w WWIII |
|---|---|---|
| Skos z przodu | Światło rozdziela krawędzie, wnęki i zabrudzony dół. Koła są ciemne, ale zachowują szczegóły. | Białe koła przyciągają wzrok mocniej niż cała bryła. Sprawdzić przypisanie materiałów i kolorów wierzchołków. Rozdzielić matową gumę, metal i cień. |
| Z góry | Duże powierzchnie mają wyraźne podziały, lokalne cienie i drobny relief. | Zieleń zlewa się w płaskie pola. Zaznaczyć styki paneli, grubość krawędzi i zagłębienia. Sprawdzić, które pozostają widoczne w RTS. |
| Drugi bok | Kontrast przecieranych oznaczeń, kurzu i ciemnego podwozia nadaje skalę. | Dodać własne oznaczenia WWIII, różnice połysku i miejscowy osad. Przy oddaleniu cienkie wzory powinny łagodnie zanikać. |

**Pierwsza sesja** obejmuje wyłącznie kolor i cieniowanie kół. Baza ma 216 powierzchni i 13 344 trójkąty po zliczeniu instancji. Sprawdzić poprawę na obu bokach bez dokładania powierzchni i porównać drugi wariant 02.

## 08 · UAZ

![WWIII, model 08 po skosie, od przodu i od tyłu](baselines/graphics/flota-08.webp)

| Ujęcie | Co widać w WARNO | Co zmienić w WWIII |
|---|---|---|
| Skos | Miękki obrys płótna, zaokrąglone błotniki, nachylona rama, wyraźne drzwi i szczeliny. | Dach przypomina płytę, boki tworzą prostokąt. Wymodelować łuk płótna, przejście maski w błotniki, wnęki kół i osobne drzwi. Zweryfikować proporcje w jednolitym szarym materiale. |
| Przód | Przez dzieloną szybę widać siedzenia i kierownicę. Wycieraczki, obręcze lamp, kierunkowskazy i kratka czytelnie różnicują przód. | Turkusowa powierzchnia zasłania kabinę. Wykonać otwór, pochylić ramę, dodać wnętrze i dopiero potem ocenić szkło. Zmniejszyć jaskrawość lamp w dzień. |
| Tył | Małe okno w płótnie, napięte pasy, fałdy, zapasowe koło, chlapacze i zespolone lampy. | Szeroki pas szyby i płaski tył zmieniają sylwetkę. Rozrysować tylny płat z oknem i mocowaniami. Dodać zapas, podział klapy i akcenty świateł. |

**Pierwsza sesja** obejmuje obrys maski, błotników, ramy przedniej i dachu. Baza ma 23 powierzchnie i 3272 trójkąty. Sprawdzić profil i tył również na 09 i 11, zanim zmieni się wspólna receptura Kuźni. Miękki dach dotyczy wskazanego celu wizualnego 08. Dla pozostałych wariantów sprawdzić pokrycie osobno.

## Dodatkowe kategorie dla każdego wiersza floty

| Kod | Kategoria | Jak ocenić w jednej sesji |
|---|---|---|
| D01 | Obrys i zaokrąglenia | Obejrzeć szary model z boku, po skosie i z góry. Usunąć przypadkowe ostre naroża, zachować załamania charakterystyczne dla wariantu. |
| D02 | Podziały i głębokość | Sprawdzić szczeliny, grubość blach, zagłębienia i cień w stykach paneli przy bocznym świetle. |
| D03 | Koła i kontakt z gruntem | Sprawdzić obręcze, gumę, bieżnik, pasy gąsienic lub płozy. Wykluczyć białe dyski, lewitowanie i przenikanie na postoju oraz w ruchu. |
| D04 | Lampy i odblaski | Oddzielić klosz, otoczkę i barwę świateł. Obejrzeć przód i tył w słońcu i cieniu bez wypalonych plam. |
| D05 | Osprzęt zewnętrzny | Sprawdzić lustra, wycieraczki, uchwyty, zawiasy, stopnie i zapas tam, gdzie występują. Zachować z daleka tylko detale zmieniające obrys. |
| D06 | Tkanina i mocowania | Obejrzeć napięcie materiału, szwy, zagięcia przy narożach, pasy i tylne okno. Dla sztywnej zabudowy bez tkaniny wpisać „—”. |
| D07 | Szkło i głębia wnętrza | Sprawdzić uszczelki, słupki, krawędzie zabrudzeń, odbicia i widok przez dwie szyby. Potwierdzić czytelność wnętrza z obu stron. |
| D08 | Faktura i połysk | Obrócić światło. Odróżnić lakier, metal, gumę i płótno po odbiciu i mikrostrukturze przy zbliżonym kolorze. Sprawdzić skalę faktury. |
| D09 | Oznaczenia i typografia | Zaprojektować własne numery, tablice i symbole WWIII. Sprawdzić orientację na obu bokach, zużycie i brak migotania przy oddalaniu. |
| D10 | Zużycie zależne od miejsca | Rozdzielić pył u dołu, zacieki, przetarcia krawędzi i czystsze pola. Sprawdzić, czy wzór nie powtarza się na całej bryle. |
| D11 | Cień i osadzenie detalu | Obejrzeć styki, wnęki i spód w świetle bezpośrednim oraz w cieniu. Unikać czarnych obwódek i podwójnego przyciemnienia. |
| D12 | Czytelność w ruchu i RTS | Porównać zbliżenie, typowy widok gry i ciągłe oddalenie. Sprawdzić przeskoki LOD, znikanie wnętrza, migotanie i koszt grupy na dwóch ustawieniach. |

## Jak utrzymać koszt

W 27 pełnych GLB sprawdzono pola `images`, `materials[].alphaMode` i `meshes[].primitives[].attributes.TEXCOORD_0`. Wszystkie mają zero obrazów, wyłącznie materiały OPAQUE i brak pierwszego zestawu UV. Modele 01 i 08 mają po 11 materiałów. Wynik dotyczy plików wejściowych. Godot może nadal nakładać własne tekstury, jak na 14.

Najpierw poprawić obrys i reakcję istniejących materiałów na światło. Geometrię przeznaczyć na części ruchome, otwory i elementy zmieniające sylwetkę. Drobne ślady i relief sprawdzić na wspólnej masce lub atlasie. Przed wypiekiem wybrać rzut lokalny albo przygotować UV. Porównać liczbę powierzchni, wywołań rysowania, pamięć i czas klatki z bazą. Koszt GPU pozostaje otwarty.
