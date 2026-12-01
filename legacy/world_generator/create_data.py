import json
from pathlib import Path
out=Path(__file__).parent
# Each region includes three connected learning rooms, focused on a distinct lexical domain.
regions=[
('Het Dorpsplein','A1','Begroeten en mensen','tegenwoordige tijd',[
('Het plein','de buur|neighbor;de vriend|friend;de naam|name;de vrouw|woman;de man|man;hallo|hello;bedankt|thanks;alsjeblieft|please','groeten','groet|groette|gegroet','de sjaal|scarf'),
('Het buurthuis','de familie|family;de moeder|mother;de vader|father;het kind|child;de broer|brother;de zus|sister;de buurvrouw|female neighbor;de afspraak|appointment','ontmoeten','ontmoet|ontmoette|ontmoet','de jas|coat'),
('Het café','de koffie|coffee;de thee|tea;het water|water;het glas|glass;de rekening|bill;de tafel|table;de stoel|chair;de ober|waiter','bestellen','bestel|bestelde|besteld','de muts|beanie')]),
('De Kledingwijk','A1','Kleding, kleuren en winkelen','tegenwoordige tijd; modale werkwoorden',[
('De kledingwinkel','de broek|trousers;het hemd|shirt;de trui|sweater;de rok|skirt;de jurk|dress;de maat|size;de paskamer|fitting room;de prijs|price','passen','pas|paste|gepast','de trui|sweater'),
('De schoenenzaak','de schoen|shoe;de sok|sock;de laars|boot;de zool|sole;de veter|shoelace;de voet|foot;de korting|discount;de kassa|checkout','kopen','koop|kocht|gekocht','de laarzen|boots'),
('De markt','de handschoen|glove;de riem|belt;de tas|bag;de paraplu|umbrella;de kleur|color;de stof|fabric;de hoed|hat;de verkoper|seller','verkopen','verkoop|verkocht|verkocht','de handschoenen|gloves')]),
('Thuis en Huishouden','A1','Wonen en dagelijkse gewoonten','scheidbare werkwoorden',[
('De woonkamer','de bank|sofa;de kast|cupboard;de spiegel|mirror;het raam|window;de deur|door;de lamp|lamp;het tapijt|carpet;de sleutel|key','openen','open|opende|geopend','de huissleutel|house key'),
('De keuken','het bord|plate;de pan|pan;de lepel|spoon;het mes|knife;de vork|fork;de koelkast|fridge;de oven|oven;het recept|recipe','koken','kook|kookte|gekookt','de schort|apron'),
('De slaapkamer','het bed|bed;het kussen|pillow;de deken|blanket;de wekker|alarm clock;het laken|sheet;de slaap|sleep;de pyjama|pajamas;de nacht|night','opstaan','sta op|stond op|opgestaan','de pyjama|pajamas')]),
('De Stad en het Verkeer','A2','Reizen, routes en ongevallen','imperfectum',[
('Het station','de trein|train;het spoor|track;het perron|platform;het ticket|ticket;de vertraging|delay;de reiziger|traveler;de halte|stop;de dienstregeling|timetable','vertrekken','vertrek|vertrok|vertrokken','het treinticket|train ticket'),
('Het kruispunt','het verkeer|traffic;de fiets|bicycle;de auto|car;de botsing|collision;het ongeval|accident;de spiegel|mirror;het zebrapad|crosswalk;het stoplicht|traffic light','botsen','bots|botste|gebotst','de fietshelm|bicycle helmet'),
('Het postkantoor','de brief|letter;het pakket|parcel;de postzegel|stamp;het adres|address;de envelop|envelope;de afzender|sender;de ontvanger|recipient;de brievenbus|letterbox','versturen','verstuur|verstuurde|verstuurd','de rugzak|backpack')]),
('Gezondheid en Hulp','A2','Het lichaam en hulpdiensten','modale werkwoorden; gebiedende wijs',[
('De apotheek','de pijn|pain;de hoest|cough;de koorts|fever;het geneesmiddel|medicine;het voorschrift|prescription;de apotheker|pharmacist;de keel|throat;de verkoudheid|cold','helpen','help|hielp|geholpen','de EHBO-doos|first aid kit'),
('Het ziekenhuis','de arts|doctor;de verpleegkundige|nurse;de patiënt|patient;het bewustzijn|consciousness;de ademhaling|breathing;de borst|chest;de wond|wound;de behandeling|treatment','verlenen','verleen|verleende|verleend','het mondmasker|face mask'),
('De noodcentrale','de hulpdienst|emergency service;de nood|emergency;het slachtoffer|victim;de ambulance|ambulance;de noodoproep|emergency call;de locatie|location;de veiligheid|safety;de instructie|instruction','bellen','bel|belde|gebeld','het reflectievest|high-visibility vest')]),
('School en Muziek','A2','Leren, onderwijs en cultuur','perfectum',[
('De klas','de leerling|pupil;de leerkracht|teacher;het huiswerk|homework;het schrift|notebook;de uitleg|explanation;de vraag|question;het antwoord|answer;de fout|mistake','leren','leer|leerde|geleerd','het schrift|notebook'),
('De bibliotheek','het verhaal|story;de vertelling|tale;de vertaling|translation;de kennis|knowledge;het woordenboek|dictionary;de bladzijde|page;het hoofdstuk|chapter;het boek|book','lezen','lees|las|gelezen','het woordenboek|dictionary'),
('De muziekschool','de piano|piano;de noot|note;het ritme|rhythm;de oefening|exercise;de les|lesson;het concert|concert;de repetitie|rehearsal;de melodie|melody','spelen','speel|speelde|gespeeld','de partituur|score')]),
('Werk en Administratie','B1','Werk, afspraken en formulieren','onderschikkende bijzinnen',[
('Het kantoor','de collega|colleague;de vergadering|meeting;de taak|task;de deadline|deadline;de werkgever|employer;de werknemer|employee;de planning|schedule;het verslag|report','werken','werk|werkte|gewerkt','de laptoptas|laptop bag'),
('Het gemeentehuis','het formulier|form;de aanvraag|application;de handtekening|signature;de identiteitskaart|identity card;het loket|service counter;de gemeente|municipality;het bewijs|proof;de vergunning|permit','invullen','vul in|vulde in|ingevuld','de documentenmap|document folder'),
('De bank','de rekening|account;de betaling|payment;de overschrijving|bank transfer;het bedrag|amount;de lening|loan;de rente|interest;de factuur|invoice;het saldo|balance','betalen','betaal|betaalde|betaald','de portefeuille|wallet')]),
('Natuur en Omgeving','B1','Natuur, weer en milieu','toekomende tijd; comparatief',[
('Het park','de boom|tree;de bloem|flower;het gras|grass;het pad|path;de vijver|pond;de eend|duck;het blad|leaf;de bank|bench','wandelen','wandel|wandelde|gewandeld','de wandelschoenen|walking shoes'),
('Het bos','de tak|branch;de wortel|root;de paddenstoel|mushroom;de schaduw|shade;het dier|animal;de vos|fox;de bodem|soil;het struikgewas|undergrowth','zoeken','zoek|zocht|gezocht','de regenjas|raincoat'),
('Het milieucentrum','het afval|waste;de vervuiling|pollution;de energie|energy;de uitstoot|emissions;de grondstof|raw material;de herkomst|origin;de duurzaamheid|sustainability;de kringloop|cycle','verminderen','verminder|verminderde|verminderd','de drinkfles|water bottle')]),
('Samenleving en Media','B2','Media, samenleving en argumenteren','conditioneel; passief',[
('De redactie','het bericht|message;de bron|source;het onderzoek|investigation;de journalist|journalist;het bewijs|evidence;de bewering|claim;de kritiek|criticism;de nuance|nuance','berichten','bericht|berichtte|bericht','de perskaart|press pass'),
('Het debatcentrum','het standpunt|viewpoint;het argument|argument;de mening|opinion;de overtuiging|conviction;het voorstel|proposal;de tegenstelling|contrast;de conclusie|conclusion;het compromis|compromise','overtuigen','overtuig|overtuigde|overtuigd','de notitiekaart|note card'),
('De rechtbank','de getuige|witness;de verklaring|statement;het vonnis|verdict;de aanklacht|charge;de rechter|judge;de verdediging|defense;de wetgeving|legislation;de verantwoordelijkheid|responsibility','verklaren','verklaar|verklaarde|verklaard','de dossiermap|case folder')]),
('De Toekomstwerkplaats','B2','Plannen, hypotheses en abstract taalgebruik','voltooid verleden tijd; voorwaardelijke zinnen',[
('Het laboratorium','de hypothese|hypothesis;de meting|measurement;de uitkomst|outcome;de proef|experiment;de afwijking|deviation;de waarneming|observation;de schatting|estimate;de onzekerheid|uncertainty','onderzoeken','onderzoek|onderzocht|onderzocht','de veiligheidsbril|safety goggles'),
('De ontwerpstudio','het ontwerp|design;de verbetering|improvement;de voorwaarde|condition;de beslissing|decision;de verwachting|expectation;de mogelijkheid|possibility;de uitdaging|challenge;de beperking|limitation','ontwikkelen','ontwikkel|ontwikkelde|ontwikkeld','het schetsboek|sketchbook'),
('De uitkijktoren','de toekomst|future;het verleden|past;de herinnering|memory;de bedoeling|intention;de verandering|change;het gevolg|consequence;de oorzaak|cause;het inzicht|insight','begrijpen','begrijp|begreep|begrepen','de verrekijker|binoculars')])]
rooms=[]; areas=[]; total=0
for ai,(name,level,theme,grammar,sub) in enumerate(regions):
    ids=[]
    for ri,(loc,raw,verb,forms,object_) in enumerate(sub):
        rid=f'r{ai}_{ri}';ids.append(rid)
        words=[dict(nl=x.split('|')[0],en=x.split('|')[1]) for x in raw.split(';')]
        verbparts=forms.split('|')
        objnl,objen=object_.split('|')
        rooms.append(dict(id=rid,area=ai,name=loc,level=level,theme=theme,grammar=grammar,words=words,verb=dict(base=verb,present=verbparts[0],past=verbparts[1],participle=verbparts[2]),item=dict(id='item_'+rid,nl=objnl,en=objen,slot=['accessory','outerwear','head','tool'][ri%4]),npc=['Mevrouw Peeters','Mijnheer Janssens','Sam'][ri],intro=f'Je bent bij {loc.lower()}. Kijk rond, leer woorden en praat met de mensen.',quests=[dict(id='find_'+rid,title=f'Ontdek {objnl}',kind='item',target='item_'+rid,description=f'Zoek en neem {objnl} mee.'),dict(id='study_'+rid,title='Oefen de woordenschat',kind='study',target=rid,description='Beantwoord drie oefenvragen correct in deze ruimte.')]))
    areas.append(dict(id=ai,name=name,level=level,theme=theme,grammar=grammar,rooms=ids))
verbs={}
for room in rooms: verbs[room['verb']['base']]=room['verb']
extra=[('zijn','ben','was','geweest'),('hebben','heb','had','gehad'),('kunnen','kan','kon','gekund'),('moeten','moet','moest','gemoeten'),('mogen','mag','mocht','gemogen'),('willen','wil','wilde / wou','gewild'),('gaan','ga','ging','gegaan'),('komen','kom','kwam','gekomen'),('krijgen','krijg','kreeg','gekregen'),('geven','geef','gaf','gegeven'),('doen','doe','deed','gedaan'),('eten','eet','at','gegeten'),('drinken','drink','dronk','gedronken'),('schrijven','schrijf','schreef','geschreven'),('spreken','spreek','sprak','gesproken'),('zien','zie','zag','gezien'),('staan','sta','stond','gestaan'),('zitten','zit','zat','gezeten'),('liggen','lig','lag','gelegen'),('houden','houd','hield','gehouden'),('denken','denk','dacht','gedacht'),('weten','weet','wist','geweten'),('vinden','vind','vond','gevonden'),('slapen','slaap','sliep','geslapen'),('rijden','rijd','reed','gereden'),('opslaan','sla op','sloeg op','opgeslagen'),('vertellen','vertel','vertelde','verteld'),('vertalen','vertaal','vertaalde','vertaald'),('schaken','schaak','schaakte','geschaakt'),('liefhebben','heb lief','had lief','liefgehad'),('maken','maak','maakte','gemaakt'),('vragen','vraag','vroeg','gevraagd')]
for b,p,im,pp in extra:verbs[b]=dict(base=b,present=p,past=im,participle=pp)
rules=[
('A1','Lidwoorden (de / het)','Onthoud het lidwoord bij elk zelfstandig naamwoord: de tafel, het huis. Het meervoud gebruikt doorgaans de.'),
('A1','Tegenwoordige tijd','Ik werk; jij/hij/zij werkt; wij/jullie/zij werken. Bij inversie: Werk jij vandaag?'),
('A1','Woordvolgorde','Een hoofdzin heeft doorgaans de persoonsvorm op plaats 2: Vandaag ga ik naar de winkel.'),
('A1','Vragen','Ja/nee-vraag: Kom je morgen? Vraagwoord: Waar woon je?'),
('A1','Niet / geen','Geen voor een onbepaald zelfstandig naamwoord: ik heb geen fiets. Niet voor andere ontkenningen: ik kom niet.'),
('A2','Imperfectum','Vertellend verleden: ik werkte, ik ging, hij kreeg. Onregelmatige werkwoorden moet je vaak afzonderlijk leren.'),
('A2','Perfectum','Hebben/zijn + voltooid deelwoord: ik heb gewerkt; ik ben gekomen. Verplaatsing en toestandsverandering gebruiken vaak zijn.'),
('A2','Modale werkwoorden','Ik kan/mag/moet/wil helpen. Het andere werkwoord staat achteraan in de infinitief.'),
('A2','Scheidbare werkwoorden','Ik sla het nummer op. Ik heb het nummer opgeslagen. Omdat ik het nummer opsla, ...'),
('A2','Gebiedende wijs','Bel 112! Blijf aan de lijn! Geef het adres door!'),
('B1','Bijzinnen','Na omdat, dat, als, terwijl staat de persoonsvorm meestal achteraan: Ik blijf thuis omdat ik ziek ben.'),
('B1','Toekomst','Ik zal morgen bellen / Ik ga morgen bellen / Morgen bel ik. De tegenwoordige tijd kan een toekomstige afspraak beschrijven.'),
('B1','Vergelijken','groot, groter, grootst. Zo groot als; groter dan.'),
('B1','Er','Er is een probleem. Er staan drie fietsen. Er kan verwijzen naar een plaats of fungeren als voorlopig onderwerp.'),
('B2','Passief','Het formulier wordt ingevuld. Het formulier is ingevuld. Passief kan met worden of zijn + deelwoord.'),
('B2','Conditioneel','Ik zou graag helpen. Als ik tijd had, zou ik komen.'),
('B2','Voltooid verleden tijd','Ik had gegeten voordat hij aankwam. We waren al vertrokken.'),
('B2','Belgisch Nederlands','Gebruik Standaardnederlands als basis. In België hoor je ook goesting (zin), plezant (leuk), amai (uitroep). Informele tussentaal en gij/ge zijn contextgebonden.')]
(out/'data.js').write_text('window.WORLD = '+json.dumps(dict(areas=areas,rooms=rooms,verbs=sorted(verbs.values(),key=lambda x:x['base']),rules=rules),ensure_ascii=False)+';\n',encoding='utf8')
print(len(areas),len(rooms),sum(len(x['words']) for x in rooms),len(verbs),len(rules))
