# Kuźnia Ruchu

Pilnuje, żeby człowiek w grze ruszał się jak człowiek. Każdy ruch, także przyszłej jednostki, przechodzi tę samą drogę: wzór, dopasowanie, kontrola, pamięć miar.

Kontrola anatomii mówi tylko, czy poza jest **możliwa**. Czy jest **naturalna**, mówi dopiero porównanie ze zdjęciem prawdziwego człowieka.

## Jedno polecenie

`GODOT=... godot/tools/sprawdz_ruch.sh` sprawdza ruchy żołnierza na modelu US i VDV, klipy wszystkich postaci i obsługi dział. Kończy się błędem, gdy cokolwiek jest źle albo gorzej niż ostatnio.

## Nowy ruch krok po kroku

1. **Zdjęcie.** Cała sylwetka, najlepiej z bronią widoczną w całości. Zdjęcie zostaje poza repo (prawa autorskie), do repo trafiają tylko punkty.
2. **Punkty.** `python godot/tools/photo_grid.py zdjecie.jpg siatka.png` nakłada siatkę. Współrzędne stawów wpisuje się do `godot/wzory/<nazwa>.json`; za przykład służy `kucki.json`. „Lewa" to zawsze lewa strona człowieka, nie zdjęcia.
   - `touch`: co się styka, np. przedramię z udem
   - `front`: co zasłania co; bez tego karabin potrafi trafić za nogę
   - `free`: które pola pozy wolno zmieniać, `prior`: do czego mają ciążyć, gdy zdjęcie tego nie rozstrzyga
3. **Dopasowanie.** `godot --headless --path . --fixed-fps 30 -s godot/tests/pose_fit.gd -- wzor=<nazwa> s=45`. Program sam szuka pozy z kilku punktów startu, porównuje ją ze zdjęciem i poprawia, a błędy anatomii liczy jako koszt. Wynik zapisuje do `PhotoPoses.gd`.
4. **Ruch.** Poza z `PhotoPoses.POSES` staje się głównym kluczem ruchu w `SoldierActs.gd` albo `IdleActs.gd`.
5. **Karta** w `ActCards.gd`: jak robi to człowiek, co trzyma, na czym się opiera, z którego zdjęcia pochodzi. Wyjątek od reguły wymaga podanego powodu. Bez karty gra ostrzega przy starcie, a audyt nie przechodzi.
6. **Obejrzenie.** `pose_sheet.gd -- act=<ruch> model=us_rifle out=arkusz.png photo=zdjecie.jpg` rysuje obok siebie zdjęcie, zdjęcie z naszym szkieletem i żołnierza widzianego z tej samej kamery. Ten krok jest obowiązkowy: liczby nie zastąpią oka.
7. **Zapis miar.** `pose_audit.gd -- model=us_rifle zapisz`, potem to samo dla `vdv_rifle`. Od tej chwili ruch nie może się pogorszyć niezauważenie.

## Samonaprawa bez zdjęcia

`pose_fit.gd -- popraw=<ruch> at=<sekunda> free=gun,aim,top,er s=12` drukuje najbliższą pozę bez błędów. Usuwa niemożliwe ustawienia, ale nie robi pozy naturalną.

## Co jest sprawdzane

- stawy: nadgarstek i przedramię, bark, szyja, kolano, kostka (`Anatomy.gd`)
- chwyt broni i rzeczy, mapa zwrócona do oczu, karabin stojący na ziemi, a nie wiszący
- ręce i broń poza ciałem, ciało nad ziemią
- równowaga, skoki, poza lustrzana jak u manekina
- zgodność ze zdjęciem, styki i kolejność zasłaniania
- pogorszenie względem `godot/wzory/miary_*.json`

W samej grze `SoldierPose` i `CrewPose` ograniczają nadgarstek i odsuwają łokieć od tułowia, więc także przejścia między ruchami nie wykręcają rąk.

## Stan

- 99 ruchów żołnierza bez błędów na obu modelach, obsługi trzech dział i klipy 23 modeli także.
- Ze zdjęcia pochodzą **3** ruchy: `map`, `smoke_low`, `squat_watch`. Pozostałe 96 audyt wypisuje jako „BEZ WZORU ZE ZDJĘCIA": są możliwe, ale nikt nie potwierdził, że wyglądają naturalnie.
- Klipy wypalone w modelach mają luźniejszą granicę nadgarstka i barku (17° zamiast 7–11°). Najgorzej wypadają `us_sniper` i `us_dragon`; poprawa wymaga nowego wypieku.
- Celowniczych TOW, Fagota i moździerzy pilnuje na razie tylko `soldier_life_test`, bez pełnej anatomii.

## Których zdjęć brakuje najbardziej

Jedno zdjęcie często obsłuży kilka ruchów.

| Zdjęcie | Ruchy |
|---|---|
| stoi luźno z karabinem w obu rękach | `scan`, `watch`, `wait`, `talk_armed`, `listen_armed` |
| stoi i rozmawia, karabin na plecach | `talk`, `listen`, `slung_stand`, `stretch` |
| stoi i pali | `smoke` |
| siedzi na ziemi z karabinem | `sit_rest`, `eat`, `doze` |
| klęczy na jednym kolanie | `rest_knee`, `drink`, `boot`, `binoculars` |
| siedzi na ławce ciężarówki | `bench:*` |
| siedzi albo klęczy za murkiem | `cover_sit`, `cover_peek`, `lean_*` |
| medyk przy rannym | `tend`, `drag` |
