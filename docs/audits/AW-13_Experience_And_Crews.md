# AW-13 — doświadczenie, uzupełnienia i załogi ALPENFRONT: 1985

Data: 2026-12-06. Baza `fefdb01` (poprawki po AW-12, zweryfikowane na `main`). Status: opcjonalny moduł domenowy w `VersionedStore`; brak mnożników bojowych, brak produkcji ludzi i brak zmian balansu. Zachowano wszystkie 50 kart USA/ZSRR, ceny, przydziały, kwalifikacje, tożsamości i ekonomię.

## Model doświadczenia i progów

`ExperienceDomain` współdzieli ten sam `VersionedStore` co personel AW-03, transport AW-10 i medycyna AW-12. Każda istniejąca osoba ma rekord `exp:<id> { tier, awards, revision }` zsynchronizowany atomowo z `person:<id>.xp`.

- **Identyczne progi dla obu stron (brak ukrytych premii frakcyjnych):** `green` (0 XP), `trained` (100 XP), `veteran` (300 XP), `elite` (600 XP), limit `maxXp = 1000`, maksymalny pojedynczy przydział `maxAward = 100`. Są to abstrakcyjne progi domenowe, nie skalibrowane mnożniki celności czy morale.
- **Źródła XP:** `award` wymaga potwierdzenia zaufanego hosta (`confirmed: true`, `personId`, `revision`, `personRevision`, `event: 'award'`), jawnego źródła z `{action, objective, survival, support}`, przypisania do aktywnej jednostki umieszczonej na mapie (`phase !== 'unplaced'`) oraz nieprzekroczenia limitu `maxXp` (`AT_MAX_XP`).
- **Blokada starej ścieżki:** przy włączonym AW-13 bezpośrednie, niepotwierdzone `personEvent(..., 'xp')` jest blokowane (`USE_EXPERIENCE_EVENT`).
- **Utrata doświadczenia wraz ze stratą człowieka:** śmierć żołnierza trwale zatrzymuje jego `xp`/`tier` w rejestrze strat (`casualties[side].deadXp`); uzupełnienie stanowiska rezerwistą `green` obniża średnie doświadczenie (`meanXp`/`tier`) jednostki. Brak transferu XP po śmierci.
- **Zachowanie weteranów przez cykl medyczny AW-12:** ranny weteran po stabilizacji, ewakuacji, leczeniu bazowym i powrocie do `available` zachowuje dokładne `personId`, `xp`, `tier` i `awards`, podnosząc projekcję doświadczenia jednostki po ponownym przydziale.

## Kwalifikacje, rezerwy specjalistyczne i transfery załóg

- **Skończone rezerwy per kwalifikacja:** `experienceView().reserves` raportuje liczbę dostępnych rezerwistów w podziale na kwalifikację (`byQualification`) i poziom (`byTier`). Wyczerpanie np. puli pilotów (`air:Pilot`) blokuje obsadzenie wakatów mimo nadmiaru RP i innych rezerwistów.
- **Współlokacja transferów polowych:** przy włączonym AW-13 `personEvent(..., 'transfer')` wymaga, aby jednostka źródłowa i docelowa były w fazie `stationary` w dokładnie tym samym `site` (`NOT_COLOCATED`), eliminując teleportację doświadczonych załóg między pojazdami na mapie.
- **Projekcja obsady i braków:** `experienceView().units` zwraca dla każdej jednostki `billets`, `assigned`, `vacancies`, `totalXp`, `meanXp`, `tier` (`uncrewed` przy 0 obsady) oraz mapę brakujących ról `missingRoles`.

## API i granice

Manifest opcjonalnie zawiera `experience: { schema: 1, maxXp, maxAward, tiers }` (wymaga `personnel` i `transport`). Kompilator `compile-aw13.js` rozszerza manifesty AW-12 o domyślną konfigurację AW-13.
- `experienceView()` — projekcja hosta (`units`, `reserves`, `casualties`, `people`; `null` przy opt-out).
- `experienceEvent(side, id, revision, type, args)` — zaufane zdarzenie `award`; obsługiwane również w `FormationLedger.batch()` z zachowaniem przemienności stron (`reverseSides`).
- Granice otwarte: fizyczne efekty bojowe poziomów `tier`, szkolenie/przekwalifikowanie między specjalnościami, historyczne specjalizacje konkretnych typów pojazdów oraz adaptery hosta przyznające XP z realnych zdarzeń walki.

## Weryfikacja

- `npm run test:aw13` — **11/11 grup PASS** w Node 22: sześć manifestów, progi i cap XP, blokada starego `xp` i jednostek `unplaced`, utrata XP przy śmierci i spadek `meanXp` po uzupełnieniu, pełny cykl odzyskania weterana przez AW-12, wyczerpanie rezerw specjalistycznych (`air:Pilot`), wymóg współlokacji `transfer`, strażniki potwierdzeń/rewizji/własności, identyczność reguł i przemienność `batch()`, odrzucanie błędnych manifestów, opt-out legacy i zamrożenie po końcu meczu.
- Pełna regresja Node 22: `npm test` (16/16 zestawów), `npm run test:smoke` (3/3), `npm run build` (7/7 kompilatorów) zaliczone.

AW-14 następny: wsparcie spoza mapy (skończone pule z budżetów planistycznych, bez darmowych zasobów).
