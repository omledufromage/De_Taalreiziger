"""Deterministically generate 1536 connected rooms from authored thematic curricula.
No external modules or AI services are required.
"""
import json
from pathlib import Path
ROOT=Path(__file__).parent
previous=json.loads((ROOT/'base_world_v1.json').read_text(encoding='utf8'))
# Each region: name, CEFR, broad topic, grammar focus, four authored subtopics.
# Data for legacy themes is retained and new subtopics complement them.
additions=[
('Eten en Boodschappen','A1','Voeding, supermarkt, koken','tegenwoordige tijd; hoeveelheden',[
 ('Groenten en fruit','de appel|apple;de peer|pear;de wortel|carrot;de ui|onion;de tomaat|tomato;de komkommer|cucumber;de paprika|pepper;de aardappel|potato;de druif|grape;de aardbei|strawberry','kopen'),
 ('Brood en zuivel','het brood|bread;de boter|butter;de melk|milk;de kaas|cheese;het ei|egg;de yoghurt|yoghurt;de bakker|baker;de korst|crust;de boterham|slice of bread;het beleg|sandwich topping','eten'),
 ('De supermarkt','het winkelmandje|shopping basket;de winkelkar|shopping trolley;de kassa|checkout;de korting|discount;het etiket|label;de prijs|price;het rek|shelf;de verpakking|packaging;de kassabon|receipt;de voorraad|stock','betalen'),
 ('Aan tafel','het ontbijt|breakfast;de lunch|lunch;het avondeten|dinner;de kom|bowl;de vork|fork;de lepel|spoon;het servet|napkin;de smaak|taste;de honger|hunger;de dorst|thirst','drinken')]),
('Familie en Feesten','A1','Familie, relaties en feestdagen','bezittelijke voornaamwoorden',[
 ('Familiekring','de tante|aunt;de oom|uncle;de grootmoeder|grandmother;de grootvader|grandfather;de neef|cousin;de nicht|cousin;de schoonmoeder|mother-in-law;de partner|partner;de baby|baby;het gezin|household','hebben'),
 ('Verjaardagsfeest','de verjaardag|birthday;het cadeau|gift;de taart|cake;de kaars|candle;de uitnodiging|invitation;het feest|party;de gast|guest;de verrassing|surprise;de slinger|garland;het lied|song','geven'),
 ('Vriendschap','de vriend|friend;de vriendin|female friend;het vertrouwen|trust;de afspraak|meeting;het bezoek|visit;de hulp|help;de knuffel|hug;de glimlach|smile;de buur|neighbor;het gesprek|conversation','ontmoeten'),
 ('Tradities','de traditie|tradition;de feestdag|holiday;de optocht|parade;de gewoonte|custom;de nieuwjaarswens|new year wish;het familiefeest|family celebration;de viering|celebration;de vlag|flag;de herinnering|memory;het gebruik|custom','vertellen')]),
('Sport en Beweging','A2','Sport, lichaam en vrije tijd','imperatief; modale werkwoorden',[
 ('Sporthal','de bal|ball;het doel|goal;de wedstrijd|match;het team|team;de speler|player;de training|training;de scheidsrechter|referee;de score|score;de sporttas|gym bag;de ploeg|team','spelen'),
 ('Zwembad','het zwembad|swimming pool;de zwembroek|swimming trunks;het badpak|swimsuit;de handdoek|towel;de douche|shower;de kleedkamer|changing room;de baan|lane;de zwemles|swimming lesson;het water|water;de diepte|depth','kunnen'),
 ('Fietsen','de fiets|bike;de fietsbel|bicycle bell;het fietspad|cycle path;het slot|lock;de band|tyre;het stuur|handlebars;de helm|helmet;de rem|brake;de fietspomp|bicycle pump;de ketting|chain','rijden'),
 ('Wandelen en lopen','de wandeling|walk;de stap|step;de snelheid|speed;de adem|breath;de conditie|fitness;de route|route;de heuvel|hill;de helling|slope;de wandelschoen|hiking shoe;de pauze|break','wandelen')]),
('Weer en Seizoenen','A2','Weerberichten en seizoenen','toekomst; vergelijkingen',[
 ('Regen en wind','de regen|rain;de wind|wind;de bui|shower;de storm|storm;de wolk|cloud;de paraplu|umbrella;de plas|puddle;de bliksem|lightning;de donder|thunder;de regenboog|rainbow','komen'),
 ('Zomer','de zomer|summer;de zon|sun;de hitte|heat;de schaduw|shade;de zonnebril|sunglasses;de zonnecrème|sunscreen;de vakantie|holiday;het strand|beach;de temperatuur|temperature;het terras|terrace','zitten'),
 ('Winter','de winter|winter;de sneeuw|snow;het ijs|ice;de vorst|frost;de muts|hat;de sjaal|scarf;de handschoen|glove;de sneeuwman|snowman;de koude|cold;de verwarming|heating','staan'),
 ('Weerbericht','de voorspelling|forecast;de graad|degree;de neerslag|precipitation;de kans|chance;de windrichting|wind direction;de mist|fog;de lucht|sky;het klimaat|climate;de ochtend|morning;de avond|evening','weten')]),
('Digitale Wereld','A2','Telefoon, internet en privacy','scheidbare werkwoorden; perfectum',[
 ('Smartphone','de smartphone|smartphone;de batterij|battery;de oplader|charger;het scherm|screen;de app|app;de melding|notification;het contact|contact;het wachtwoord|password;de instellingen|settings;het netwerk|network','opslaan'),
 ('Computer','het toetsenbord|keyboard;de muis|mouse;het bestand|file;de map|folder;het document|document;de printer|printer;de schijf|disk;het programma|software;de computer|computer;het geheugen|memory','openen'),
 ('Online berichten','het bericht|message;de bijlage|attachment;de inbox|inbox;de afzender|sender;de ontvanger|recipient;de link|link;de foto|photo;de video|video;de e-mail|email;het gesprek|conversation','versturen'),
 ('Cyberveiligheid','de beveiliging|security;de toestemming|permission;de oplichting|scam;de privacy|privacy;de identiteit|identity;de waarschuwing|warning;de toegang|access;de bescherming|protection;de fraude|fraud;de back-up|backup','beschermen')]),
('Reizen en Verblijf','B1','Op reis, hotel en reserveringen','bijzinnen; verleden tijden',[
 ('Luchthaven','de luchthaven|airport;de vlucht|flight;de gate|gate;de bagage|luggage;de instapkaart|boarding pass;de veiligheidscontrole|security check;de douane|customs;de aankomst|arrival;het vertrek|departure;de overstap|transfer','vertrekken'),
 ('Hotel','de receptie|reception;de boeking|booking;de kamer|room;de sleutelkaart|keycard;het ontbijt|breakfast;de verdieping|floor;de lift|lift;het verblijf|stay;de gast|guest;de reservering|reservation','bestellen'),
 ('Openbaar vervoer','de tram|tram;de metro|metro;de bus|bus;de overstap|transfer;de halte|stop;de verbinding|connection;de vertraging|delay;het abonnement|pass;de conducteur|conductor;de dienstregeling|timetable','rijden'),
 ('Toeristische dienst','de bezienswaardigheid|sight;de gids|guide;de wandeling|walk;de kaart|map;de rondleiding|guided tour;de tentoonstelling|exhibition;de inkomprijs|admission price;het erfgoed|heritage;de brochure|brochure;de openingstijd|opening time','vragen')]),
('Wonen en Verhuizen','B1','Huisvesting en buren','bijzinnen; conditionele zinnen',[
 ('Huurcontract','de huur|rent;de verhuurder|landlord;de huurder|tenant;het contract|contract;de waarborg|deposit;de opzeg|notice;de afspraak|appointment;de handtekening|signature;de sleutel|key;de plaatsbeschrijving|property inspection report','ondertekenen'),
 ('Verhuizen','de verhuisdoos|moving box;de verhuiswagen|moving van;het adres|address;de kast|wardrobe;de trap|stairs;de lift|lift;het meubel|piece of furniture;de verhuizing|move;de verhuisfirma|moving company;de planning|planning','verhuizen'),
 ('Herstellingen','de kraan|tap;de lekkage|leak;de boiler|boiler;de verwarming|heating;de stopcontact|electric socket;de zekering|fuse;de loodgieter|plumber;de elektricien|electrician;de herstelling|repair;de storing|malfunction','herstellen'),
 ('Burenoverleg','de buren|neighbors;de overlast|nuisance;het lawaai|noise;de afspraak|agreement;het reglement|regulation;de gemeenschappelijke ruimte|shared area;de vergadering|meeting;de melding|report;de oplossing|solution;de bemiddeling|mediation','bespreken')]),
('Kunsten en Cultuur','B1','Kunst, film, theater en muziek','perfectum; meningen formuleren',[
 ('Museum','het schilderij|painting;het beeldhouwwerk|sculpture;de zaal|room;de kunstenaar|artist;de tentoonstelling|exhibition;de collectie|collection;de audiogids|audio guide;het kunstwerk|artwork;het museum|museum;het ticket|ticket','zien'),
 ('Theater','het toneel|stage;de acteur|actor;de actrice|actress;de voorstelling|performance;het publiek|audience;het applaus|applause;het gordijn|curtain;de scène|scene;het stuk|play;de regisseur|director','spelen'),
 ('Concertgebouw','de partituur|score;de dirigent|conductor;het orkest|orchestra;de solist|soloist;de klank|sound;het instrument|instrument;de pauze|intermission;de melodie|melody;het tempo|tempo;de repetitie|rehearsal','luisteren'),
 ('Bioscoop','de film|film;de trailer|trailer;de ondertiteling|subtitle;het genre|genre;de hoofdrol|leading role;de vertoning|screening;het scherm|screen;de scène|scene;de recensie|review;de bioscoop|cinema','vertellen')]),
('Kinderen en Onderwijs','B1','Opgroeien, onderwijs en gezin','bijzinnen; adviezen',[
 ('Kinderopvang','de crèche|daycare;de begeleider|caregiver;het dutje|nap;de luier|diaper;het speelgoed|toy;de maaltijd|meal;het ophalen|pickup;de opvang|care;de inschrijving|registration;de wenperiode|settling-in period','helpen'),
 ('Kleuterschool','de kleuter|preschooler;de juf|teacher;de kring|circle time;de klas|classroom;de rugzak|backpack;het knutselwerk|craft;het liedje|song;de speelplaats|playground;de tekening|drawing;de knutseltafel|craft table','leren'),
 ('Oudercontact','het oudercontact|parent-teacher meeting;de vooruitgang|progress;de ontwikkeling|development;de moeilijkheid|difficulty;de aandacht|attention;de observatie|observation;het gedrag|behavior;het advies|advice;de afspraak|appointment;de ondersteuning|support','bespreken'),
 ('Huiswerkhoek','het huiswerk|homework;de oefening|exercise;de verbetering|correction;het antwoord|answer;de uitleg|explanation;het schrift|notebook;de les|lesson;de herhaling|repetition;de toets|test;de planning|schedule','oefenen')]),
('Geld en Consument','B1','Kopen, betalen en klachten','conditioneel; formele taal',[
 ('Verzekering','de polis|policy;de premie|premium;de schade|damage;de aangifte|claim;de dekking|coverage;het risico|risk;de vergoeding|compensation;de verzekeraar|insurer;het bewijs|proof;de uitsluiting|exclusion','verklaren'),
 ('Consumentenrecht','de garantie|warranty;het aankoopbewijs|proof of purchase;de klacht|complaint;de retour|return;de herstelling|repair;de vervanging|replacement;de klantendienst|customer service;de overeenkomst|agreement;de terugbetaling|refund;de termijn|deadline','terugbrengen'),
 ('Budget','de inkomsten|income;de uitgaven|expenses;het budget|budget;de besparing|saving;de rekening|bill;het saldo|balance;de rente|interest;de lening|loan;het spaargeld|savings;de schuld|debt','betalen'),
 ('Belastingen','de belasting|tax;de aangifte|declaration;de aftrek|deduction;de bijdrage|contribution;het inkomen|income;de zelfstandige|self-employed person;de onderneming|company;de factuur|invoice;de ontvangst|receipt;de termijn|deadline','invullen')]),
('Natuur en Wetenschap','B2','Onderzoek, duurzaamheid en techniek','passief; nominalisatie',[
 ('Laboratorium','de proef|experiment;de hypothese|hypothesis;de meetfout|measurement error;het resultaat|result;de steekproef|sample;de variabele|variable;de waarneming|observation;het bewijs|evidence;de methode|method;de conclusie|conclusion','onderzoeken'),
 ('Energielab','de warmtepomp|heat pump;de isolatie|insulation;de elektriciteit|electricity;het zonnepaneel|solar panel;de uitstoot|emission;de efficiëntie|efficiency;de brandstof|fuel;het verbruik|consumption;de batterij|battery;het rendement|yield','verminderen'),
 ('Ecologie','de biodiversiteit|biodiversity;de soort|species;het leefgebied|habitat;de bedreiging|threat;de bescherming|protection;de voedselketen|food chain;het evenwicht|balance;de populatie|population;de verspreiding|distribution;de omgeving|environment','beschermen'),
 ('Techniek','het toestel|device;de installatie|installation;de storing|failure;de schakelaar|switch;de spanning|voltage;de verbinding|connection;de sensor|sensor;de druk|pressure;de werking|operation;het onderhoud|maintenance','herstellen')]),
('Recht en Samenleving','B2','Recht, overleg en burgerschap','indirecte rede; passief',[
 ('Burgerzaken','het burgerschap|citizenship;de gemeente|municipality;de aanvraag|application;het bewijs|proof;de vergunning|permit;de verplichting|obligation;het recht|right;de procedure|procedure;de dienst|service;het dossier|file','aanvragen'),
 ('Bemiddeling','de bemiddeling|mediation;het meningsverschil|disagreement;het standpunt|viewpoint;het compromis|compromise;de afspraak|agreement;de oplossing|solution;de betrokkenen|people involved;de klacht|complaint;het overleg|consultation;de verzoening|reconciliation','bespreken'),
 ('Gemeenteraad','de gemeenteraad|municipal council;het besluit|decision;de stemming|vote;het voorstel|proposal;de meerderheid|majority;de minderheid|minority;het beleid|policy;de openbare ruimte|public space;het debat|debate;de begroting|budget','stemmen'),
 ('Verantwoordelijkheid','de aansprakelijkheid|liability;de verantwoordelijkheid|responsibility;de wet|law;het toezicht|oversight;de bevoegdheid|competence;de maatregel|measure;de veiligheid|safety;het gevolg|consequence;de overtreding|violation;de sanctie|sanction','verklaren')]),
('Opinie en Argumentatie','B2','Debat, abstracte teksten en redeneren','concessie; inversie; bijzinnen',[
 ('Redeneren','de stelling|claim;de premisse|premise;de gevolgtrekking|inference;het tegenargument|counterargument;de nuance|nuance;het voorbehoud|reservation;de aanname|assumption;het bewijs|evidence;het verschil|difference;de samenhang|coherence','begrijpen'),
 ('Perspectieven','het perspectief|perspective;de overtuiging|belief;de interpretatie|interpretation;de voorkeur|preference;de tegenstelling|contrast;de overeenkomst|similarity;de context|context;het standpunt|position;de ervaring|experience;de overweging|consideration','overtuigen'),
 ('Discussie','de uitspraak|statement;de interruptie|interruption;het overleg|discussion;de kritiek|criticism;de reactie|response;de toelichting|explanation;de consensus|consensus;de twijfel|doubt;de vraagstelling|question formulation;de argumentatie|argumentation','bespreken'),
 ('Conclusies','de samenvatting|summary;de conclusie|conclusion;het besluit|conclusion;het verband|connection;het gevolg|consequence;de uitzondering|exception;de regel|rule;de voorwaarde|condition;het voorbeeld|example;de afweging|weighing','verklaren')]),
('Taal en Literatuur','C1','Nuance, idiomatiek en literatuur','stijlregister; indirecte rede',[
 ('Vertaalatelier','de vertaling|translation;de brontekst|source text;de doeltaal|target language;de betekenis|meaning;de nuance|nuance;de uitdrukking|expression;het register|register;het synoniem|synonym;de woordkeuze|word choice;de formulering|formulation','vertalen'),
 ('Romanzaal','de vertelling|narrative;de roman|novel;de verteller|narrator;het perspectief|perspective;het personage|character;de verhaallijn|storyline;de metafoor|metaphor;het motief|motif;de spanning|tension;de stijl|style','lezen'),
 ('Taalonderzoek','de taalvariatie|language variation;de uitspraak|pronunciation;het dialect|dialect;de tussentaal|colloquial intermediate variety;de standaardtaal|standard language;de leenwoord|loanword;het idioom|idiom;de zinsbouw|sentence structure;de klemtoon|stress;de betekenisverschuiving|semantic shift','onderzoeken'),
 ('Schrijfatelier','de alinea|paragraph;de inleiding|introduction;de kern|main body;het slot|ending;de redactie|editing;de herziening|revision;de toon|tone;de formulering|wording;de samenhang|coherence;de stijlfiguur|figure of speech','schrijven')]),
('Geschiedenis en Erfgoed','C1','Tijd, bronnen en maatschappelijke verandering','voltooid verleden tijd; passief',[
 ('Stadsarchief','het archief|archive;de bron|source;het handschrift|manuscript;de oorkonde|charter;de datering|dating;de getuigenis|testimony;het document|document;het erfgoed|heritage;de inventaris|inventory;de collectie|collection','onderzoeken'),
 ('Historische straat','de gevel|facade;het monument|monument;de restauratie|restoration;de architectuur|architecture;het bouwjaar|construction year;het tijdperk|era;de ambachtsman|craftsman;de nijverheid|industry;de handelsroute|trade route;het stadsbeeld|cityscape','vertellen'),
 ('Migratiemuseum','de migratie|migration;de afkomst|origin;de gemeenschap|community;de integratie|integration;de herinnering|memory;de identiteit|identity;de getuigenis|testimony;het verleden|past;de generatie|generation;de diversiteit|diversity','begrijpen'),
 ('Tijdlijn','de omwenteling|upheaval;de gebeurtenis|event;de oorzaak|cause;het gevolg|consequence;de continuïteit|continuity;de verandering|change;de hervorming|reform;de periode|period;de invloed|influence;de ontwikkeling|development','verklaren')]),
]
# Extra accurate forms, especially separable verbs; only listed forms appear in quizzes.
extra_verbs={
'beschermen':('bescherm','beschermde','beschermd'),'ondertekenen':('onderteken','ondertekende','ondertekend'),
'verhuizen':('verhuis','verhuisde','verhuisd'),'herstellen':('herstel','herstelde','hersteld'),
'bespreken':('bespreek','besprak','besproken'),'luisteren':('luister','luisterde','geluisterd'),
'oefenen':('oefen','oefende','geoefend'),'terugbrengen':('breng terug','bracht terug','teruggebracht'),
'aanvragen':('vraag aan','vroeg aan','aangevraagd'),'stemmen':('stem','stemde','gestemd'),
}
# 4 authored districts for original 10 topics, extending their initial 3 seed rooms.
legacy_fourth=[
 ('Post en buren','de brievenbus|mailbox;de postbode|mail carrier;de brief|letter;het pakket|parcel;het adres|address;de afzender|sender;de ontvanger|recipient;de postzegel|stamp;het bericht|message;de afspraak|appointment','versturen'),
 ('Textiel en verzorging','de wasmachine|washing machine;het wasmiddel|detergent;de wasmand|laundry basket;de strijkplank|ironing board;de rits|zip;de knoop|button;de maat|size;de stof|fabric;de vlek|stain;de kleermaker|tailor','passen'),
 ('Badkamer en poetsen','de douche|shower;de kraan|tap;de handdoek|towel;de spiegel|mirror;de zeep|soap;de tandenborstel|toothbrush;de tandpasta|toothpaste;de wasbak|sink;het toilet|toilet;de emmer|bucket','openen'),
 ('Rijbewijs en verkeer','het rijbewijs|driving licence;de richtingaanwijzer|indicator;de parkeerplaats|parking place;de verkeersregel|traffic rule;de snelheid|speed;de kruising|crossing;het stopbord|stop sign;de rem|brake;de gordel|seat belt;het kruispunt|intersection','rijden'),
 ('Eerste hulp','de pleister|plaster;het verband|bandage;de bloeding|bleeding;de hartslag|heartbeat;de borstcompressie|chest compression;de reanimatie|CPR;het bewustzijn|consciousness;de ademhaling|breathing;de nood|emergency;de hulpverlener|first-aider','helpen'),
 ('Taal en examens','de uitspraak|pronunciation;de grammatica|grammar;het werkwoord|verb;de verleden tijd|past tense;de herhaling|revision;de toets|test;de verbetering|correction;de oefening|exercise;de vertaling|translation;de woordenschat|vocabulary','vertalen'),
 ('Sollicitatie','de sollicitatie|job application;het cv|CV;het gesprek|interview;de vacature|vacancy;de ervaring|experience;de vaardigheid|skill;de werkplek|workplace;de opleiding|training;het contract|contract;het loon|salary','werken'),
 ('Dieren en planten','de bij|bee;de vlinder|butterfly;de eekhoorn|squirrel;de vogel|bird;de plant|plant;de bloesem|blossom;de vrucht|fruit;de stam|trunk;het nest|nest;het leefgebied|habitat','wandelen'),
 ('Radio en televisie','de uitzending|broadcast;de omroep|broadcaster;het interview|interview;de reportage|reportage;de redactie|editorial office;de luisteraar|listener;de kijker|viewer;de microfoon|microphone;het scherm|screen;de journalist|journalist','berichten'),
 ('Beslissingen en plannen','de keuze|choice;het voorstel|proposal;het besluit|decision;de afweging|weighing;het plan|plan;de bedoeling|intention;de verwachting|expectation;de voorwaarde|condition;de mogelijkheid|possibility;de onzekerheid|uncertainty','begrijpen'),
]
# Upgrade Belgian spelling / typos and language-specific nuance in supplied lexicon.
fixes={'de stopcontact':'het stopcontact','de leenwoord':'het leenwoord'}
for n,l,t,g,subs in additions:
    assert len(subs)==4
levels=['A1','A2','B1','B2','C1']
regions=[]
for i,seed in enumerate(previous['areas']):
    originals=[r for r in previous['rooms'] if r['area']==i]
    units=[]
    for room in originals:
        units.append((room['name'], ';'.join(w['nl']+'|'+w['en'] for w in room['words']),room['verb']['base']))
    units.append(legacy_fourth[i])
    regions.append((seed['name'],seed['level'],seed['theme'],seed['grammar'],units))
regions+=additions
# every district 16 rooms on a 4x4 grid. Regional gateways connect district 0..3, region gateways connect 0..23.
room_stages=[
('De toegangspoort','Je komt aan en zoekt de juiste ingang.'),
('De infobalie','Een medewerker geeft uitleg over de plek.'),
('De wachtruimte','Je wacht op je beurt en luistert naar een gesprek.'),
('De zijgang','Een bord wijst de weg naar een volgende ruimte.'),
('De oefenhoek','Je ontdekt een opdracht om een woord te gebruiken.'),
('De werktafel','Op een werktafel liggen enkele voorwerpen.'),
('Het loket','Je stelt een vraag en krijgt een duidelijk antwoord.'),
('De binnenplaats','Hier ontmoet je iemand uit de buurt.'),
('De leeshoek','Je leest een korte aanwijzing in het Nederlands.'),
('Het magazijn','Er staan rekken met spullen die je kunt benoemen.'),
('De ontmoetingsplek','Twee bezoekers bespreken een praktisch probleem.'),
('De doorgang','Een gang leidt je verder door de wijk.'),
('De kleine zaal','Hier staat een bord met lokale regels.'),
('Het oefenlokaal','Je oefent nieuwe werkwoordsvormen.'),
('De adviesbalie','Je krijgt een tip voor een volgende opdracht.'),
('De uitkijkpost','Je bekijkt de wijk voordat je verder reist.'),
]
npc_names=['Mevrouw Peeters','Mijnheer Janssens','Noor','Milan','Lotte','Yassin','Emma','Bram','Lina','Kobe','Fatima','Mats','Julie','Hanne','Sam','Nora']
equipment=[('de regenjas','raincoat','jas'),('de warme jas','warm coat','jas'),('de wollen trui','woollen jumper','bovenkleding'),('het hemd','shirt','bovenkleding'),('de broek','trousers','broek'),('de rok','skirt','broek'),('de wandelschoenen','walking shoes','schoenen'),('de laarzen','boots','schoenen'),('de sneakers','trainers','schoenen'),('de sokken','socks','sokken'),('de muts','beanie','hoofd'),('de hoed','hat','hoofd'),('de fietshelm','bicycle helmet','hoofd'),('de sjaal','scarf','accessoire'),('de handschoenen','gloves','handen'),('de riem','belt','accessoire'),('de zonnebril','sunglasses','accessoire'),('de rugzak','backpack','tas'),('de handtas','handbag','tas'),('de schort','apron','bovenkleding'),('het reflectievest','reflective vest','bovenkleding'),('de veiligheidsbril','safety goggles','accessoire'),('het mondmasker','face mask','accessoire'),('de pyjama','pyjamas','bovenkleding'),('het uniform','uniform','bovenkleding'),('de badjas','dressing gown','jas'),('de sportschoenen','trainers','schoenen'),('het sportshirt','sports shirt','bovenkleding'),('de portefeuille','wallet','accessoire'),('de paraplu','umbrella','handen'),('de laptoptas','laptop bag','tas'),('de boodschappentas','shopping bag','tas')]
# gateway equipment slots determined by the authored item, usable in every region.
verbmap={v['base']:v for v in previous['verbs']}
verbmap.update({b:dict(base=b,present=p,past=im,participle=pp) for b,(p,im,pp) in extra_verbs.items()})
areas=[];districts=[];rooms=[]
for ai,(region,lev,theme,grammar,subs) in enumerate(regions):
    aid=f'a{ai}';aids=[];arearooms=[]
    for di,(subname,raw,verblemma) in enumerate(subs):
        did=f'd{ai}_{di}';aids.append(did);ids=[]
        vocab=[]
        for pair in raw.split(';'):
            w,en=pair.split('|',1);w=fixes.get(w,w);vocab.append({'nl':w,'en':en})
        assert len(vocab)>=8 and verblemma in verbmap,(region,subname,verblemma)
        for pos,(site,scene) in enumerate(room_stages):
            ri=pos//4;ci=pos%4; rid=f'r{ai}_{di}_{pos}';ids.append(rid);arearooms.append(rid)
            word1=vocab[(pos*3)%len(vocab)];word2=vocab[(pos*3+1)%len(vocab)];word3=vocab[(pos*3+2)%len(vocab)]
            itemv=vocab[(pos*3+2)%len(vocab)]
            # equipment at each gateway; other rooms offer tangible context object.
            if pos==0:
                nl,en,slot=equipment[(ai*4+di)%len(equipment)]
            else: nl,en,slot=itemv['nl'],itemv['en'],'voorwerp'
            exits={}
            if ri>0:exits['noord']=f'r{ai}_{di}_{pos-4}'
            if ri<3:exits['zuid']=f'r{ai}_{di}_{pos+4}'
            if ci>0:exits['west']=f'r{ai}_{di}_{pos-1}'
            if ci<3:exits['oost']=f'r{ai}_{di}_{pos+1}'
            if pos==0:
                if di>0:exits['vorige wijk']=f'r{ai}_{di-1}_0'
                if di<3:exits['volgende wijk']=f'r{ai}_{di+1}_0'
                if di==0 and ai>0:exits['vorige regio']=f'r{ai-1}_0_0'
                if di==0 and ai<len(regions)-1:exits['volgende regio']=f'r{ai+1}_0_0'
            # distinct situational prompts, nouns and verbs in every room
            intro=f'{scene} Je bent in {subname.lower()}, in de regio {region}. Je ziet {word1["nl"]} en {word2["nl"]}. '
            if lev=='A1':intro+='De medewerker zegt: "Kijk eens goed rond. Wat heb je nodig?"'
            elif lev=='A2':intro+='De medewerker vraagt wat je gisteren hebt gedaan en wat je vandaag wilt doen.'
            elif lev=='B1':intro+='Een bezoeker legt uit waarom een afspraak of beslissing belangrijk is.'
            elif lev=='B2':intro+='De medewerkers bespreken verschillende mogelijkheden en hun gevolgen.'
            else:intro+='Een deskundige bespreekt nuances in de formulering en onderliggende aannames.'
            quests=[dict(id='find_'+rid,title='Onderzoek en verzamel',description=f'Zoek {nl} en neem het mee.'),dict(id='study_'+rid,title='Taaluitdaging',description='Beantwoord drie woordenschat- of vervoegingsvragen correct.')]
            rooms.append(dict(id=rid,area=ai,district=did,pos=pos,name=f'{site} — {subname}',level=lev,theme=subname,grammar=grammar,words=vocab,verb=verbmap[verblemma],item=dict(id='item_'+rid,nl=nl,en=en,slot=slot),npc=npc_names[pos],intro=intro,focus=[word1,word2,word3],exits=exits,quests=quests))
        districts.append(dict(id=did,area=ai,name=subname,level=lev,grammar=grammar,rooms=ids,hub=ids[0]))
    areas.append(dict(id=ai,name=region,level=lev,theme=theme,grammar=grammar,districts=aids,rooms=arearooms,hub=arearooms[0]))
# migration: preserve former room progress by landing users in corresponding expanded districts and matching collected objects
rules=previous['rules']+[
 ['A1','Persoonlijke voornaamwoorden','Ik, jij/je, u, hij, zij/ze, het, wij/we, jullie, zij/ze. U is beleefd; ge/gij kan je in Vlaanderen informeel horen.'],
 ['A1','Bezittelijke voornaamwoorden','mijn jas, jouw boek, uw adres, zijn fiets, haar sleutel, ons huis, onze wijk, jullie les, hun auto.'],
 ['A2','Tijdsuitdrukkingen','Gisteren ging ik; vandaag ga ik; morgen zal ik gaan. Eerst ..., daarna ..., ten slotte ... .'],
 ['A2','Imperfectum versus perfectum','Vertel een achtergrondverhaal met imperfectum: het regende. Voor afgeronde gebeurtenissen in gesprek vaak perfectum: ik heb gebeld. Beide zijn contextafhankelijk.'],
 ['B1','Relatieve bijzinnen','De vrouw die hier werkt, helpt ons. Het boek dat ik heb gelezen, is interessant.'],
 ['B1','Werkwoordclusters','Ik heb willen komen. Hij zou kunnen helpen. De volgorde van werkwoorden in bijzinnen kan variëren.'],
 ['B2','Concessie','Hoewel het regende, gingen we wandelen. Ondanks de regen gingen we toch wandelen.'],
 ['C1','Stijlregister','Kies informeel, neutraal of formeel afhankelijk van de context. Spreektaal kan afwijken van standaardtaal.'],
 ['C1','Indirecte rede','Hij zei dat hij geen tijd had. Zij beweerde dat de vergadering al begonnen was.'],
 ['C1','Nuance en modaliteit','Het zou kunnen dat ... ; vermoedelijk ... ; voor zover bekend ... ; naar alle waarschijnlijkheid ... .']]
W={'title':'De Taalreiziger','version':2,'areas':areas,'districts':districts,'rooms':rooms,'verbs':sorted(verbmap.values(),key=lambda x:x['base']),'rules':rules,'legacyCount':len(previous['rooms'])}
(ROOT/'data.js').write_text('window.WORLD = '+json.dumps(W,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf8')
(ROOT/'core_world_manifest.json').write_text(json.dumps({'regions':len(areas),'subregions':len(districts),'rooms':len(rooms),'objectives':len(rooms)*2+len(districts)+len(areas),'verbs':len(verbmap),'rules':len(rules),'levels':{k:sum(r['level']==k for r in rooms) for k in levels}},indent=2),encoding='utf8')
print((ROOT/'core_world_manifest.json').read_text())
