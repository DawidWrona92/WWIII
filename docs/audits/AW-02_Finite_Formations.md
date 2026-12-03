# AW-02 — skończone zgrupowania wojskowe

Data 2026-12-03. **Zaliczone w izolowanym modelu domenowym.** AW-03 może rozpocząć pracę na tym rdzeniu. Integracja z pełną symulacją pozostaje otwarta, zgodnie z kontraktem AW-01E.

## Reguły
- Manifest zgrupowania zamrożony przed bitwą: hierarchia grup, unikalne jednostki i identyfikatory zestawów sprzętu, koszty, nominalna obsada, dostępność. Nie ma API produkcji jednostek.
- Odwód → zamówienie → dostawa → aktywna. Rezerwacja konkretnego egzemplarza i debit RP w jednej transakcji. Anulowanie tylko przed rozpoczęciem transportu. Utrata podczas transportu lub na mapie jest nieodwracalna. Rewizja odróżnia anulowane i ponowne zamówienia; spóźnione zdarzenia są odrzucane.
- Dostawa wymaga zdarzenia zaufanego hosta i minimalnego czasu transportu, nie następuje automatycznie po upływie timera. Wycofanie w tym prototypie kończy udział egzemplarza; przyszły powrót ocalałego sprzętu wymaga zachowania ID.
- Brak POP, max_simultaneous i limitu kolejki w nowej domenie; przyszłe limity przepustowości muszą mieć jawne uzasadnienie. Odziedziczone koszty, fazy, RP/min i cap pozostają testowe. Anulowanie zwraca RP do cap; nadwyżka ewidencjonowana w overflow.
- Inwariant konta: initial + income + refund - spent - overflow = RP. Liczba elementów manifestu nie zmienia się. Nie mutujemy legacy stock/people/pop.
- Publiczne API: FormationLedger(manifest), odczyty manifest/snapshot/view/summary, call/cancel(side,id,revision), zaufane advance(second) i event(side,id,revision,type). Batch FIFO w obrębie jednej partii, odwracalne niezależne strony; deduplikacja między partiami i uwierzytelnienie są zadaniem docelowej kolejki.

## Dane testowe
P0: US 7 start + 30 odwodów = 37, VDV 7 + 33 = 40. P1: US 7 + 51 = 58, VDV 7 + 56 = 63. Nominalna obsada P1: 241 i 231 (bez rezerw osobowych). To projekcja niezmienionej referencji AW-00, NIE etaty historyczne ani skale bitwy. P0/P1 to profile techniczne. Odrębne manifesty dla trybów, możliwość dowolnej hierarchii kompania/pluton. Finalne składy w AW-04/05.

## Kod i weryfikacja
- simulation/core/formation_ledger.js: SHA-256 099d2db5e17c0cc7d77bd6947a0e56e25b902d31cd0eda8f812871143bf491a8; wykorzystuje niezmienione moduły AW-01E.
- simulation/examples/reference-fixture.json: SHA-256 51ba4be2711e6cd643f30d98ff0bb7d5b2b58176a6c7f2f275feb300d6081675; minimalna projekcja danych AW-00 (źródło SHA-256 a5d140c96fc10d60dfabcee4692233a4f2ca33d913bdd49f870919c73171f656).
- `node simulation/tests/aw02_smoke.js`: lokalnie zaliczone 43/43 prób cyklu kart.
- Pełny pakiet dostarczony oddzielnie: 35/35 testów (34 ukierunkowane + property), 10 000 operacji na 40 seedach, 7810 odrzuconych bez mutacji, 2190 zaakceptowanych. Wszystkie 121 elementów trwale utracone w osobnym teście wyczerpania przy jawnie wysokim budżecie testowym. 4/4 manifesty zgodne z oryginalnym źródłem i projekcją. Chromium E2E PASS przez set_content (file:// blokowane w środowisku testowym). Node 22.16.0.
- Pełne testy, logi, źródło danych, manifesty i demonstrator HTML w ZIP, nie przesłano całego pakietu do repozytorium. Nie wykonywano nowych meczów balansu ani nie zmieniano silnika legacy.

## Otwarte zobowiązania
AW-03: indywidualne osoby, skończone rezerwy, kwalifikacje, uzupełnienia i rozdzielenie tożsamości załogi od kadłuba. Aktualny kit jest niepodzielny, nie określa losu konkretnych ludzi. AW-04/05: struktury i audyt historyczny. AW-08/09: ekonomia, przepustowość, rzeczywiste dostawy i zasoby. Bez podłączenia do walki/AI, medycyny, wsparcia, sieci, save/load. Integracja wymaga jednego źródła prawdy oraz zastąpienia zapisów legacy, nie synchronizacji kopii; AW-01/AW-33 pozostają bramkami technicznymi. Brak zmian reguły naziemnej ekstrakcji. Brak sztucznego balansu.
