# Quest index

Where each authored quest line starts: 105 lines (60 linked chains, 26 single quests, 12 narrative cases, 5 lessons, plus the caravan contract and the coastal dispatch). Generated on 2026-12-01 from the game data (`src/taalreiziger/quests/`, `src/taalreiziger/story/`, `resources/data/world_export.json`, `resources/data/quest_openings.json`) and checked in the game: in a fresh save placed in each start room, `quest neem <title>` accepted every quest except the three guild lines, which correctly refuse a character without the profession. If you add, move or retitle a quest, update this table.

Not listed: the short room exercises of the legacy theme worlds, which belong to their rooms, and the later stages of a chain (`quest reeks <city or title>` lists them; each stage unlocks after the previous one).

## How to read the table

- **Quest**: the title the player sees in `quest reeks` and `quest route` (for a chain, the chain title).
- **Level**: the CEFR range of the line's stages, as the game estimates it. It describes the Dutch the task requires, not the room prose.
- **Type**: a chain with its number of stages; a single quest; a narrative *case* (sources, interviews, a cited conclusion and an in-person report); a *lesson* (an exercise in one of the institution rooms).
- **Starts at**: the Dutch room name. **Given by**: the person in that room, or, where nobody is there, the notice or object that opens the quest (with the command to read it).
- **Take it with**: the exact command in the start room. For a chain this is the title of its first stage. `quest neem` without a title also works when the room offers one quest; where it offers several (for example De rustige leeszaal in Silverymoon, De werkpost and Het kantoor voor zeetransport in Waterdeep), `quest aanbod` numbers them and `quest neem <number>` takes one.
- **Getting there**: for chains and single quests, `quest route <quest title>` gives the route from anywhere, also before you accept. For cases, lessons, the caravan contract and the coastal dispatch, `quest route` does not find them by title: use `kaart naar <place>` with the name in the Starts at column. Het veiligheidsbureau exists in both Leilon and Mirabar; `kaart naar` then lists both with the command to choose one.
- The three guild lines (*Koerierswerk aan de Hoge Weg*, *Handelswerk voor reizigers*, *Bronnenwerk voor een tentoonstelling*) also appear under `loopbaan vakwerk`. Their later stages need 8 XP, and the last one professional recognition.

## Waterdeep

| Quest | Level | Type | Starts at | Given by | Take it with |
| --- | --- | --- | --- | --- | --- |
| *Acht vellen voor de markt* | A2–B1 | 2 stages | Het ontvangstloket voor papier | Roel | `quest neem Wat mag naar de markt?` |
| *Bezorging aan de wijkbalie* | A2 | single | De werkpost | Koerier Bas | `quest neem Bezorging aan de wijkbalie` |
| *De getuige die niet kwam* | A2–B2 | 6 stages | Het loket voor afspraken bij de koerierstuin | Collega Reza | `quest neem Een lege stoel aan de afspraaktafel` |
| *De ingang zonder trap* | A1 | single | De ontvangstbalie bij het ambachtsplein | Mila | `quest neem De ingang zonder trap` |
| *De kist die verder reisde* | A2–B2 | 3 stages | Het dossierloket bij de pakhuizen | Loketbediende Roos | `quest neem Een nieuw nummer voor dezelfde kist` |
| *De verdwenen kaartenmaker* | B1 | case | Het bureau voor vermiste reizigers | Havenmeester Nola | `quest neem De verdwenen kaartenmaker` |
| *Een afspraak verplaatsen* | A2 | single | Het oefenloket voor afspraken | Baliemedewerkster Lina | `quest neem Een afspraak verplaatsen` |
| *Een afwezigheid correct melden* | B1 | lesson | Het schoolbericht | Leerkracht Ines | `quest neem Een afwezigheid correct melden` |
| *Een bezoek voor twee groepen* | A2 | single | Het Museum van Herinneringen | Conservator Ada | `quest neem Een bezoek voor twee groepen` |
| *Een boek voor de leeskring* | B1 | single | De Verhalenbibliotheek | Bibliothecaris Noor | `quest neem Een boek voor de leeskring` |
| *Een geschikt boek kiezen* | A2 | lesson | De boekencatalogus | Catalogusmedewerker Ravi | `quest neem Een geschikt boek kiezen` |
| *Een herstelling in het gebouw* | A2–B1 | 5 stages | De oefenmeldbalie voor het gebouw | Oefenmedewerkster Selin | `quest neem Een melding voor de beheerder` |
| *Een kar binnen het budget* | B1 | single | Het karrenloket in het Dokkwartier | Loketbediende Arne | `quest neem Een kar binnen het budget` |
| *Een kopje voor twee* | A2–B1 | 2 stages | De lage bank aan de rijhuizen | Buurtbewoonster Sanne | `quest neem Waarom kwam Nadia niet?` |
| *Een naam in de kantlijn* | B2 | single | De wachtpost bij het magazijn | Wachtklerk Sela | `quest neem Een naam in de kantlijn` |
| *Een paard voor één traject* | A2–B1 | 2 stages | De verhuurstal aan de Hoge Weg | Liesbeth | `quest neem Welke rit past bij beide grenzen?` |
| *Een pakje afhalen* | A2–B1 | single | Het Huis van de Taal | Taalcoach Lien | `quest neem Een pakje afhalen` |
| *Een sjaal van iemand* | B1 | single | Het loket voor gevonden voorwerpen | Loketbediende Hanne | `quest neem Een sjaal van iemand` |
| *Handelswerk voor reizigers* (needs the handelaar profession at 3 XP) | B1–B2 | 3 stages | De markt | Koopvrouw Linde | `quest neem Een offerte voor vijf rollen` |
| *Het bericht voor de herstelploeg* | A2–B1 | single | Het kantoor voor zeetransport | Loketbediende Nele | `quest neem Het bericht voor de herstelploeg` |
| *Het ontvangstbewijs voor je dossier* | A2–B2 | 3 stages | Het oefenonthaal van de fictieve gemeente | Noor | `quest neem Een nieuwe aanvraag of een aanvulling?` |
| *Het verdwenen routeboek* | B1–B2 | 6 stages | Het routeboekenloket bij de handelsschool | notice: `onderzoek de uitleenkaart` | `quest neem Twee versies van dezelfde bladzijde` |
| *Kan iemand de lessen overnemen?* | A2–B2 | 3 stages | De oefenbalie voor lesvervanging | Coördinator Leen | `quest neem Welke lesdag moet iemand overnemen?` |
| *Kies een passende karavaan* | A2 | single | De karavaanhalte | Handelaarster Ilse | `quest neem Kies een passende karavaan` |
| *Koerierswerk aan de Hoge Weg* (needs the koerier profession at 3 XP) | B1–B2 | 3 stages | De werkpost | Koerier Bas | `quest neem Wie mag voor het pakket tekenen?` |
| *Meer bezoeken of meer bezoekers?* | B1 | single | Het Onderzoeksatelier | Onderzoekster Esra | `quest neem Meer bezoeken of meer bezoekers?` |
| *Ruimte voor de buren* | B1 | single | De binnenplaats van de rijhuizen | Buurtbeheerder Oskar | `quest neem Ruimte voor de buren` |
| *Twee bronnen, twee verhalen* | B1 | lesson | De Zaal van Getuigenissen | Archivaris Ivo | `quest neem Twee bronnen, twee verhalen` |
| *Vijf minuten of acht?* | A2–C1 | 4 stages | Het onderzoeksontvangstpunt | Imel | `quest neem Wat betekent elk getal?` |
| *Waar kan ik wachten?* | A1 | single | De openbare informatiebalie | Loketmedewerkster Lotte | `quest neem Waar kan ik wachten?` |
| *Wie tekende voor de kade?* | B1–C1 | 4 stages | Het kantoor voor zeetransport | Loketbediende Nele | `quest neem Een handtekening met twee lezingen` |

## Neverwinter

| Quest | Level | Type | Starts at | Given by | Take it with |
| --- | --- | --- | --- | --- | --- |
| *De bewoners die nog wachten* | B1–B2 | 4 stages | De wijkvergadering | Voorzitter Sofie | `quest neem Wat gaat donderdag open?` |
| *De plank die op papier al vastzat* | A2–B1 | 2 stages | Het loket voor meldingen | notice: `onderzoek het dossierblad` | `quest neem Welke melding is afgehandeld?` |
| *De zorg na de rit* | A2–B1 | 2 stages | De stal aan de Hoge Weg in Neverwinter | Stalhouder Maya | `quest neem Wat hoort bij de aankomst?` |
| *Een doorgang voor iedereen* | A2–B1 | 3 stages | Het bewonersloket bij de herstelmarkt | notice: `onderzoek het bewonersverzoek` | `quest neem Wie heeft vandaag doorgang nodig?` |
| *Een droge gang voor Noor* | A2–B1 | single | De wijkvergadering | Voorzitter Sofie | `quest neem Een droge gang voor Noor` |
| *Een handbrief naar Luskan* | A2–B1 | 2 stages | De doorgang langs de rivier | Schipper Rein | `quest neem Binnen dertig uur naar Luskan` |
| *Een hond met één witte poot* | A1–A2 | 2 stages | Het tuinloket langs de rivier | Naima | `quest neem Welke hond zit onder het afdak?` |
| *Een korte weg voor de bewoners* | A2–B1 | 2 stages | De bank van de schrijnwerker | Schrijnwerker Mare | `quest neem Een sluitlat voor de bewonerspoort` |
| *Een tas aan de verkeerde bank* | A2 | single | Het tuinloket langs de rivier | Naima | `quest neem Een tas aan de verkeerde bank` |
| *Eén ploeg, twee klussen* | B1 | single | Het werfkantoor | Werfleider Ine | `quest neem Eén ploeg, twee klussen` |
| *Herstel na de storm* | B1 | case | Het coördinatiepunt voor noodhulp | Coördinator Evi | `quest neem Herstel na de storm` |
| *Samen aan de werkbank* | A1–B1 | 3 stages | De uitleenbalie bij het materiaaldepot | Uitleenmedewerkster Elin | `quest neem Een hamer lenen` |
| *Van werkplaats naar tentoonstelling* | B1–C1 | 6 stages | Het tentoonstellingsloket bij de markt | Jonas | `quest neem Wat blijft van de maker?` |
| *Voor het eerst naar de buurtles* | A1–B1 | 4 stages | Het onthaal voor buurtlessen | Mila | `quest neem Waar wacht de begeleider?` |
| *Water voor de Achterstraat* | A2–B2 | 3 stages | De tuin van de rivierwijk | notice: `onderzoek het briefje aan het tuinhek` | `quest neem Voor welke straat is de kraan dicht?` |
| *Wie komt er deze keer?* (main campaign) | A2–B2 | 16 stages | Het werkterras | Buurtwerker Tessel | `quest neem Droog aan de overkant` |

## Luskan

| Quest | Level | Type | Starts at | Given by | Take it with |
| --- | --- | --- | --- | --- | --- |
| *Brood na de laatste les* | A2 | 1 stage | De havenmarkt | Marktvrouw Elin | `quest neem Een maaltijd na het varen` |
| *De juiste vrachtbrief kiezen* | B1 | lesson | De vrachttafel | Klerk Dina | `quest neem De juiste vrachtbrief kiezen` |
| *De onterecht beschuldigde bootsman* | B1 | case | Het onderzoeksloket | Haveninspecteur Mira | `quest neem De onterecht beschuldigde bootsman` |
| *Iedereen zag een groene sjaal* | B1–B2 | 2 stages | De havenmarkt | Marktvrouw Elin | `quest neem Wie stond er bij de mand?` |
| *Van wie is de toezegging?* | B1–B2 | 3 stages | Het vrachtloket | Vrachtmeester Arno | `quest neem Welke kisten neemt Baram aan?` |

## Baldur's Gate

| Quest | Level | Type | Starts at | Given by | Take it with |
| --- | --- | --- | --- | --- | --- |
| *De betwiste havenrekening* | B1 | case | Het bureau voor handelsklachten | Bemiddelaar Selma | `quest neem De betwiste havenrekening` |
| *De tweede heffing* | B1–B2 | 3 stages | De wachtruimte bij de tol | notice: `onderzoek het losse heffingsbriefje` | `quest neem Wie mag dit bedrag innen?` |
| *Een bestelling voor de kade* | A2–B1 | single | De werkplaats van de zeilmaker | Zeilmaker Remy | `quest neem Een bestelling voor de kade` |
| *Een kraam aan de kade* | A2–B1 | 2 stages | Het loket voor tijdelijke kramen | Bakker Lina | `quest neem Een plek voor de kraam` |
| *Een kraam onder de luifel* | A2–B2 | 3 stages | Het loket onder de luifel | Loketmedewerkster Hanne | `quest neem Aan welk loket hoort deze bon?` |
| *Een levering in twee delen* | A2–B2 | 3 stages | Het loket voor goederenontvangst | Loketbediende Mina | `quest neem Wat is er aangekomen?` |
| *Een proefdag bij de zeilmakers* | A1–B2 | 4 stages | Het aanmeldloket van de zeilmakers | Elin | `quest neem Waar meld je je?` |
| *Een regel op de rekening* | A2 | single | De betaalbalie aan de markt | Verkoper Bora | `quest neem Een regel op de rekening` |
| *Een rekening die rechtgezet wordt* | A2–B1 | 3 stages | De telbalie bij het havenarchief | notice: `onderzoek het telblad` | `quest neem Een telling per opslagvak` |
| *Er kan nog iemand bij* | A2–B1 | 2 stages | Het rustige binnenhof | Naaister Tess | `quest neem Een kamer met twee functies` |
| *Wat mag in het openbare verslag?* | B2 | single | Het archief van de haven | notice: `onderzoek het aankomstboek` | `quest neem Wat mag in het openbare verslag?` |

## Daggerford

| Quest | Level | Type | Starts at | Given by | Take it with |
| --- | --- | --- | --- | --- | --- |
| *Een gewijzigde afhaalafspraak* | A2 | lesson | Het afhaalbericht | Loketmedewerkster Roos | `quest neem Een gewijzigde afhaalafspraak` |
| *Een zeldzame plant voor de genezer* | A2 | case | De spreekkamer van de genezer | Genezer Lotte | `quest neem Een zeldzame plant voor de genezer` |

## Leilon

| Quest | Level | Type | Starts at | Given by | Take it with |
| --- | --- | --- | --- | --- | --- |
| *De onveilige oversteek* | B1 | case | Het veiligheidsbureau | Coördinator Imke | `quest neem De onveilige oversteek` |
| *Een tafel voor wie langskomt* | A2–B1 | 1 stage | De herberg aan de weg | Herbergier Nienke | `quest neem Waar staat de tafel vandaag?` |

## Amphail

| Quest | Level | Type | Starts at | Given by | Take it with |
| --- | --- | --- | --- | --- | --- |
| *Een verantwoord huurcontract* | B1 | case | Het bureau van de stalmeester | Stalhouder Fenna | `quest neem Een verantwoord huurcontract` |
| *Samen het laatste stuk* | A2–B1 | 2 stages | De rustplaats bij de oude eik | Reizigster Bente | `quest neem Bentes broer aan de overkant` |
| *Wat stond er aan de kar?* | A2–B1 | 3 stages | Het uitgifteloket bij de timmerwerkplaats | notice: `onderzoek de eerste melding` | `quest neem Twee beschrijvingen van een kar` |

## Triboar

| Quest | Level | Type | Starts at | Given by | Take it with |
| --- | --- | --- | --- | --- | --- |
| *De verdwenen transportkist* | B1 | case | Het bureau voor vermiste bagage | Onderzoekster Hanne | `quest neem De verdwenen transportkist` |

## Yartar

| Quest | Level | Type | Starts at | Given by | Take it with |
| --- | --- | --- | --- | --- | --- |
| *De betwiste handelsvergunning* | B1 | case | Het loket voor handelsmeldingen | Inspecteur Salma | `quest neem De betwiste handelsvergunning` |
| *Even opzij bij de wilgen* | A2 | 1 stage | De riviermarkt | Vishandelaar Merel | `quest neem Laat je weten van welke kant je komt?` |

## Longsaddle

| Quest | Level | Type | Starts at | Given by | Take it with |
| --- | --- | --- | --- | --- | --- |
| *Een bank onder de eik* | A1–A2 | 1 stage | De werkpost voor buurtklussen | Vrijwilliger Jef | `quest neem Een plank voor de zitplek` |
| *Een voorzichtig plantenadvies* | B1 | case | De spreekkamer van de dorpsraad | Raadsvrouw Lotte | `quest neem Een voorzichtig plantenadvies` |

## Mirabar

| Quest | Level | Type | Starts at | Given by | Take it with |
| --- | --- | --- | --- | --- | --- |
| *De afgesloten werkgang* | B1 | case | Het veiligheidsbureau | Inspectrice Elsa | `quest neem De afgesloten werkgang` |

## Silverymoon

| Quest | Level | Type | Starts at | Given by | Take it with |
| --- | --- | --- | --- | --- | --- |
| *Bronnenwerk voor een tentoonstelling* (needs the geleerde profession at 3 XP) | B1–B2 | 3 stages | De rustige leeszaal | Redacteur Ada | `quest neem Een bron voor een schoolgroep` |
| *Dezelfde lezing, een ander bericht* | A2–B2 | 3 stages | Het programmaloket bij de boekhandel | notice: `onderzoek het lezingenblad` | `quest neem Wat hoort de bezoeker?` |
| *Een andere rij voor de lezing* | A2 | single | Het bezoekersloket aan het avondplein | Medewerker Someya | `quest neem Een andere rij voor de lezing` |
| *Een avond om te lezen* | A1–B1 | 3 stages | Het loket van de leesgroep | Baliebediende Mila | `quest neem Waar lezen we?` |
| *Een bijschrift met een bron* | B1 | single | De rustige leeszaal | Redacteur Ada | `quest neem Een bijschrift met een bron` |
| *Een brief zonder zegel* | B1–C1 | 4 stages | De toegang tot het studiehuis | notice: `onderzoek het afschrift zonder zegel` | `quest neem Waar is deze brief voor bedoeld?` |
| *Een repetitie met twee mogelijkheden* | A2–B2 | 4 stages | Het overlegloket bij de repetitiezaal in Silverymoon | notice: `onderzoek het repetitieverzoek` | `quest neem Een verzoek van de muzikanten` |
| *Een snelle oversteek zonder kar* | A2–B1 | 2 stages | De veersteiger aan de Noordoever | Veerman Elias | `quest neem Welke oversteek past bij de reiziger?` |
| *Een viool voor de repetitie* | A2–B1 | 2 stages | Het uitleenloket aan de Zuidoever | Muziekleraar Sam | `quest neem Welke viool kan mee?` |
| *Een wijsje op eigen tempo* | A2–B1 | 2 stages | De inlevertafel voor instrumenten | Muzikante Nela | `quest neem Een rustige repetitie voor Nela` |
| *Twee versies van de terugkeer* | B1–C1 | 5 stages | De rustige leeszaal | Redacteur Ada | `quest neem De stempel op het afschrift` |
| *Wat zeggen twaalf formulieren?* | B1–C1 | 3 stages | Het enquêteloket bij de leeszaal | Ile | `quest neem Wie heeft er geantwoord?` |
| *Welk brugbericht geldt?* | B1 | case | Het bureau voor onduidelijke meldingen | Coördinator Annelies | `quest neem Welk brugbericht geldt?` |

## Sundabar

| Quest | Level | Type | Starts at | Given by | Take it with |
| --- | --- | --- | --- | --- | --- |
| *Aan deze kant van het hek* | A2 | single | De aankomststrook voor de herstelde muur | Wachter Ors | `quest neem Aan deze kant van het hek` |
| *Brood op de oude straat* | A2–B1 | 2 stages | Het bevoorradingsrek in de voorkelder | Verkoper Loek | `quest neem Twee plekken voor het eerste brood` |

## Auvandell

| Quest | Level | Type | Starts at | Given by | Take it with |
| --- | --- | --- | --- | --- | --- |
| *Water voor de pas* | A1 | single | Het afdak bij de dorpsoven | Bakker Veerle | `quest neem Water voor de pas` |

## Citadel Adbar

| Quest | Level | Type | Starts at | Given by | Take it with |
| --- | --- | --- | --- | --- | --- |
| *Bericht voor de bewoners* | B1 | single | Het bordes van de bewonersbalie | Huismeester Ravi | `quest neem Bericht voor de bewoners` |
| *De stem naast de deur* | A2–B1 | 2 stages | Het bord van de woonhal | Bewoonster Elsa | `quest neem Een stem achter je of naast je` |
| *Een kar voor de woonhal* | A1–B1 | 3 stages | Het dienstloket bij de gieterij | Leverancier Elke | `quest neem De deur voor de kar` |
| *Een kom voor de late ploeg* | A2–B1 | 3 stages | Het maaltijdenloket bij het eetzaalbordes | Drika | `quest neem Voor wie zijn de kommen?` |
| *Licht lenen bij de werkplaatsen* | A2–B1 | 3 stages | De uitleenbank bij de werkplaatsen | Uitleenmedewerkster Lena | `quest neem Een lamp voor beide handen` |
| *Van poort tot leeszaal* | A1–B1 | 3 stages | Het ontvangstloket bij de Karavaanpoort | Loketbediende Brina | `quest neem Een ingang voor bezoekers` |
| *Wat er achter de ijzeren deur bleef* | B1–B2 | 4 stages | Het dienstloket bij de gieterij | Leverancier Elke | `quest neem De lege regel in het register` |

## Citadel Felbarr

| Quest | Level | Type | Starts at | Given by | Take it with |
| --- | --- | --- | --- | --- | --- |
| *Letters die je vanop de drempel leest* | A2 | single | De werkbank voor opschriften | Steenhouwer Rim | `quest neem Letters die je vanop de drempel leest` |

## Onderweg

| Quest | Level | Type | Starts at | Given by | Take it with |
| --- | --- | --- | --- | --- | --- |
| *Droog wachten of snel verder?* | B1 | single | Het pauzeafdak langs de Hoge Weg | Isak | `quest neem Droog wachten of snel verder?` |
| *Een duidelijk bericht langs de Hoge Weg* | A1–B2 | 4 stages | Het pad voorbij de watergreppel | notice: `onderzoek het wandelbord` | `quest neem Het juiste pad voor wandelaars` |
| *Een pasje voor één ruimte* | A2–B2 | 3 stages | Het informatiepunt aan het beschutte wachtvak | notice: `onderzoek het bezoekerspasje` | `quest neem Waar is het pasje geldig?` |
| *Een weg zonder treden* | A2–B2 | 3 stages | De schuilplaats bij de Rauvin | Hedda | `quest neem Welk pad past bij de hele groep?` |

## Het Dorpsplein

| Quest | Level | Type | Starts at | Given by | Take it with |
| --- | --- | --- | --- | --- | --- |
| *De sleutel van het buurthuis* | A2 | single | Het informatiepunt — Het buurthuis | Samira | `quest neem De sleutel van het buurthuis` |
