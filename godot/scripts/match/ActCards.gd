class_name ActCards
extends RefCounted
## Karta ruchu: jak robi to człowiek. Bez karty ruch nie przejdzie audytu (tests/pose_audit.gd), a gra ostrzega przy starcie.
## "jak"    wzór słowami, do porównania z arkuszem (tests/pose_sheet.gd)
## "rzecz"  co jest w dłoniach; zasady trzymania rzeczy są w THINGS
## "oprzec" co dźwiga ciężar poza stopami, kolanami, siedzeniem i dłońmi na ziemi
## "kolba"  karabin stoi kolbą na ziemi
## "wzor"   zdjęcie prawdziwego człowieka: punkty w godot/wzory/<plik>.json, `act` = ruch, w którym się je sprawdza
## "symetria" dlaczego obie strony ciała wolno ułożyć tak samo; bez tego sztywna, lustrzana poza jest błędem
## "wolno"  {miara audytu: dlaczego wolno ją przekroczyć}; wyjątek bez powodu jest błędem
## Klucz z dwukropkiem albo kreską na końcu obejmuje całą rodzinę ruchów, np. "bench:" to "bench:us_m35".

## Rzeczy: "dłoń" = które dłonie muszą jej dotykać, "czytana" = strona +y patrzy w oczy, a +z jest górą, "do" = gdzie ma trafiać.
const THINGS := {
	"map": {"hands": [0, 1], "read": true},
	"binoculars": {"hands": [0, 1], "at": "eyes"},
	"cigarette": {"hands": [0], "fingers": true, "at": "lips"},
	"canteen": {"hands": [0], "at": "lips"},
	"spoon": {"hands": [0], "fingers": true},
	"smoke_can": {"hands": [0]},
}

const CARDS := {
	"duck": {"jak": "Przysiad z ugiętym karkiem, lewa dłoń dociska hełm, karabin zostaje w prawej przy piersi."},
	"cower": {"jak": "Na brzuchu, twarz w ziemi, obie dłonie splecione na karku, karabin leży obok."},
	"prone_nervous": {"jak": "Leży za karabinem, na chwilę unosi głowę, rozgląda się i chowa ją z powrotem."},
	"panic": {"jak": "Zwinięty na boku, dłonie na hełmie, kolana pod brodą, kołysze się."},
	"hurt": {"jak": "Pada na kolana, potem na bok, dłonie uciskają brzuch, ciało zwija się i rozluźnia.", "wolno": {"inside": "zwinięte uda dociskają dłonie do brzucha", "balance": "upada na bok"}},
	"dragged": {"jak": "Bezwładny na plecach, barki uniesione przez ciągnącego, pięty wleką się po ziemi."},
	"dive": {"jak": "Z biegu nurkuje w przód, lewa dłoń amortyzuje upadek, karabin w prawej z boku.", "wolno": {"balance": "lot"}},
	"lying": {"jak": "Leży za karabinem, łokcie na ziemi, lewa dłoń na łożu, prawa na chwycie."},
	"prone_reload": {"jak": "Leżąc przechyla się na bok, lewa dłoń bierze magazynek z ładownicy i wciska go od dołu."},
	"crawl": {"jak": "Czołga się na przedramionach, karabin leży w poprzek na dłoniach, noga podciąga się bokiem."},
	"dead_prone": {"jak": "Bezwładny na brzuchu, ręce rozrzucone, głowa na boku.", "wolno": {"shoulder": "bezwładna ręka"}},
	"dead_curled": {"jak": "Bezwładny na boku, ręce opadły przed ciałem.", "wolno": {"shoulder": "bezwładna ręka"}},
	"scurry": {"jak": "Biegnie zgięty wpół, karabin nisko w obu dłoniach."},
	"wall_back": {"jak": "Plecami do ściany, karabin lufą w górę przed piersią, wygląda raz w jedną, raz w drugą stronę.", "oprzec": "ściana za plecami"},
	"cover_sit": {"kolba": true, "jak": "Siedzi tyłem do osłony, kolana w górze, karabin pionowo między nimi, obie dłonie na łożu."},
	"cover_sit_low": {"kolba": true, "jak": "Siedzi skulony za osłoną, lewa dłoń na hełmie, prawa trzyma stojący karabin za łoże."},
	"cover_peek": {"jak": "Klęczy schowany, unosi się nad osłonę z bronią przy ramieniu, celuje i chowa się."},
	"lean_": {"jak": "Wychyla tułów zza rogu z bronią przy ramieniu; stopy zostają za osłoną.", "oprzec": "róg ściany"},
	"scan": {"wzor": {"plik": "stoi_z_bronia", "act": "scan"}, "jak": "Stoi z karabinem w obu dłoniach, najpierw idzie wzrok, za nim barki."},
	"wait": {"jak": "Karabin na plecach, prawa dłoń na pasie, czeka."},
	"slung_": {"jak": "Karabin na plecach; stojąc trzyma pas prawą dłonią, w marszu i biegu ręce pracują naprzeciw nóg."},
	"unsling": {"jak": "Prawa dłoń ściąga karabin zza pleców bokiem, lewa przejmuje łoże."},
	"helmet": {"jak": "Lewa dłoń poprawia hełm, prawa trzyma karabin."},
	"wipe": {"jak": "Ociera twarz przedramieniem i wierzchem lewej dłoni."},
	"binoculars": {"jak": "Lornetka przy oczach, dłonie po bokach, kciuki od spodu, łokcie w dół przy żebrach.", "rzecz": "binoculars"},
	"smoke": {"wzor": {"plik": "papieros", "act": "smoke"}, "jak": "Papieros między palcem wskazującym a środkowym. Zapala w osłonie dłoni, przy zaciągnięciu wnętrze dłoni zwrócone do twarzy, potem ręka opada wzdłuż ciała.", "rzecz": "cigarette"},
	"smoke_low": {"kolba": true, "jak": "Kuca: lewa stopa płasko, prawa na palcach, pośladek na pięcie, prawe kolano niżej. Karabin stoi kolbą na ziemi oparty o lewe udo, przedramiona leżą na kolanach, dłonie zwisają, w lewej papieros.",
		"wzor": {"plik": "kucki", "act": "smoke_low"}, "rzecz": "cigarette"},
	"squat_watch": {"kolba": true, "jak": "Kuca z karabinem stojącym kolbą na ziemi: prawa dłoń na łożu, lewe przedramię na kolanie, prawe kolano nisko. Obserwuje okolicę.", "wzor": {"plik": "kucki_z_bronia", "act": "squat_watch"}},
	"talk": {"jak": "Mówi, dłonie otwarte wnętrzem do góry, co jakiś czas pokazuje kierunek i wzrusza ramionami."},
	"listen": {"wzor": {"plik": "rozmowa", "act": "listen"}, "jak": "Słucha twarzą do rozmówcy, dłonie złożone przed brzuchem, kiwa głową, czasem się śmieje."},
	"stretch": {"jak": "Przeciąga się z rękami w górze, wygina plecy, potem rozluźnia kark."},
	"warm_hands": {"jak": "Zaciera dłonie wnętrzem do siebie, składa je przed ustami i chucha."},
	"watch": {"jak": "Unosi lewe przedramię w poprzek piersi, wierzch nadgarstka z zegarkiem do oczu."},
	"scratch": {"jak": "Lewa dłoń drapie kark pod hełmem."},
	"belt": {"jak": "Lewa dłoń podciąga pas główny."},
	"check_gun": {"jak": "Unosi karabin przed siebie, ogląda zamek, dobija magazynek lewą dłonią od dołu."},
	"sky": {"jak": "Patrzy w górę, lewa dłoń daszkiem nad czołem, wnętrzem w dół."},
	"rest_knee": {"wzor": {"plik": "kleka", "act": "rest_knee"}, "jak": "Klęczy na prawym kolanie, tułów prosto, karabin przed sobą lufą w dół, odpoczywa i się rozgląda."},
	"drink": {"wzor": {"plik": "picie", "act": "drink"}, "jak": "Klęka, bierze manierkę z biodra, przechyla ją do ust i odchyla głowę.", "rzecz": "canteen"},
	"boot": {"jak": "Na prawym kolanie, obie dłonie sznurują lewy but, wzrok na dłoniach."},
	"map": {"jak": "Stoi z karabinem na plecach. Duża mapa prawie pionowo przed brzuchem, dłonie na dolnych częściach boków, palce z tyłu, kciuki na rysunku, łokcie przy ciele. Co chwilę podnosi wzrok na teren.",
		"wzor": {"plik": "mapa", "act": "map"}, "rzecz": "map"},
	"sit_rest": {"wzor": {"plik": "siedzi", "act": "sit_rest"}, "jak": "Siada na ziemi podpierając się lewą dłonią, nogi po turecku, karabin na podołku; czasem odchyla się na wyprostowanej ręce."},
	"eat": {"jak": "Siedzi, puszka w prawej dłoni, łyżka w lewej; nabiera i niesie do ust.", "rzecz": "spoon"},
	"doze": {"jak": "Siedzi z karabinem na udach, głowa powoli opada, budzi się szarpnięciem."},
	"signal": {"jak": "Lewa ręka w górę, potem wskazuje kierunek."},
	"throw": {"jak": "Zamach lewą ręką zza głowy, krok w przód, wyrzut nad barkiem.", "rzecz": "smoke_can", "wolno": {"speed": "wyrzut", "shoulder": "zamach zza głowy"}},
	"drag": {"jak": "Zgięty wpół ciągnie rannego tyłem za szelki, obie pięści przy jego barkach.", "oprzec": "ciężar rannego", "symetria": "obie ręce ciągną po równo"},
	"tend": {"jak": "Klęczy na obu kolanach nad rannym, dłonie płasko na ranie, sięga do torby.", "oprzec": "dłonie na rannym"},
	"rotor_run": {"jak": "Biegnie pochylony pod wirnikiem, lewa dłoń na hełmie, karabin na plecach."},
	"ramp_run": {"jak": "Wbiega pochylony po rampie, lewa dłoń na hełmie."},
	"stoop": {"jak": "Idzie zgięty pod plandeką."},
	"bench": {"kolba": true, "jak": "Siedzi na ławce, karabin pionowo między kolanami, obie dłonie na łożu.", "oprzec": "ławka"},
	"sit:": {"jak": "Odwraca się tyłem do ławki, siada i stawia karabin między kolanami.", "oprzec": "ławka"},
	"rise:": {"jak": "Wstaje z ławki i zarzuca karabin na plecy.", "oprzec": "ławka"},
	"climb:": {"jak": "Dłonie na krawędzi burty wnętrzem w dół, noga na zaczep, podciąga się i przerzuca drugą.", "oprzec": "burta"},
	"jump:": {"jak": "Przysiada na krawędzi, zeskakuje, ląduje na ugięte nogi.", "oprzec": "burta", "wolno": {"speed": "zeskok"}},
	"step_in:": {"jak": "Chwyta framugę, stawia nogę na progu i wchodzi zgięty.", "oprzec": "framuga"},
	"step_out:": {"jak": "Schodzi z progu trzymając framugę.", "oprzec": "framuga"},
	"get_": {"jak": "Lewa dłoń na framudze, noga przez próg, siada w fotelu bokiem.", "oprzec": "framuga i fotel"},
}


static func of(act: String) -> Dictionary:
	if CARDS.has(act):
		return CARDS[act]
	var best := ""
	for key: String in CARDS:
		if act.begins_with(key) and key.length() > best.length():
			best = key
	return CARDS.get(best, {})


## Czego brakuje karcie; pusta lista = w porządku.
static func faults(act: String) -> PackedStringArray:
	var out: PackedStringArray = []
	var card := of(act)
	if card.is_empty():
		out.append("nie ma karty ruchu")
		return out
	if String(card.get("jak", "")).length() < 20:
		out.append("karta nie mówi, jak robi to człowiek")
	if card.has("rzecz") and not THINGS.has(card.rzecz):
		out.append("nieznana rzecz „%s”" % card.rzecz)
	for rule: String in card.get("wolno", {}):
		if String(card.wolno[rule]).length() < 3:
			out.append("wyjątek „%s” bez powodu" % rule)
	return out
