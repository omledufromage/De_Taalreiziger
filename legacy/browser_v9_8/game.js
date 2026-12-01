'use strict';
const W=window.WORLD, STORY=window.STORY_DATA, ENCOUNTERS=window.ENCOUNTERS, SCHOOL_DATA=window.SCHOOL_DATA,$=id=>document.getElementById(id);
const roomMap=new Map(W.rooms.map(r=>[r.id,r])),districtMap=new Map(W.districts.map(d=>[d.id,d]));
const byId=id=>roomMap.get(id),districtOf=r=>districtMap.get(r.district),areaOf=r=>W.areas[r.area];
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const norm=s=>String(s||'').toLocaleLowerCase('nl-BE').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[.,!?;:]/g,'').trim().replace(/\s+/g,' ');
// Action-driven local calendar. Matches world_clock.py; no real-time timers.
const CLOCK_EPOCH=Date.UTC(2027,0,4);
const CLOCK_MONTHS=['januari','februari','maart','april','mei','juni','juli','augustus','september','oktober','november','december'];
const CLOCK_DAYS=['zondag','maandag','dinsdag','woensdag','donderdag','vrijdag','zaterdag'];
const CLOCK_WEATHER={winter:['helder','bewolkt','regenachtig','mistig','sneeuwachtig'],lente:['zonnig','bewolkt','regenachtig','winderig','mistig'],zomer:['zonnig','warm en zonnig','bewolkt','regenachtig','winderig'],herfst:['bewolkt','regenachtig','winderig','mistig','zonnig']};
const CLOCK_DESCRIPTIONS={helder:'De hemel is helder.',bewolkt:'Wolken bedekken de hemel.',regenachtig:'Het regent zacht.',mistig:'Er hangt mist over het landschap.',sneeuwachtig:'Er valt sneeuw.',zonnig:'De zon schijnt.','warm en zonnig':'De zon schijnt en het is warm.',winderig:'De wind waait stevig.',binnenklimaat:'Je bevindt je in een afgesloten omgeving met een geregeld binnenklimaat.'};
function cleanClock(c){return {day:Number.isInteger(c?.day)?Math.max(0,Math.min(100000,c.day)):0,minute:Number.isInteger(c?.minute)?Math.max(0,Math.min(1439,c.minute)):480}}
function clockAdvance(minutes){const c=cleanClock(state.worldClock),total=c.minute+Math.max(0,minutes);c.day=Math.min(100000,c.day+Math.floor(total/1440));c.minute=total%1440;state.worldClock=c;}
function clockWeather(area){const c=cleanClock(state.worldClock),d=new Date(CLOCK_EPOCH+c.day*86400000);const month=d.getUTCMonth()+1,season=month===12||month<=2?'winter':month<=5?'lente':month<=8?'zomer':'herfst',hour=Math.floor(c.minute/60),period=hour<6||hour>=22?'nacht':hour<12?'ochtend':hour<18?'middag':'avond';let kind=CLOCK_WEATHER[season][((c.day*17+Math.floor(c.minute/360)*31+Number(area)*13+7)%101)%5];if(Number(area)===25)kind='binnenklimaat';return {summary:`${CLOCK_DAYS[d.getUTCDay()]} ${d.getUTCDate()} ${CLOCK_MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}, ${String(hour).padStart(2,'0')}:${String(c.minute%60).padStart(2,'0')} · ${season} · ${period} · ${kind}`,description:CLOCK_DESCRIPTIONS[kind]};}

const SAVE='taalreiziger_save_v2'; // Legacy storage key retained for migration.
const SLOT_INDEX='taalreiziger_slots_v6', CURRENT_SLOT='taalreiziger_active_slot_v6';
const saveKey=id=>'taalreiziger_slot_v6_'+id;
const validSlot=id=>/^[a-z0-9_-]{1,35}$/.test(id);
const fresh=()=>({room:'r0_0_0',visited:['r0_0_0'],inventory:[],wear:{},done:[],score:{},attempted:0,correct:0,quizIndex:0,notes:[],storyStages:{},storyChoices:{},storyRewards:[],chapterRewards:[],encounterStages:{},encounterChoices:{},ending:null,schoolProgress:{},sentenceProgress:{},savedWords:[],magicSettings:{highlight:'off',help:'independent',nouns:true},worldClock:{day:0,minute:480},profile:{name:'',gender:'unspecified'},wilderness:{tips:true,thirst:0,hunger:0,turns:0,apples:0,water:0},promptMode:'standaard',acceptedQuests:[],trackedQuest:null});
const parseJSON=text=>{try{return JSON.parse(text)}catch(e){return null}};
const normalizeState=raw=>{
 if(!raw||typeof raw!=='object'||Array.isArray(raw)||typeof raw.room!=='string'||!byId(raw.room))throw Error('Ongeldige kamer of beschadigd opslagbestand.');
 const clean={...fresh(),...raw};
 for(const k of ['visited','inventory','done','notes','storyRewards','chapterRewards','savedWords','acceptedQuests'])clean[k]=Array.isArray(clean[k])?clean[k]:[];
 for(const k of ['score','wear','storyStages','storyChoices','encounterStages','encounterChoices','schoolProgress','sentenceProgress'])clean[k]=clean[k]&&typeof clean[k]==='object'&&!Array.isArray(clean[k])?clean[k]:{};
 clean.visited=clean.visited.filter(x=>typeof x==='string'&&!!byId(x));if(!clean.visited.includes(clean.room))clean.visited.push(clean.room);
 clean.magicSettings=clean.magicSettings&&typeof clean.magicSettings==='object'&&!Array.isArray(clean.magicSettings)?clean.magicSettings:{};
 clean.magicSettings.highlight=['off','tense','syntax'].includes(clean.magicSettings.highlight)?clean.magicSettings.highlight:'off';
 clean.magicSettings.help=['independent','guided','intensive'].includes(clean.magicSettings.help)?clean.magicSettings.help:'independent';
 clean.magicSettings.nouns=typeof clean.magicSettings.nouns==='boolean'?clean.magicSettings.nouns:true;
 clean.worldClock=cleanClock(clean.worldClock);
 clean.promptMode=['minimaal','standaard','uitgebreid','uit'].includes(clean.promptMode)?clean.promptMode:'standaard';
 clean.acceptedQuests=clean.acceptedQuests.filter(q=>typeof q==='string'&&W.rooms.some(r=>r.quests.some(x=>x.id===q))).slice(0,100);
 clean.trackedQuest=clean.acceptedQuests.includes(clean.trackedQuest)?clean.trackedQuest:null;
 clean.wilderness=clean.wilderness&&typeof clean.wilderness==='object'&&!Array.isArray(clean.wilderness)?clean.wilderness:{tips:true,thirst:0,hunger:0,turns:0,apples:0,water:0};
 for(const k of ['thirst','hunger','turns','apples','water'])clean.wilderness[k]=Number.isFinite(clean.wilderness[k])?Math.max(0,Math.min(99999,clean.wilderness[k])):0;
 clean.wilderness.tips=typeof clean.wilderness.tips==='boolean'?clean.wilderness.tips:true;
 clean.profile=clean.profile&&typeof clean.profile==='object'&&!Array.isArray(clean.profile)?clean.profile:{};
 clean.profile.name=typeof clean.profile.name==='string'?clean.profile.name.slice(0,60):'';
 clean.profile.gender=['female','male','nonbinary','unspecified'].includes(clean.profile.gender)?clean.profile.gender:'unspecified';
 for(const k of ['attempted','correct','quizIndex'])clean[k]=Number.isFinite(clean[k])?Math.max(0,clean[k]):0;
 return clean;
};
let slots=parseJSON(localStorage.getItem(SLOT_INDEX));
if(!Array.isArray(slots)||!slots.length){
 slots=[];
 const old=parseJSON(localStorage.getItem(SAVE));
 const v1=parseJSON(localStorage.getItem('taalreiziger_save_v1'));
 let first=null;
 if(old){try{first=normalizeState(old)}catch(e){/* do not overwrite malformed legacy save */}}
 else if(v1){first=fresh();const match=/^r(\d+)_(\d+)$/.exec(v1.room||'');if(match){const rid=`r${match[1]}_${match[2]}_0`;if(byId(rid)){first.room=rid;first.visited=[rid]}}first.attempted=v1.attempted||0;first.correct=v1.correct||0;}
 if(first){slots=[{id:'main',name:first.profile.name||'Hoofdavontuur'}];localStorage.setItem(saveKey('main'),JSON.stringify(first))}
 localStorage.setItem(SLOT_INDEX,JSON.stringify(slots));
}
slots=slots.filter(x=>x&&validSlot(x.id)&&typeof x.name==='string');
let activeSlot=localStorage.getItem(CURRENT_SLOT)||slots[0]?.id||'main';
if(slots.length&&!slots.some(x=>x.id===activeSlot))activeSlot=slots[0].id;
let state;
try{state=normalizeState(parseJSON(localStorage.getItem(saveKey(activeSlot))))}catch(e){state=fresh()}
const makeEnvelope=(data=state)=>({format:'de-taalreiziger-save',version:6,game:'De Taalreiziger',slot:activeSlot,savedAt:new Date().toISOString(),state:data});
const rememberSlots=()=>{localStorage.setItem(SLOT_INDEX,JSON.stringify(slots));localStorage.setItem(CURRENT_SLOT,activeSlot)};
const apiRequest=async(path,opts)=>{const r=await fetch('/api/saves/'+path,opts);if(!r.ok)throw Error('Serverfout '+r.status);return r.json()};
let backupStatus='Lokale browseropslag actief. Schijfback-ups worden bij wijzigingen bijgewerkt.';
const syncDisk=()=>apiRequest(encodeURIComponent(activeSlot),{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(makeEnvelope())}).then(()=>{backupStatus='Schijfback-up opgeslagen in saves/.'}).catch(()=>{backupStatus='Schijfback-up niet beschikbaar. Exporteer je voortgang als JSON.'});
const encounterMap=new Map(ENCOUNTERS.encounters.map(x=>[x.district,x]));
const encounterHere=()=>encounterMap.get(current().district);
const visited=()=>new Set(state.visited),done=()=>new Set(state.done),current=()=>byId(state.room);
let characterSelected=false;
let diskCharacters=[];
let schoolTopic=0,schoolLevel='A1',schoolFeedback='',schoolShowModel=false;
let sentenceMode='order', sentenceIndex=0, sentenceFeedback='', sentenceModel=false;
let writingHint='';let view='world',quiz=null,feedback='',verbSearch='',wordSearch='',mapRegion=0,atlasRegion=0,bagPage=0;
const log=[];
const mudHistory=[];let mudHistoryIndex=0;
function renderConsole(){const box=$('mud-response');if(!box)return;box.innerHTML=log.slice(-1).map(x=>'<p>'+esc(x)+'</p>').join('');box.hidden=log.length===0;}
const message=s=>{log.push(s);if(log.length>35)log.shift()};
const save=()=>{try{localStorage.setItem(saveKey(activeSlot),JSON.stringify(state));rememberSlots();void syncDisk()}catch(e){message('Opslaan mislukt. Exporteer je voortgang als JSON.')}};
const discover=rid=>{if(!state.visited.includes(rid))state.visited.push(rid)};
const mark=id=>{if(!state.done.includes(id))state.done.push(id)};
const districtDone=d=>d.rooms.every(id=>state.done.includes('find_'+id)&&state.done.includes('study_'+id));
const regionDone=a=>a.districts.every(id=>districtDone(districtMap.get(id)));
const totalObjectives=W.rooms.length*2+W.districts.length+W.areas.length;
const questCount=()=>state.done.length+W.districts.filter(districtDone).length+W.areas.filter(regionDone).length;
const levelTag=r=>`<span class="tag">${esc(r.level)} · ${esc(r.grammar)}</span>`;
const heading=()=>`<div class="card"><div class="split"><strong>${esc(areaOf(current()).name)}</strong><span class="tag">${esc(current().level)}</span></div><p class="muted">${esc(districtOf(current()).name)} · ${esc(current().theme)}</p></div>`;
// The same prompt and quest semantics are implemented in terminal.py.
const promptModes=['minimaal','standaard','uitgebreid','uit'];
const questById=id=>{for(const r of W.rooms){const q=r.quests.find(x=>x.id===id);if(q)return {q,r};}return null;};
const trackedTask=()=>questById(state.trackedQuest);
function questSummary(){const task=trackedTask();if(!task)return 'Geen opdracht';return (state.done.includes(task.q.id)?'✓ ':'')+task.q.title+' ('+task.r.name+')';}
function questAction(raw){
 const tokens=raw.trim().split(/\s+/),sub=norm(tokens[1]||'');
 if(!sub){const task=trackedTask();message(task?('Gevolgde opdracht: '+task.q.title+' — '+task.q.description+(state.done.includes(task.q.id)?' ✓ Voltooid':'')+'.'):'Geen gevolgde opdracht. Typ quest neem om een opdracht in deze kamer te aanvaarden.');return true;}
 if(sub==='lijst'){message(state.acceptedQuests.length?state.acceptedQuests.map((id,i)=>{const task=questById(id);return task?(i+1)+'. '+id+' — '+task.q.title+(state.done.includes(id)?' ✓':'')+(id===state.trackedQuest?' [GEVOLGD]':''):'';}).join(' | '):'Nog geen aanvaarde opdrachten. Typ quest neem.');return true;}
 if(sub==='neem'||sub==='aanvaard'){
  const r=current(),qs=r.quests.filter(q=>!state.done.includes(q.id));if(!qs.length){message('De opdrachten in deze kamer zijn al voltooid.');return true;}
  const wanted=tokens.slice(2).join(' '),q=qs.find(x=>norm(x.id)===norm(wanted))||qs[(wanted==='2'?1:0)]||qs[0];
  if(!state.acceptedQuests.includes(q.id))state.acceptedQuests.push(q.id);state.trackedQuest=q.id;save();message('Opdracht aanvaard en gevolgd: '+q.title+'. '+q.description);return true;
 }
 if(sub==='volg'){
  const selector=tokens.slice(2).join(' ');const id=state.acceptedQuests.find((id,i)=>id===selector||String(i+1)===selector);
  if(!id){message('Onbekende opdracht. Typ quest lijst en daarna quest volg <nummer>.');return true;}
  state.trackedQuest=id;save();message('Je volgt nu: '+questById(id).q.title);return true;
 }
 if(sub==='stop'){state.trackedQuest=null;save();message('Geen opdracht meer gevolgd; je aanvaarde opdrachten blijven bewaard.');return true;}
 message('Gebruik quest, quest neem [2], quest lijst, quest volg <nummer>, quest stop.');return true;
}
function renderPrompt(){const el=$('mud-status');if(!el)return;const mode=state.promptMode;if(mode==='uit'){el.textContent='';el.hidden=true;return;}el.hidden=false;
 const r=current(),c=cleanClock(state.worldClock),dt=new Date(CLOCK_EPOCH+c.day*86400000),w=clockWeather(r.area);
 const date=`${CLOCK_DAYS[dt.getUTCDay()].slice(0,2)} ${String(dt.getUTCDate()).padStart(2,'0')}/${String(dt.getUTCMonth()+1).padStart(2,'0')}/${dt.getUTCFullYear()}`;
 const hour=String(Math.floor(c.minute/60)).padStart(2,'0')+':'+String(c.minute%60).padStart(2,'0');
 const season=['winter','lente','zomer','herfst'].find(x=>w.summary.includes(' · '+x+' · '))||'';
 const weather=w.summary.split(' · ').at(-1);const dirs=roomExitDirections(r).map(d=>({noord:'N',zuid:'Z',oost:'O',west:'W'})[d]).join(' ');
 const danger=state.wilderness.thirst>=75?' ⚠':'';
 const first=mode==='minimaal'?`${hour} | ${weather} | ${dirs||'—'}`:`${date} ${hour} | ${season} | ${weather} | ${dirs||'—'}`;
 const second=`Dorst ${Math.round(state.wilderness.thirst)}%${danger} | Honger ${Math.round(state.wilderness.hunger)}% | Opdracht: ${questSummary()}`;
 const third=mode==='uitgebreid'?`Kamers ${state.visited.length}/${W.rooms.length} | Oefeningen ${state.correct}/${state.attempted} | Aangenomen ${state.acceptedQuests.length}`:'';
 el.replaceChildren(...[first,...(mode==='minimaal'?[]:[second]),...(third?[third]:[])].map(t=>{const span=document.createElement('div');span.textContent=t;return span;}));
}
function render(){
 if(!characterSelected)return;
 $('nav-context').textContent=view==='world'?'Lees · Praat · Verken':({practice:'Oefenen',encounters:'Gesprekken',sentences:'Zinnen bouwen',map:'Reizen',character:'Personage'}[view]||'Gereedschap');
 $('stats').textContent=`${state.visited.length}/${W.rooms.length} ontdekt · ${questCount()}/${totalObjectives} opdrachten · ${state.correct}/${state.attempted} goed`;
 $('areas').innerHTML=W.areas.map(a=>`<button class="area ${current().area===a.id?'active':''}" data-area="${a.id}"><strong>${esc(a.name)}</strong><small>${a.level} · ${a.districts.length} wijken · ${a.rooms.length} kamers</small></button>`).join('');
 document.querySelectorAll('#tabs button').forEach(b=>b.classList.toggle('active',b.dataset.view===view));
 const panels={geoatlas:renderGeographicAtlas,wildmap:renderWildernessMap,character:renderCharacter,create:renderCreate,world:renderWorld,map:renderMap,atlas:renderAtlas,quests:renderQuests,stories:renderStories,encounters:renderEncounters,school:renderSchool,sentences:renderSentences,bag:renderBag,practice:renderPractice,help:renderHelp,saves:renderSaves};
 $('view').innerHTML=panels[view]();
 renderConsole();renderPrompt();
}
function questHTML(q){const doneNow=state.done.includes(q.id);return `<div class="quest ${doneNow?'done':''}"><span>${doneNow?'✓':'○'}</span> <strong>${esc(q.title)}</strong><br><small class="muted">${esc(q.description)}</small></div>`}
// v8.3: Stable IDs, no world regeneration, no modification of the v6 save envelope.
const MAGIC_ITEMS=Object.freeze([
 {id:'magic_tijdamulet',name:'Het Tijdamulet',en:'Amulet of Time',slot:'hals',power:'tense',requirement:'Voltooi één kameroefening (3 juiste antwoorden).',ready:()=>state.done.some(x=>x.startsWith('study_'))},
 {id:'magic_vertalersring',name:'De Vertalersring',en:'Translator’s Ring',slot:'vinger',power:'vocabulary',requirement:'Bewaar 3 woorden in Mijn woorden.',ready:()=>state.savedWords.length>=3},
 {id:'magic_zinsbril',name:'De Zinsbril',en:'Spectacles of Syntax',slot:'ogen',power:'syntax',requirement:'Voltooi een zinsbouwoefening.',ready:()=>Object.values(state.sentenceProgress).some(x=>x&&Object.values(x).some(n=>typeof n==='number'&&n>0))},
 {id:'magic_schrijversveer',name:'De Schrijversveer',en:'Scribe’s Quill',slot:'hand',power:'writing',requirement:'Bezoek 12 verschillende kamers.',ready:()=>state.visited.length>=12},
 {id:'magic_geheugenmantel',name:'De Geheugenmantel',en:'Cloak of Memory',slot:'rug',power:'memory',requirement:'Bewaar 8 woorden én voltooi 3 kameroefeningen.',ready:()=>state.savedWords.length>=8&&state.done.filter(x=>x.startsWith('study_')).length>=3},
 {id:'magic_geleerdenmonocle',name:'De Geleerdenmonocle',en:'Scholar’s Monocle',slot:'accessoire',power:'technical',requirement:'Bezoek een kamer in de regio Wiskunde & statistiek.',ready:()=>state.visited.some(id=>byId(id)?.area===32)}
]);
const magicById=id=>MAGIC_ITEMS.find(x=>x.id===id);
const hasMagic=id=>state.inventory.includes(id);
const magicEquipped=id=>state.wear[magicById(id)?.slot]===id&&hasMagic(id);
const powerOn=power=>MAGIC_ITEMS.some(i=>i.power===power&&magicEquipped(i.id));
const activeHighlight=()=>state.magicSettings.highlight==='tense'&&powerOn('tense')?'tense':state.magicSettings.highlight==='syntax'&&powerOn('syntax')?'syntax':'off';
function collectMagic(id){const item=magicById(id);if(!item||hasMagic(id)||!item.ready())return;state.inventory.push(item.id);message('Magisch voorwerp gevonden: '+item.name+'. Open Uitrusting om het te dragen.');save()}
function unequipMagic(id){const item=magicById(id);if(!item||state.wear[item.slot]!==id)return;delete state.wear[item.slot];if(item.power==='tense'&&state.magicSettings.highlight==='tense'||item.power==='syntax'&&state.magicSettings.highlight==='syntax')state.magicSettings.highlight='off';save()}
function adjustMagic(name,value){if(name==='highlight'&&['off','tense','syntax'].includes(value)){state.magicSettings.highlight=value==='tense'&&!powerOn('tense')||value==='syntax'&&!powerOn('syntax')?'off':value;}if(name==='help'&&['independent','guided','intensive'].includes(value))state.magicSettings.help=value;save()}
// Single annotation layer. No equipment effect may modify source text or saved strings.
const smallTenses=Object.freeze({ben:'present',bent:'present',is:'present',zijn:'present',heb:'present',hebt:'present',heeft:'present',hebben:'present',ga:'present',gaat:'present',gaan:'present',was:'past',waren:'past',ging:'past',gingen:'past',had:'past',hadden:'past',kon:'past',konden:'past',zal:'future',zullen:'future',zou:'conditional',zouden:'conditional'});
const syntaxMarks=Object.freeze({omdat:'subclause',terwijl:'subclause',hoewel:'subclause',nadat:'subclause',voordat:'subclause',wanneer:'subclause',dat:'subclause',als:'subclause',tenzij:'subclause',of:'subclause'});
const nounLexicon=window.NOUN_LEXICON||{};
const nounMode=()=>state.magicSettings.nouns!==false;
// Conservative Dutch noun recognition shared in principle with terminal.py.
// Highlight only when contextual evidence supports NOUN use. The lexicon is not a POS tagger.
const nounDeterminers=new Set(['de','het','een','die','deze','dit','dat','mijn','jouw','je','zijn','haar','onze','ons','uw','hun','geen','elk','elke','ieder','iedere','sommige','veel','weinig','alle','beide','zulke','zo’n']);
const nounAdjectives=new Set(['grote','kleine','oude','nieuwe','mooie','rode','groene','blauwe','witte','zwarte','hoge','lage','lange','korte','jonge','belangrijke','drukke','rustige','brede','smalle','houten','stenen','warme','koude','eerste','tweede','derde','lokale','verschillende','bijzondere','bekende','onbekende','andere','enkele','vele','goede','slechte','sterke','zwakke','snelle','langzame','gezellige','donkere','lichte','rijpe','gewone']);
const nonNounHomographs=new Set(['bij','meer','weg','weer','werk','vraag','vragen','eten','licht','pad','was','zijn','haar','ons','morgen','vroeg','laat','recht','links','rechts','open','dicht','goed','fout','voor','onder','tussen','over','rond','langs','binnen','buiten']);
const nounBlockers=new Set(['ik','jij','je','hij','zij','ze','wij','we','jullie','u','men','er','hier','daar','niet','nooit','al','nog','heel','erg','ook','net','wel','zou','zouden','kan','kunnen','kon','konden','moet','moeten','mag','mogen','wil','willen','zal','zullen','heb','hebt','heeft','hebben','had','hadden','ben','bent','is','zijn','was','waren','word','wordt','worden','werd','werden','te']);
function nounTokenDecision(words,i,lexicon=nounLexicon){
 const key=words[i].toLocaleLowerCase('nl'),entry=lexicon[key];if(!entry)return null;
 const prev=(i?words[i-1]:'').toLocaleLowerCase('nl');
 const prev2=(i>1?words[i-2]:'').toLocaleLowerCase('nl');
 const prev3=(i>2?words[i-3]:'').toLocaleLowerCase('nl');
 const next=(i+1<words.length?words[i+1]:'').toLocaleLowerCase('nl');
 const determiner=nounDeterminers.has(prev)||nounAdjectives.has(prev)&&nounDeterminers.has(prev2)||nounAdjectives.has(prev)&&nounAdjectives.has(prev2)&&nounDeterminers.has(prev3);
 // Exclude likely verb/auxiliary positions even if a homograph is listed in the noun lexicon.
 if(!determiner&&(entry.contextRequired||nonNounHomographs.has(key)||nounBlockers.has(prev)||nounBlockers.has(key)))return null;
 // 'bij' is a preposition in 'bij de fontein' and a noun in 'de bij'.
 // In 'de bij' an explicit determiner overrides the homograph restriction.
 if(!determiner&&next==='te')return null;
 const article=entry.alternativeArticle&&prev===entry.alternativeArticle?entry.alternativeArticle:entry.article;
 return {...entry,article};
}
function annotateDutch(raw){
 const mode=activeHighlight(),rawText=String(raw);
 const pieces=rawText.split(/([\p{L}]+(?:['’][\p{L}]+)?)/u),out=[];
 const wordPieces=[],words=[];
 for(let i=0;i<pieces.length;i++)if(/^[\p{L}]+(?:['’][\p{L}]+)?$/u.test(pieces[i])){wordPieces.push(i);words.push(pieces[i]);}
 const positions=new Map(wordPieces.map((pos,i)=>[pos,i]));
 for(let i=0;i<pieces.length;i++){
  const token=pieces[i];if(!positions.has(i)){out.push(esc(token));continue;}
  const wi=positions.get(i),key=norm(token),n=nounMode()?nounTokenDecision(words,wi):null;
  let cls='',label='';
  if(mode==='tense'){
   const mapped=smallTenses[key],matches=readerVerbs?.get(key)||[];
   if(mapped){cls='gram-'+mapped;label='Bekende werkwoordsvorm — context controleren';}
   else if(matches.length===1){const m=matches[0];if(m.label.includes('onvoltooid'))cls='gram-past';else if(m.label.includes('tegenwoordige'))cls='gram-present';else if(m.label.includes('deelwoord'))cls='gram-participle';label='Woordenboekvorm; volledige tijd kan anders zijn';}
  }else if(mode==='syntax'&&syntaxMarks[key]){cls='gram-subclause';label='Mogelijk voegwoord — context controleren';}
  if(n){cls+=(cls?' ':'')+(n.article==='de'?'noun-de':'noun-het');label+=(label?' · ':'')+'Lidwoord: '+n.article+(n.pluralOf?' (meervoud) · enkelvoud: '+n.pluralOf:'')+(n.en?' — '+n.en:'');}
  out.push(cls?`<button type="button" class="gram-token ${cls}" title="${esc(label)}" data-readterm="${esc(token)}">${esc(token)}</button>`:esc(token));
 }
 return out.join('');
}
function renderMagic(){return `<div class="card"><h2>Magische uitrusting · Taalhulpmiddelen</h2><p class="muted">Verzamel artefacten via taal- en verkenningsopdrachten. Draag meerdere voorwerpen tegelijk; slechts één kleurlaag is tegelijk actief. Gewone woordenboeken blijven altijd beschikbaar.</p><div class="grid">${MAGIC_ITEMS.map(i=>`<div class="room"><strong>${esc(i.name)}</strong><small> · ${esc(i.en)}</small><p class="muted">${esc(i.requirement)}</p>${hasMagic(i.id)?`<span class="badge">Verzameld ✓</span> ${magicEquipped(i.id)?`<button data-unequipmagic="${i.id}">Uitdoen</button>`:`<button data-equipmagic="${i.id}">Dragen</button>`}`:i.ready()?`<button data-claimmagic="${i.id}" class="primary">Beloning ophalen</button>`:'<span class="muted">Nog vergrendeld</span>'}</div>`).join('')}</div><h3>Actieve taalhulp</h3><label>Tekstmarkering (één kleurlaag)<select id="magic-highlight"><option value="off" ${activeHighlight()==='off'?'selected':''}>Uit — geen kleuren</option><option value="tense" ${activeHighlight()==='tense'?'selected':''} ${!powerOn('tense')?'disabled':''}>Werkwoordsvormen — Tijdamulet</option><option value="syntax" ${activeHighlight()==='syntax'?'selected':''} ${!powerOn('syntax')?'disabled':''}>Mogelijke bijzinnen — Zinsbril</option></select></label><label><input id="noun-highlight" type="checkbox" ${nounMode()?'checked':''}> DE/HET-woorden onderstrepen (de = groen, het = blauw)</label><label>Mate van hulp<select id="magic-help"><option value="independent" ${state.magicSettings.help==='independent'?'selected':''}>Zelfstandig — alleen op verzoek</option><option value="guided" ${state.magicSettings.help==='guided'?'selected':''}>Begeleid — korte tips</option><option value="intensive" ${state.magicSettings.help==='intensive'?'selected':''}>Intensief — extra aanwijzingen</option></select></label><p class="muted">Kleuren tonen alleen bekende vormen; ze garanderen geen volledige grammaticale ontleding. Klik op een gemarkeerd woord om het woordenboek te raadplegen. Beschikbare effecten hangen af van de gedragen voorwerpen.</p>${powerOn('memory')?`<button data-magicreview="1">Herhaal woorden uit Mijn woorden (${state.savedWords.length})</button>`:''}</div>`}

const genderNames={female:'Vrouw',male:'Man',nonbinary:'Non-binair',unspecified:'Niet opgegeven'};
const currentName=()=>state.profile?.name||slots.find(x=>x.id===activeSlot)?.name||'Avonturier';
function xpTotal(){
 // Derived exclusively from existing progress: no double rewards after reload.
 const studies=state.done.filter(x=>x.startsWith('study_')).length;
 const finds=state.done.filter(x=>x.startsWith('find_')).length;
 const passedSchool=Object.values(state.schoolProgress).filter(x=>x&&x.passed).length;
 const sentenceWork=Object.values(state.sentenceProgress).filter(x=>x&&typeof x==='object').length;
 return state.visited.length*2+studies*15+finds*5+state.storyRewards.length*80+state.chapterRewards.length*250+Object.keys(state.encounterChoices).length*30+passedSchool*20+sentenceWork*5;
}
function levelFromXp(xp){return Math.max(1,Math.floor(Math.sqrt(Math.max(0,xp)/100))+1)}
function renderCreate(){return `<div class="card"><h2>Maak een personage · Create your character</h2><p>Choose a name and optional gender. These details do not affect language exercises or restrict any equipment.</p><form id="createform"><label>Naam / Name<input name="charname" maxlength="60" minlength="1" required placeholder="Bijvoorbeeld: Alex" value="${esc(state.profile?.name||'')}"></label><label>Geslacht / Gender<select name="gender"><option value="unspecified">Liever niet zeggen / Not specified</option><option value="female" ${state.profile?.gender==='female'?'selected':''}>Vrouw / Female</option><option value="male" ${state.profile?.gender==='male'?'selected':''}>Man / Male</option><option value="nonbinary" ${state.profile?.gender==='nonbinary'?'selected':''}>Non-binair / Non-binary</option></select></label><div class="actions"><button class="primary" type="submit">Bewaar personage / Save character</button><button type="button" data-view="character">Terug / Back</button></div></form></div>`}
function renderCharacter(){const xp=xpTotal(),level=levelFromXp(xp),next=100*level*level,prev=100*(level-1)*(level-1),name=currentName();const worn=Object.entries(state.wear).map(([slot,id])=>{const it=magicById(id)||byId(id.slice(5))?.item;return `<div class="word"><strong>${esc(slot)}</strong><span>${esc(it?.name||it?.nl||id)}</span></div>`}).join('');const studied=state.done.filter(x=>x.startsWith('study_')).length;const passedSchool=Object.values(state.schoolProgress).filter(x=>x?.passed).length;return `<div class="card"><div class="split"><h2>Personagefiche</h2><button data-view="create">Naam en geslacht wijzigen</button></div><div class="word"><strong>Naam</strong><span>${esc(name)}</span></div><div class="word"><strong>Geslacht</strong><span>${esc(genderNames[state.profile?.gender]||genderNames.unspecified)}</span></div><div class="word"><strong>Titel</strong><span>${level<3?'Nieuwkomer':level<8?'Ontdekker':'Taalreiziger'}</span></div><div class="word"><strong>Avonturiersniveau</strong><span>${level}</span></div><div class="word"><strong>Ervaring (XP)</strong><span>${xp} XP · ${Math.max(0,next-xp)} tot niveau ${level+1}</span></div><div class="progress"><div class="bar" style="width:${Math.min(100,Math.max(0,(xp-prev)/(next-prev)*100))}%"></div></div><p class="muted">Experience is calculated from exploration and completed activities. This is a GAME level, not a certified Dutch CEFR level.</p></div><div class="card"><h3>Taalvoortgang · Language progress</h3><div class="word"><strong>Oefeningen</strong><span>${state.correct}/${state.attempted} correct</span></div><div class="word"><strong>Kameroefeningen afgerond</strong><span>${studied}</span></div><div class="word"><strong>Schooloefeningen afgerond</strong><span>${passedSchool}</span></div><div class="word"><strong>Woorden bewaard</strong><span>${state.savedWords.length}</span></div><p class="muted">No automatic CEFR assessment: region difficulty indicates the level of material, not your proficiency.</p></div><div class="card"><h3>Uitrusting · Equipment</h3>${worn||'<p>Nog niets uitgerust.</p>'}<p>Inventaris: ${state.inventory.length} verzamelde voorwerpen</p><button data-view="bag">Open inventaris en uitrusting</button></div><div class="card"><h3>Avonturen · Adventure</h3><div class="word"><strong>Kamers ontdekt</strong><span>${state.visited.length} / ${W.rooms.length}</span></div><div class="word"><strong>Regionale verhalen</strong><span>${state.storyRewards.length}</span></div><div class="word"><strong>Hoofdstukken</strong><span>${state.chapterRewards.length}</span></div><button data-view="quests">Bekijk opdrachten</button></div>`}
// Shared wilderness rules with the terminal client: features and state.wilderness.
const nature=()=>state.wilderness;
const isWild=r=>r&&r.area===33;
const wildHint=r=>{if(!nature().tips)return '';if(!isWild(r))return state.inventory.includes(r.item.id)?'':(r.item.collectible?'Tip: typ neem om '+r.item.nl+' te verzamelen.':'Tip: typ onderzoek '+r.item.nl+'.');
 const f=r.feature;
 if(f==='appelboom')return 'Tip: typ onderzoek appelboom of pluk appel.';
 if(f==='beek'||f==='bron'||f==='waterput')return 'Tip: typ onderzoek water of drink, of vul fles.';
 if(f==='bessenstruik')return 'Tip: typ onderzoek struik of pluk bes.';
 return 'Tip: typ onderzoek '+f+' om dit object te bekijken.';
};
const wildAnimal=r=>{
 if(!isWild(r))return '';
 const animals=['een vos','een eekhoorn','een konijn','een hert','een eend'];
 const n=nature().turns;
 return (r.wx+r.wy+n)%4===0?animals[(r.wx+2*r.wy+Math.floor(n/3))%animals.length]:'';
};
function wildAction(raw){const s=norm(raw),r=current(),w=nature(),f=r.feature;
 if(/^(tips|tips status)$/.test(s)){message('Interactietips: '+(w.tips?'aan':'uit')+'.');return true;}
 if(/^tips (aan|uit)$/.test(s)){w.tips=s.endsWith('aan');message('Interactietips '+(w.tips?'ingeschakeld':'uitgeschakeld')+'. Dieren en mensen tellen niet mee.');save();return true;}
 if(/^kaart (natuur|wildernis)$/.test(s)){view='wildmap';return true;}
 if(!isWild(r))return false;
 if(/^onderzoek\b/.test(s)){
  const subject=s.replace(/^onderzoek\s*/, '').trim();
  const allowed=new Set(['',f,'omgeving','het '+f,'de '+f]);
  if(f==='beek'||f==='bron'||f==='waterput')allowed.add('water');
  if(f==='bessenstruik')allowed.add('struik');
  if(!allowed.has(subject)){message('Dat zie je hier niet. Onderzoek '+f+'.');return true;}
  if(!r.item.collectible){mark('find_'+r.id);save();}
  message('Je onderzoekt '+f+'. '+(f==='appelboom'?'Er hangen rijpe appels aan de takken.':f==='beek'?'Het water stroomt, maar is niet behandeld.':f==='bron'||f==='waterput'?'Hier kun je je fles vullen.':'Je kijkt aandachtig naar het voorwerp.'));return true;}
 if(/^pluk (appel|appels)$/.test(s)){
  if(f!=='appelboom'){message('Hier groeit geen appelboom.');return true;}
  w.apples++;message('Je plukt een appel. Je kunt hem eten.');save();return true;
 }
 if(/^pluk (bes|bessen)$/.test(s)){message(f==='bessenstruik'?'Je ziet bessen, maar weet niet of ze eetbaar zijn. Laat ze staan.':'Hier zijn geen bessen.');return true;}
 if(/^(eet|eet appel|eet een appel)$/.test(s)){if(w.apples<1)message('Je hebt geen appels.');else{w.apples--;w.hunger=Math.max(0,w.hunger-25);message('Je eet een appel. Je hebt minder honger.');save();}return true;}
 if(/^(drink|drink water)$/.test(s)){if(w.water<1){message('Je hebt geen drinkbaar water. Vul een fles bij een gecontroleerde bron of waterput.');}else{w.water--;w.thirst=Math.max(0,w.thirst-40);message('Je drinkt veilig water uit je fles.');save();}return true;}
 if(/^(vul|vul fles|vul water|vul de fles)$/.test(s)){
  if(f==='bron'||f==='waterput'){w.water++;message('Je vult je fles met water van een gecontroleerde bron.');save();}
  else if(f==='beek')message('Beekwater kan onveilig zijn. Zuiver het eerst; vul hier geen drinkwater.');
  else message('Hier is geen veilige waterbron.');return true;
 }
 return false;
}
function wildMapString(){let rows=[];for(let y=0;y<8;y++){rows.push(Array.from({length:8},(_,x)=>state.room===`wild_${x}_${y}`?'@':state.visited.includes(`wild_${x}_${y}`)?(byId(`wild_${x}_${y}`).feature==='beek'?'~':'.'):'?').join(' - '));if(y<7)rows.push('  '.repeat(0)+'|   '.repeat(7)+'|');}return 'NOORD ↑\n'+rows.join('\n')+'\nZUID ↓   @=jij  .=bezocht  ~=beek  ?=onbekend';}
function renderGeographicAtlas(){return `<div class="card"><h2>Atlas — echte doorgangen</h2><pre class="wilderness-map">${esc(`                        NOORD ↑
    STAD / WERK ← [RIVIERLAND] --- [HET OUDE WOUD]
                       |                 |
                  [BOOMGAARD] ------ [DE WEIDEN] → SPORT
                       |
                  [DORPSPLEIN]
                       |
               BESTAANDE WIJKPOORTEN`)}</pre><p>In De Groene Wildernis zijn dit echte richtingsverbindingen. Andere themaregio’s gebruiken voorlopig hun bestaande wijk- en regiopoorten. Typ kaart voor de lokale kaart of atlas lijst voor de thematische regio-index.</p></div>`;}
function renderWildernessMap(){return `<div class="card"><h2>De Groene Wildernis — geografische kaart</h2><pre class="wilderness-map">${esc(wildMapString())}</pre><p>De routes zijn echte richtingsverbindingen. Typ noord/zuid/oost/west om te bewegen; terug om terug te keren.</p></div>`;}
function roomExitDirections(r){return ['noord','zuid','oost','west'].filter(d=>r.exits[d]);}
function namedExits(r){return Object.entries(r.exits).filter(([d])=>!['noord','zuid','oost','west'].includes(d));}
function renderWorld(){const r=current(),special=namedExits(r);
 return `<article class="terminal-room" aria-label="Huidige locatie"><h1>${esc(r.name)} <span class="room-region">[${esc(areaOf(r).name)}]</span> <span class="room-level">${esc(r.level)}</span></h1>
 <p class="terminal-description">${annotateDutch(r.intro)}</p>
 ${isWild(r)?(wildAnimal(r)?`<p class="terminal-npc">Je ziet ${esc(wildAnimal(r))} in de buurt.</p>`:''):(r.npc?`<p class="terminal-npc"><strong>${esc(r.npc).toLocaleUpperCase('nl-BE')}:</strong><br>“${annotateDutch(r.dialogue)}”</p>`:'')}
 <p class="terminal-object">${r.item.collectible?'Je kunt meenemen:':'Je kunt bekijken:'} ${esc(r.item.nl)}.</p>
 ${wildHint(r)?`<p class="terminal-hint">${esc(wildHint(r))}</p>`:''}
 ${special.length?`<p class="terminal-special">${special.length>3?'Bijzondere doorgangen: '+special.length+' portalen (typ kaart voor bestemmingen).':'Bijzondere doorgangen: '+special.map(([d,id])=>esc(d)+' → '+esc(byId(id)?.name||'?')).join(' · ')}</p>`:''}
 </article>`;
}

function dialogue(r){const examples={A1:`Dag! Zie je ${r.focus[0].nl}? Wat wil je oefenen?`,A2:`Gisteren ${r.verb.past} ik hier. En jij?`,B1:`Kun je uitleggen waarom ${r.focus[0].nl} belangrijk is?`,B2:`Welke voor- en nadelen zou je bij ${r.focus[0].nl} kunnen bespreken?`,C1:`Hoe zou je de betekenis van ${r.focus[0].nl} nauwkeurig omschrijven?`};return examples[r.level]||examples.A2;}
function renderMap(){const area=W.areas[mapRegion]||W.areas[0];const district=districtMap.get(current().district);const vis=visited();return `
 <div class="card"><h2>Wereldkaart · ${W.rooms.length} kamers</h2><p>Alle regio's zijn bereikbaar via doorgangen. Gebruik de regio-ingangen voor snelle verplaatsingen of de richtingen om stap voor stap te verkennen. Moeilijkheidsniveaus zijn advies, geen verplichte blokkade.</p>
 <label for="region-picker">Kies een regio</label><select id="region-picker">${W.areas.map(a=>`<option value="${a.id}" ${a.id===area.id?'selected':''}>${esc(a.name)} · ${a.level}</option>`).join('')}</select><p class="muted">${esc(area.theme)} · ${esc(area.grammar)}</p>
 <button data-room="${area.hub}">Reis naar de ingang van deze regio</button></div>
 <div class="grid">${area.districts.map(did=>{const d=districtMap.get(did);return `<div class="card"><h3>${esc(d.name)} <span class="tag">${esc(d.level)}</span></h3><p class="muted">${d.rooms.filter(id=>vis.has(id)).length}/16 kamers bezocht · ${districtDone(d)?'Wijk voltooid':'Nog te verkennen'}</p>
 <button data-room="${d.hub}">Ga naar de toegangspoort</button><div class="mini-map">${d.rooms.map(id=>`<button class="cell ${current().id===id?'here':vis.has(id)?'seen':''}" title="${esc(byId(id).name)}" data-room="${id}">${current().id===id?'●':vis.has(id)?'✓':'·'}</button>`).join('')}</div><small class="muted">Kaart: 4 × 4 verbonden kamers; kies een vakje om te reizen.</small></div>`}).join('')}</div>
 <div class="card"><h3>De route tussen de regio's</h3><p class="muted">${W.areas.map((a,i)=>`${i===area.id?'[ '+a.name+' ]':a.name}`).join(' → ')}</p></div>`}
// Schematic MUD atlas; generated from the canonical WORLD dataset (never duplicates room ids).
const atlasLevels=['A1','A2','B1','B2','C1'];
function atlasText(){
 const base=W.areas.filter(a=>a.id<25),extras=W.areas.filter(a=>a.id>=25);
 const label=a=>'['+String(a.id+1).padStart(2,'0')+'] '+a.name+' ('+a.level+')';
 const out=['DE TAALREIZIGER — WERELDATLAS','(schematische kaart · geen geografische afstanden)','',
 '                          +-----------------------+',
 '                          | HET DORPSPLEIN  [01]  |',
 '                          |     STARTPUNT         |',
 '                          +-----------+-----------+',
 '                                      |',
 '                        DE VLAAMSE LEERWERELD',
 '                                      |'];
 for(const lv of atlasLevels){
  const regions=base.filter(a=>a.level===lv);
  out.push('              +-----------------------+','              | '+(lv+' · '+({A1:'BEGINNER',A2:'BASIS',B1:'GEMIDDELD',B2:'GEVORDERD',C1:'VERDIEPING'}[lv])).padEnd(21)+' |','              +-----------------------+');
  for(const a of regions)out.push('                  '+label(a));
  out.push('                           |');
 }
 out.push('','              ~ ~ PORTALEN NAAR VERRE WERELDEN ~ ~','              | (optionele leerexpedities)         |');
 for(const a of extras)out.push('                  '+label(a));
 out.push('','[01]–[33] = regionummers. Elk gebied heeft vier wijken met elk 16 kamers.',
          'Niveaus zijn aanbevolen leeruitdagingen, geen afgesloten grenzen.',
          'Gebruik KAART voor de bestaande kamerkaart of ATLAS voor dit overzicht.');
 return out.join('\n');
}
function renderAtlas(){
 const a=W.areas[atlasRegion]||W.areas[0]; const here=areaOf(current());
 const dlist=a.districts.map((did,i)=>{const d=districtMap.get(did),seen=d.rooms.filter(id=>state.visited.includes(id)).length;
  return `<div class="atlas-district"><strong>${i+1}. ${esc(d.name)}</strong> <span class="tag">${esc(d.level)}</span><br><small>${seen}/${d.rooms.length} kamers bezocht · ${esc(byId(d.hub).name)}</small><br><button data-room="${esc(d.hub)}">Ga naar deze wijk</button></div>`;
 }).join('');
 return `<div class="card"><h2>Wereldatlas · tekstkaart</h2><p class="muted">Een klassieke tekstkaart voor overzicht, niet een exacte plattegrond van wegen. De bestaande <button data-view="map">Kaart</button> toont de echte verbindingen en kamers.</p>
 <pre class="ascii-atlas" aria-label="Schematische wereldkaart van alle regio's">${esc(atlasText())}</pre>
 <p><strong>Je bent nu:</strong> ${esc(here.name)} → ${esc(districtOf(current()).name)} → ${esc(current().name)}</p>
 </div><div class="card"><h3>Regionaal kompas</h3><label for="atlas-picker">Kies een gebied voor de vier wijken</label><select id="atlas-picker">${W.areas.map(x=>`<option value="${x.id}" ${x.id===a.id?'selected':''}>[${String(x.id+1).padStart(2,'0')}] ${esc(x.name)} · ${esc(x.level)}</option>`).join('')}</select>
 <h3>[${String(a.id+1).padStart(2,'0')}] ${esc(a.name)} <span class="tag">${esc(a.level)}</span></h3><p>${esc(a.theme)}. Grammatica: ${esc(a.grammar)}.</p>
 <p>Vier wijken · ${a.rooms.length} kamers</p><div class="atlas-districts">${dlist}</div><button class="primary" data-room="${esc(a.hub)}">Reis naar de regio-ingang</button></div>`;
}
function renderQuests(){const a=areaOf(current()),d=districtOf(current());let completed=0;return `
 <div class="card"><h2>Opdrachten · ${questCount()}/${totalObjectives}</h2><p>Elke kamer heeft twee opdrachten: een voorwerp vinden en drie taalvragen goed beantwoorden. Een wijk is voltooid als al zijn 16 kamers zijn afgewerkt. Regio's omvatten vier wijken.</p><p class="muted">Eerdere taken blijven bewaard en je kunt kamers opnieuw bezoeken. Regio- en wijkvoltooiing worden automatisch berekend.</p></div>
 <div class="card"><h3>${esc(a.name)} · ${a.level}</h3><p>${regionDone(a)?'✓ Regio voltooid':'○ Regio nog niet voltooid'} — ${a.rooms.filter(id=>state.done.includes('study_'+id)).length}/${a.rooms.length} taaloefeningen voltooid</p>
 ${a.districts.map(id=>{const dx=districtMap.get(id);const completed=dx.rooms.filter(room=>state.done.includes('study_'+room)).length;return `<details ${id===d.id?'open':''}><summary>${districtDone(dx)?'✓':'○'} ${esc(dx.name)} — ${completed}/16 oefeningen</summary>${dx.rooms.map(rid=>{const rr=byId(rid);return `<div class="quest"><button data-room="${rid}">${esc(rr.name)}</button> ${state.done.includes('find_'+rid)?'📦':'○'} ${state.done.includes('study_'+rid)?'✓':'○'}</div>`}).join('')}</details>`}).join('')}</div>
 <div class="card"><h3>Andere regio's</h3>${W.areas.filter(x=>x.id!==a.id).map(x=>`<div class="word"><span>${esc(x.name)} · ${x.level}</span><span>${x.rooms.filter(id=>state.done.includes('study_'+id)).length}/${x.rooms.length} ${regionDone(x)?'✓':''}</span></div>`).join('')}</div>`}
function renderBag(){const total=state.inventory.length,limit=30,ordinaryIds=state.inventory.filter(id=>!magicById(id));const pages=Math.max(1,Math.ceil(ordinaryIds.length/limit));bagPage=Math.min(Math.max(0,bagPage),pages-1);const ids=ordinaryIds.slice().reverse().slice(bagPage*limit,(bagPage+1)*limit);const items=ids.map(id=>byId(id.slice(5))?.item).filter(Boolean);return `${renderMagic()}<div class="card"><h2>Inventaris en uitrusting</h2><p>Ontdek kledingstukken, voorwerpen en hun Nederlandse namen. In de toegangspoorten van de wijken liggen draagbare uitrustingsstukken. Andere kamers bieden voorwerpen die je verzamelt om de woordenschat te oefenen.</p><p>${total} verzameld · ${Object.keys(state.wear).length} uitrustingsplaatsen bezet</p>
 <div class="grid">${Object.entries(state.wear).map(([slot,id])=>{const it=magicById(id)||byId(id.slice(5))?.item;return `<div class="room"><strong>${esc(slot)}</strong><p>${esc(it?.name||it?.nl||id)} (${esc(it?.en||'')})</p></div>`}).join('')||'<p>Nog geen kleding uitgerust.</p>'}</div></div>
 <div class="card"><h3>Gevonden voorwerpen</h3><div class="actions"><button data-act="bagprev" ${bagPage===0?'disabled':''}>Vorige pagina</button><span class="muted">Pagina ${bagPage+1}/${pages}</span><button data-act="bagnext" ${bagPage>=pages-1?'disabled':''}>Volgende pagina</button></div>
 <div class="grid">${items.map(it=>`<div class="room"><strong>${esc(it.nl)}</strong><br><small>${esc(it.en)} · ${it.slot==='voorwerp'?'voorwerp':esc(it.slot)}</small><br>${it.slot!=='voorwerp'?`<button data-wear="${esc(it.id)}">${state.wear[it.slot]===it.id?'Draag je al ✓':'Draag / gebruik'}</button>`:''}</div>`).join('')||'<p>Nog geen voorwerpen gevonden. Ga naar een kamer en kies Neem.</p>'}</div></div>`}

function arcOf(r){return STORY.arcs[r.area]}
function storyStage(arc){return Math.min(3,Number(state.storyStages[arc.id]||0))}
function storyReady(arc,stage){
 if(!stage)return false;
 if(current().id!==stage.room)return false;
 if(stage.requires_item&&!state.inventory.includes(stage.requires_item))return false;
 if(stage.requires_study&&!state.done.includes('study_'+stage.room))return false;
 return true;
}
function storyCard(arc){
 const n=storyStage(arc),stage=arc.stages[n],at=stage&&current().id===stage.room,ready=stage&&storyReady(arc,stage);
 const target=stage&&byId(stage.room);
 return `<div class="card story"><div class="split"><h3>${esc(arc.title)}</h3><span class="tag">${esc(arc.level)} · ${n}/3</span></div>
 <p>${esc(arc.hook)}</p><p class="muted">${n===3?'✓ Verhaal voltooid: '+arc.ending:stage.instruction}</p>
 ${stage?`<p>Bestemming: <strong>${esc(target.name)}</strong> (${esc(districtOf(target).name)})</p>
 <button data-room="${esc(stage.room)}">Ga naar de scène</button>
 ${at?`<div class="prompt"><strong>${esc(arc.npc)}</strong>: “${esc(stage.dialogue.split('“')[1].replace('”',''))}”</div>${stage.requires_item&&!state.inventory.includes(stage.requires_item)?'<p>Je hebt het juiste voorwerp nog niet verzameld. Gebruik <strong>Neem</strong> in deze kamer.</p>':''}${stage.requires_study&&!state.done.includes('study_'+stage.room)?'<p>Voltooi eerst drie juiste antwoorden bij <strong>Oefenen</strong> in deze kamer.</p>':''}${ready?`<div class="actions">${stage.options.map((opt,i)=>`<button data-story="${esc(arc.id)}" data-choice="${i}">${esc(opt.text)}</button>`).join('')}</div>`:''}`:''}`:
 `<p><strong>Beloning:</strong> ${esc(arc.reward_name)}</p><p>${esc(storyVerdict(arc))}</p>`}</div>`;
}
function storyVerdict(arc){
 const picks=(state.storyChoices[arc.id]||[]).map(x=>x.effect);
 if(!picks.length)return '';
 const careful=picks.filter(x=>['zorgvuldig','nieuwsgierig','controle','overleg','verslag','bewijs'].includes(x)).length;
 const community=Object.values(state.encounterChoices).filter(x=>x==='care').length;
 return careful>=2||community>=12?'De bewoners vertrouwen je onderzoek: bronnen zijn nagekeken en getuigen gehoord.':'De bewoners hebben vragen over je aanpak. In het archief wordt extra controle gevraagd.';
}
function endingDetails(){
 const care=Object.values(state.encounterChoices).filter(x=>x==='care').length;
 const speed=Object.values(state.encounterChoices).filter(x=>x==='speed').length;
 const thorough=Object.values(state.storyChoices).flat().filter(x=>['zorgvuldig','nieuwsgierig','controle','overleg','verslag'].includes(x.effect)).length;
 const kind=care+thorough>=speed+20?'onderzoeksarchief':'open stadsarchief';
 return {kind,care,speed,thorough,text:kind==='onderzoeksarchief'?'Je kiest voor een zorgvuldig geannoteerde atlas. Alle getuigenissen worden gecontroleerd en onzekerheden blijven zichtbaar.':'Je kiest voor een openbare, toegankelijke atlas. Bewoners voegen herinneringen toe; een commissie controleert later de betwiste details.'};
}
function encounterStage(e){return Number(state.encounterStages[e.id]||0)}
function renderEncounters(){
 if(!encounterHere())return `<div class="card"><h2>Gesprekken</h2><p>In de wildernis is geen verhaalscène beschikbaar. Verken het landschap, onderzoek voorwerpen of bezoek een dorp.</p></div>`;
 const e=encounterHere(),n=encounterStage(e),target=byId(e.target),at=current().id===e.target;
 const learned=state.done.includes('study_'+e.target);
 const outcome=state.encounterChoices[e.id];
 return `<div class="card"><h2>Gesprekken en situaties · ${esc(e.title)}</h2><p>In elke wijk speelt een eigen, door het thema bepaalde ontmoeting. Deze gesprekken zijn gescript, maar je formuleert zelf een Nederlandse zin; de controle is beperkt en geen volledige grammaticacorrector.</p><span class="tag">${esc(e.level)}</span><p>${esc(e.hook)}</p><div class="prompt"><strong>${esc(e.npc)}:</strong> ${esc(n===0?e.intro:n===1?'“Zoek eerst de juiste plaats. Daarna spreken we verder.”':e.followup)}</div></div>
 ${n===0?`<div class="card"><h3>Stap 1 · Begrijpen</h3><p>Welk woord uit deze wijk past bij de situatie? <strong>${esc(e.word.en)}</strong></p><form id="encwordform" class="answer"><input id="encword" placeholder="Typ het Nederlandse woord" required><button type="submit">Antwoord</button></form></div>`:''}
 ${n===1?`<div class="card"><h3>Stap 2 · Onderzoeken</h3><p>Bezoek <strong>${esc(target.name)}</strong>, verzamel het voorwerp en rond de kameroefening af.</p><p>${at?'✓ Op de juiste plek':'○ Nog niet op de juiste plek'} · ${state.inventory.includes(target.item.id)?'✓ Voorwerp gevonden':'○ Voorwerp ontbreekt'} · ${learned?'✓ Taaloefening voltooid':'○ Taaloefening ontbreekt'}</p><button data-room="${esc(e.target)}">Reis naar de onderzoekslocatie</button>${at&&state.inventory.includes(target.item.id)&&learned?'<button class="primary" data-encadvance="1">Bespreek je bevindingen</button>':''}</div>`:''}
 ${n===2?`<div class="card"><h3>Stap 3 · Nederlands gebruiken</h3><p>${esc(e.task)}</p><form id="encsentenceform" class="answer"><input id="encsentence" placeholder="Schrijf een zin in het Nederlands" required><button type="submit">Verstuur je zin</button></form><p class="muted">De eenvoudige controle zoekt contextwoorden en enkele signaalwoorden. Je kunt een zin herschrijven als die niet wordt herkend.</p></div>`:''}
 ${n===3&&!outcome?`<div class="card"><h3>Beslissing · Wat doe je met het bewijs?</h3>${e.options.map((o,i)=>`<button data-encchoice="${i}">${esc(o.text)}</button>`).join('')}</div>`:''}
 ${outcome?`<div class="card"><h3>✓ Gesprek afgerond</h3><p>${esc(e.options.find(x=>x.effect===outcome)?.reply||'Je hebt een keuze gemaakt.')}</p><p>${outcome==='care'?'Je nauwkeurigheid versterkt het vertrouwen in later onderzoek.':'Je snelle beslissing houdt het verhaal in beweging, maar kan later extra verificatie vereisen.'}</p></div>`:''}
 <div class="card"><h3>Andere gesprekken</h3><p>${Object.keys(state.encounterChoices).length}/100 wijken afgerond.</p><button data-view="map">Bekijk de kaart</button></div>`;
}
function answerEncounterWord(raw){const e=encounterHere();if(encounterStage(e)!==0)return;const verdict=AnswerQuality.grade(raw,[e.word.nl],true);if(verdict==='correct'){state.encounterStages[e.id]=1;message('Goed zo! Je hebt het woord '+e.word.nl+' herkend.');save()}else if(verdict==='typo')message('Bijna goed: controleer de spelling en probeer opnieuw.');else if(verdict==='wrong_article')message('Goed zelfstandig naamwoord, maar controleer de of het.');else message('Nog niet juist. Kijk bij de woorden in deze kamer. Probeer het opnieuw.');}
function answerEncounterSentence(raw){const e=encounterHere();if(encounterStage(e)!==2)return;const n=norm(raw),word=norm(e.word.nl.replace(/^(de|het|een) /,''));const signal={A1:[],A2:[],B1:['omdat'],B2:['als'],C1:['hoewel']}[e.level]||[];const hasSignal=signal.every(x=>n.includes(x)),hasWord=n.includes(word),long=n.split(' ').length>=5; if(long&&hasWord&&hasSignal){state.encounterStages[e.id]=3;message('Je zin is ontvangen. Nu kun je een keuze maken. Let op: dit is een beperkte vormcontrole, geen volledige correctie.');save()}else message('Probeer een volledige zin (minstens vijf woorden) met '+e.word.nl+(signal.length?' en '+signal.join(', '):'')+'.');}
function chooseEncounter(index){const e=encounterHere(),o=e.options[index];if(encounterStage(e)!==3||!o||state.encounterChoices[e.id])return;state.encounterChoices[e.id]=o.effect;state.encounterStages[e.id]=4;message(e.npc+': '+o.reply);save()}
function renderStories(){const arc=arcOf(current());if(!arc)return `<div class="card"><h2>Verhalen</h2><p>Hier loopt geen hoofdstuk van de stadsatlas. Reis terug naar de stad om het verhaal voort te zetten.</p></div>`;return `<div class="card"><h2>De verdwenen stadsatlas · verhalencampagne</h2><p>Een raadsel over de verdwenen stadsatlas verbindt vijf hoofdstukken. Iedere regio heeft een eigen verhaal met drie echte opdrachten: spreek met een personage, vind een voorwerp en oefen Nederlands voor je een keuze maakt. Je keuzes worden opgeslagen.</p><p class="muted">${state.storyRewards.length}/25 regionale verhalen afgerond · ${state.chapterRewards.length}/5 hoofdstukken ontgrendeld. Alle verhalen zijn onafhankelijk bereikbaar; volg je eigen route.</p></div>
 ${storyCard(arc)}<div class="card"><h3>Hoofdstukken van de atlas</h3>${STORY.chapters.map(ch=>{const completed=ch.regions.filter(id=>state.storyRewards.includes('archiefstuk_'+id));const all=completed.length===ch.regions.length;return `<details ${ch.regions.includes(current().area)?'open':''}><summary>${state.chapterRewards.includes(ch.reward)?'✓':'○'} ${esc(ch.title)} — ${completed.length}/${ch.regions.length} aanwijzingen</summary><p>${esc(ch.description)}</p>${ch.regions.map(id=>{const a=STORY.arcs[id];return `<div class="word"><span>${state.storyRewards.includes(a.reward)?'✓':'○'} ${esc(a.title)} (${esc(a.level)})</span><button data-storytravel="${id}">Bezoek</button></div>`}).join('')}${all&&!state.chapterRewards.includes(ch.reward)?`<button class="primary" data-chapter="${esc(ch.id)}">Stel het hoofdstuk samen</button>`:state.chapterRewards.includes(ch.reward)?'<p>✓ Hoofdstuk samengesteld; het stadszegel is verdiend.</p>':'<p class="muted">Verzamel de ontbrekende archiefstukken om dit hoofdstuk samen te stellen.</p>'}</details>`}).join('')}</div>
 <div class="card"><h3>De uitkomst van het onderzoek</h3><p>${state.chapterRewards.length===5?esc(endingDetails().text):"Stel de vijf hoofdstukken samen om te ontdekken welke versie van de atlas bewaard wordt."}</p>${state.chapterRewards.length===5?`<p class="muted">Beslissingen in 100 wijken: ${endingDetails().care} zorgvuldig, ${endingDetails().speed} snel. Bewijs in de regionale verhalen: ${endingDetails().thorough} controlegerichte keuzes.</p>`:""}</div><div class="card"><h3>Alle 25 regiogeschiedenissen</h3>${STORY.arcs.map(a=>`<div class="word"><span>${state.storyRewards.includes(a.reward)?'✓':'○'} ${esc(a.title)} · ${esc(a.level)} · ${storyStage(a)}/3</span><button data-storytravel="${a.region}">Reis</button></div>`).join('')}</div>`}
function chooseStory(id,index){const arc=STORY.arcs.find(a=>a.id===id);if(!arc)return;const n=storyStage(arc),stage=arc.stages[n],choice=stage?.options[index];if(!choice||!storyReady(arc,stage))return;
 const choices=state.storyChoices[arc.id]||[];choices.push({stage:n,effect:choice.effect,text:choice.text});state.storyChoices[arc.id]=choices;
 state.storyStages[arc.id]=n+1;message(arc.npc+': '+choice.reply);
 if(n===2&&!state.storyRewards.includes(arc.reward)){state.storyRewards.push(arc.reward);message('Verhaal voltooid: '+arc.ending+' Beloning: '+arc.reward_name+'.')}
 save();view='stories';
}
function finishChapter(id){const ch=STORY.chapters.find(x=>x.id===id);if(!ch||state.chapterRewards.includes(ch.reward)||!ch.regions.every(i=>state.storyRewards.includes('archiefstuk_'+i)))return;
 state.chapterRewards.push(ch.reward);message('Hoofdstuk voltooid: '+ch.title+'. Je hebt '+ch.reward_name+' verdiend.');save();}

function activeSchool(){return SCHOOL_DATA.scenarios[schoolTopic*4+SCHOOL_DATA.levels.indexOf(schoolLevel)];}
function schoolAnswer(raw){
 const a=activeSchool(),n=norm(raw),words=n.split(' ').filter(Boolean),matched=a.keywords.filter(k=>n.includes(norm(k))).length;
 const signal=a.signals.length===0||a.signals.some(x=>n.includes(x));
 const ok=words.length>=a.minwords && (a.level==='A1'||signal);
 const old=state.schoolProgress[a.id]||{attempts:0,passed:false};old.attempts++;old.selfReviewNeeded=true;
 state.schoolProgress[a.id]=old;save();
 schoolFeedback=ok?`Je antwoord is opgeslagen als oefenpoging, niet als grammaticaal goedgekeurd. Vergelijk met het model. ${matched?'Je gebruikte relevante woordenschat.':'Probeer ook woorden uit de woordenlijst te gebruiken.'}`:`Probeer opnieuw: minstens ${a.minwords} woorden${a.signals.length?' en een passende vraag of verbindingswoord':''}. De controle is eenvoudig en controleert geen volledige grammatica.`;
 schoolShowModel=ok;
}
function renderSchool(){const a=activeSchool();const done=Object.values(state.schoolProgress).filter(x=>x.passed).length;
 const rows=[];for(let i=0;i<SCHOOL_DATA.topics;i++)rows.push(SCHOOL_DATA.scenarios[i*4]);
 const progress=SCHOOL_DATA.levels.map(l=>{const n=SCHOOL_DATA.scenarios.filter(s=>s.level===l&&state.schoolProgress[s.id]?.passed).length;return `${l}: ${n}/${SCHOOL_DATA.topics}`}).join(' · ');
 return `<div class="card"><h2>Peuter- & kleuterschool: gesprekken met de school</h2><p>Oefen gesprekken die je als ouder met de juf, de opvang of het secretariaat kunt voeren. Er zijn ${SCHOOL_DATA.topics} situaties met vier moeilijkheidsniveaus: 72 oefeningen. Je kunt alle niveaus oefenen zonder eerst iets te ontgrendelen.</p><p class="muted">${done}/72 oefeningen · ${progress}</p><p>Belgisch Nederlands: <strong>de kleuterschool</strong> is de algemene naam; <strong>de peuterklas / instapklas</strong> is vaak de eerste klas voor kinderen vanaf ongeveer 2,5 jaar. <em>Juf</em> is een gewone aanspreekvorm voor de kleuterleerkracht.</p></div>
 <div class="card"><h3>Kies een schoolsituatie</h3><label for="school-picker">Onderwerp</label><select id="school-picker">${rows.map((x,i)=>`<option value="${i}" ${schoolTopic===i?'selected':''}>${i+1}. ${esc(x.topic)}</option>`).join('')}</select><p class="muted">Locatie: ${esc(a.place)}</p><div class="actions">${SCHOOL_DATA.levels.map(l=>`<button data-schoollevel="${l}" class="${l===schoolLevel?'primary':''}">${l} ${state.schoolProgress['school_'+schoolTopic+'_'+l]?.passed?'✓':''}</button>`).join('')}</div><p><strong>Taalfocus:</strong> ${esc(a.focus)}</p></div>
 <div class="card"><h3>Gesprek: ${esc(a.topic)} <span class="tag">${a.level}</span></h3><p class="muted">Situation: ${esc(a.goal)}</p><div class="prompt"><strong>De juf / medewerker:</strong> “${esc(a.question)}”</div><p>${esc(a.prompt)}</p><form id="schoolform"><textarea id="schoolanswer" rows="3" required placeholder="Schrijf je antwoord in het Nederlands ..." aria-label="Jouw antwoord"></textarea><div class="actions"><button class="primary" type="submit">Controleer mijn zin</button><button type="button" data-schoolmodel="1">${schoolShowModel?'Verberg':'Toon'} voorbeeldantwoord</button></div></form>${schoolFeedback?`<p class="muted">${esc(schoolFeedback)}</p>`:''}
 ${schoolShowModel?`<div class="prompt"><strong>Voorbeeld:</strong> ${esc(a.model)}<p><strong>De juf:</strong> ${esc(a.response)}</p></div>`:''}<p class="muted">Vrije antwoorden worden niet automatisch als correct beoordeeld. De controle kijkt slechts naar zinslengte en enkele signaalwoorden; het voorbeeld is het belangrijkste leerhulpmiddel.</p></div>
 <div class="card"><h3>Woordenschat</h3>${a.vocabulary.map(w=>`<div class="word"><strong>${esc(w.nl)}</strong><span class="muted">${esc(w.en)}</span></div>`).join('')}<button data-schoolnext="1">Volgende schoolsituatie →</button></div>
 <div class="card"><h3>Handige zinnen</h3><p>“Kunt u dat wat trager zeggen?” — Could you say that more slowly?<br>“Ik begrijp het niet helemaal.” — I don't quite understand.<br>“Hoe verloopt een gewone schooldag?” — What does a normal school day look like?<br>“Kunt u mij een bericht sturen?” — Could you send me a message?<br>“Mag ik nog iets vragen?” — May I ask one more thing?</p></div>`;
}
function renderPractice(){const r=current(),score=state.score[r.id]||0;return `<div class="card"><h2>Taaluitdaging: ${esc(r.name)} ${levelTag(r)}</h2><p>Vertaal woorden met hun lidwoord, vervoeg werkwoorden in de tegenwoordige en verleden tijd of schrijf het voltooid deelwoord. Drie juiste antwoorden voltooien de kameropdracht.</p><div class="progress"><div class="bar" style="width:${Math.min(100,score/3*100)}%"></div></div><p>${Math.min(score,3)}/3 correcte antwoorden voor deze kamer · ${state.correct}/${state.attempted} totaal</p><button class="primary" data-act="nextquiz">${quiz?'Nieuwe vraag':'Start een oefening'}</button></div>
 ${quiz?`<div class="card"><h3>${esc(quiz.prompt)}</h3><p class="muted">${esc(quiz.hint)}</p><form id="answerform" class="answer"><input id="answer" autocomplete="off" placeholder="Typ je antwoord in het Nederlands" aria-label="Jouw antwoord"><button type="submit">Controleer</button></form>${feedback?`<p>${feedback}</p>`:''}</div>`:feedback?`<div class="card">${feedback}</div>`:''}
 <div class="card"><h3>Woordenlijst: ${esc(r.theme)}</h3>${r.words.map(w=>`<div class="word"><strong>${esc(w.nl)}</strong><span class="muted">${esc(w.en)}</span></div>`).join('')}<h3>Werkwoord</h3><p><strong>${esc(r.verb.base)}</strong> · ik ${esc(r.verb.present)} · ik ${esc(r.verb.past)} · ${esc(r.verb.participle)}</p></div>`}
function renderHelp(){const verbMatches=W.verbs.filter(v=>[v.base,v.present,v.past,v.participle].some(x=>norm(x).includes(norm(verbSearch))));const wordMatches=[];const seen=new Set();for(const r of W.rooms){for(const w of r.words){const k=norm(w.nl)+'|'+norm(w.en);if(seen.has(k))continue;seen.add(k);if(norm(w.nl).includes(norm(wordSearch))||norm(w.en).includes(norm(wordSearch)))wordMatches.push(w)}}return `
 <div class="card"><h2>Taalhulp en woordenboek</h2><p>Het spel gebruikt Belgisch Standaardnederlands. Ook typische woorden uit Vlaanderen komen aan bod. De taalregels hieronder zijn didactische samenvattingen, geen volledige grammatica. In het tabblad Gesprekken vind je 100 thematische ontmoetingen. De invoercontrole is beperkt: de game begrijpt niet alle mogelijke zinnen.</p><h3>Commando's</h3><p><code>kijk</code> · <code>noord</code> · <code>zuid</code> · <code>oost</code> · <code>west</code> · <code>ga naar de ingang</code> · <code>kaart</code> · <code>praat</code> · <code>neem</code> · <code>draag</code> · <code>inventaris</code> · <code>oefen</code> · <code>opdrachten</code> · <code>verhalen</code> · <code>gesprekken</code> · <code>help</code></p><p class="muted">Automatisch lokaal bewaard. Om naar de ingang van een regio te reizen: kies de regio op de kaart. Je kunt ook het pijltjestoetsenbord gebruiken wanneer je niet in een invoerveld typt.</p></div>
 <div class="card"><h3>Werkwoorden (${W.verbs.length})</h3><input id="verb-search" value="${esc(verbSearch)}" placeholder="Zoek bijvoorbeeld: kopen, kreeg, helpen ..." aria-label="Zoek werkwoorden"><div class="scroll-table"><table><thead><tr><th>Infinitief</th><th>Ik (nu)</th><th>Wij (nu)</th><th>Imperfectum (ik)</th><th>Voltooid deelwoord</th></tr></thead><tbody>${verbMatches.map(v=>`<tr><td>${esc(v.base)}</td><td>${esc(v.present)}</td><td>${esc(v.base)}</td><td>${esc(v.past)}</td><td>${esc(v.participle)}</td></tr>`).join('')}</tbody></table></div></div>
 <div class="card"><h3>Woordenboek (Nederlands ↔ Engels)</h3><input id="word-search" value="${esc(wordSearch)}" placeholder="Zoek een Nederlands of Engels woord ..." aria-label="Zoek woordenschat"><p class="muted">${wordMatches.length} treffers. De eerste 60 worden getoond; verfijn de zoekterm voor meer.</p><div class="scroll-table">${wordMatches.slice(0,60).map(w=>`<div class="word"><strong>${esc(w.nl)}</strong><span>${esc(w.en)}</span></div>`).join('')}</div></div>
 <div class="card"><h3>Grammatica per niveau</h3>${W.rules.map(([level,title,description])=>`<details><summary>${esc(title)} <span class="tag">${esc(level)}</span></summary><p>${esc(description)}</p></details>`).join('')}</div>`}
function take(){const r=current(),id=r.item.id;if(!r.item.collectible){message(r.item.nl+' is geen draagbaar voorwerp. Typ onderzoek '+r.item.nl+'.');return;}if(state.inventory.includes(id)){message('Je hebt '+r.item.nl+' al.');return}state.inventory.push(id);mark('find_'+r.id);message('Gevonden: '+r.item.nl+' ('+r.item.en+').');save()}
function wear(id){if(magicById(id)){const m=magicById(id);if(!hasMagic(id))return;state.wear[m.slot]=id;message('Je draagt nu '+m.name+'.');save();return}const it=byId(id.slice(5))?.item;if(!it||!state.inventory.includes(id)){message('Dat voorwerp zit niet in je inventaris.');return}if(it.slot==='voorwerp'){message('Je kunt dit voorwerp verzamelen, maar niet dragen.');return}state.wear[it.slot]=id;message('Je draagt / gebruikt nu '+it.nl+'.');save()}
function talk(){const r=current(),e=encounterHere();if(!r.npc){message('Er staat hier niemand om mee te praten.');return;}if(!e){message('Geen gesprek beschikbaar in dit gebied.');return;}message(r.npc+': “'+r.dialogue+'”');message('Ga naar Gesprekken om het verhaal van deze wijk te spelen.');view='encounters'}
function travel(room){if(!room)return;clockAdvance(10);if(isWild(room)){nature().turns++;nature().thirst=Math.min(100,nature().thirst+(nature().turns%3===0?3:0));nature().hunger=Math.min(100,nature().hunger+(nature().turns%5===0?2:0));}state.room=room.id;discover(room.id);quiz=null;feedback='';message('Je gaat naar '+room.name+'. ('+room.level+')');save()}
function nextQuiz(){const r=current(),i=state.quizIndex++;if(i%4===3){const kind=['present','past','participle'][Math.floor(i/4)%3];const label={present:'ik (tegenwoordige tijd)',past:'ik (imperfectum)',participle:'voltooid deelwoord'}[kind];quiz={prompt:`Vervoeg “${r.verb.base}”: ${label}`,hint:`Grammatica: ${r.grammar}`,answers:r.verb[kind].split(' / ')};}else{const word=r.words[(i+Math.floor(i/4))%r.words.length];const alternatives=[...new Set(W.rooms.flatMap(room=>room.words.filter(x=>norm(x.en)===norm(word.en)).map(x=>x.nl)))];quiz={prompt:`Vertaal naar het Nederlands: “${word.en}”`,hint:'Schrijf bij zelfstandige naamwoorden bij voorkeur de / het.',answers:alternatives.length<=12?alternatives:[word.nl],articles:true}}feedback='';save()}
function checkAnswer(value){if(!quiz)return;const res=AnswerQuality.grade(value,quiz.answers,!!quiz.articles);
 if(res==='empty'){feedback='<span class="wrong">Vul eerst een antwoord in.</span>';return;}
 if(res==='typo'){feedback='<span class="wrong">Bijna goed! Controleer je spelling en probeer opnieuw. Dit telt niet als fout.</span>';return;}
 if(res==='wrong_article'){feedback='<span class="wrong">Het zelfstandig naamwoord klopt, maar controleer het lidwoord (de of het). Probeer opnieuw.</span>';return;}
 state.attempted++;
 if(res==='correct'){state.correct++;const r=current();state.score[r.id]=(state.score[r.id]||0)+1;
 if(state.score[r.id]>=3&&!state.done.includes('study_'+r.id)){mark('study_'+r.id);feedback='<span class="correct">Correct! Kameropdracht voltooid ✓</span>'}
 else feedback='<span class="correct">Correct! Goed gedaan.</span>';
 quiz=null;
 }else{feedback='<span class="wrong">Nog niet juist. Probeer een ander woord of raadpleeg de woordenlijst. Deze poging is geregistreerd.</span>';}
 save()}

// Language aid: only verified template translations are shown as English sentences.
// Unrecognized text gets dictionary glosses, never an invented full translation.
const ROOM_EN_START={
 'Je komt aan en zoekt de juiste ingang':'You arrive and look for the correct entrance',
 'Een medewerker geeft uitleg over de plek':'A staff member explains the place',
 'Je wacht op je beurt en luistert naar een gesprek':'You wait your turn and listen to a conversation',
 'Een bord wijst de weg naar een volgende ruimte':'A sign points the way to the next room',
 'Je ontdekt een opdracht om een woord te gebruiken':'You discover a task in which you must use a word',
 'Op een werktafel liggen enkele voorwerpen':'Some objects lie on a worktable',
 'Je stelt een vraag en krijgt een duidelijk antwoord':'You ask a question and receive a clear answer',
 'Hier ontmoet je iemand uit de buurt':'Here you meet someone from the neighborhood',
 'Je leest een korte aanwijzing in het Nederlands':'You read a short instruction in Dutch',
 'Er staan rekken met spullen die je kunt benoemen':'There are shelves of objects you can name',
 'Twee bezoekers bespreken een praktisch probleem':'Two visitors discuss a practical problem',
 'Een gang leidt je verder door de wijk':'A corridor leads farther into the district',
 'Hier staat een bord met lokale regels':'Here is a sign with local rules',
 'Je oefent nieuwe werkwoordsvormen':'You practise new verb forms',
 'Je krijgt een tip voor een volgende opdracht':'You receive a hint for the next quest',
 'Je bekijkt de wijk voordat je verder reist':'You look around the district before travelling onward'
};
const COMMON_PHRASES={
 'kijk eens goed rond':'look carefully around you','wat heb je nodig':'what do you need',
 'je ziet':'you see','je bent':'you are','je komt aan':'you arrive',
 'je kunt':'you can','in de buurt':'nearby','het plein':'the square',
 'een volgende ruimte':'another room','de medewerker zegt':'the staff member says',
 'dag':'hello','wat wil je oefenen':'what would you like to practise',
 'zie je':'do you see','waar ben ik':'where am I',
 'ik heb dorst':'I am thirsty','ik heb honger':'I am hungry'
};
function simpleRoomTranslation(r){
 const parts=r.intro.split('. '),first=(parts[0]||'').replace(/\.$/,'');
 if(!ROOM_EN_START[first])return null;
 const english=[ROOM_EN_START[first]+'.',`You are in the district “${r.theme}”, in the region “${areaOf(r).name}”.`,
 `You see ${r.focus.slice(0,2).map(w=>w.en).join(' and ')}.`];
 if(r.level==='A1'||r.level==='A2')english.push('A staff member says: “Look carefully around you. What do you need?”');
 else english.push('The final sentence may use more advanced vocabulary. Consult the glossary.');
 return english.join(' ');
}
function translatedGlossary(r){return r.words.slice(0,8).map(w=>w.nl+' = '+w.en).join(' · ')}
function translationHelp(raw){
 const r=current(),level=r.level,wearRing=powerOn('vocabulary'),arg=raw.trim().replace(/^vertaal\s*/i,'').trim();
 if(!arg||/^(help|hulp|\?)$/.test(norm(arg))){message('Vertalen: vertaal kamer (A1/A2), vertaal zin <tekst>, vertaal <woord>. In B1+ is kamervertaling beperkt; de Vertalersring helpt met extra woordhints.');return}
 if(/^(kamer|ruimte|beschrijving|alles)$/.test(norm(arg))){
  if(!['A1','A2'].includes(level)){message('Volledige kamervertaling is vanaf B1 niet automatisch beschikbaar. Gebruik vertaal <woord> of vertaal zin <tekst>. '+(wearRing?'Je Vertalersring toont extra lokale woordhints: '+translatedGlossary(r):'De Vertalersring geeft extra context.'));return}
  message('Voor deze herschreven kamer is nog geen gecontroleerde volledige Engelse vertaling beschikbaar. Lokale woordhulp: '+translatedGlossary(r));return;
 }
 const q=arg.replace(/^((zin|woord|uitdrukking)\s+)/i,'').trim();const n=norm(q.replace(/[?!.]/g,''));
 if(COMMON_PHRASES[n]){message('EN: '+COMMON_PHRASES[n]);return}
 const word=r.words.find(w=>norm(w.nl)===n||norm(w.nl.replace(/^(de|het|een) /,''))===n);
 const known=word||[r.item,...r.focus].find(w=>norm(w?.nl||'')===n||norm((w?.nl||'').replace(/^(de|het|een) /,''))===n);
 if(known?.en){message(known.nl+' = '+known.en);return}
 const verbs=W.verbs.filter(v=>[v.base,v.present,v.past,v.participle].some(t=>norm(t)===n)).slice(0,2);
 if(verbs.length){message(verbs.map(v=>v.base+': ik '+v.present+' / ik '+v.past+' / '+v.participle).join(' · '));return}
 if(n.includes(' ')){message('Geen gecontroleerde zinsvertaling beschikbaar. Gebruik de leesassistent voor woorden en mogelijke zinsstructuur.');showReader(q);return}
 message('Niet gevonden in de lokale kamerwoordenlijst. Open woordenboek voor meer woorden.');showReader(q);
}
function command(raw){const s=norm(raw),r=current();if(!s)return;
 if(/^prompt(?: |$)/.test(s)){const mode=s.split(' ')[1];if(!mode){message('Prompt: '+state.promptMode+'. Beschikbaar: minimaal, standaard, uitgebreid, uit.');return;}if(!promptModes.includes(mode)){message('Gebruik prompt minimaal, standaard, uitgebreid of uit.');return;}state.promptMode=mode;save();message('Prompt ingesteld op '+mode+'.');return;}
 if(/^quest(?: |$)/.test(s)){questAction(raw);return;}
 if(/^(lidwoorden|dehet|de\/het)$/.test(s)){message('DE/HET-markering: '+(nounMode()?'aan':'uit')+'. Typ lidwoorden aan of lidwoorden uit.');return;}
 if(/^(lidwoorden|dehet|de\/het) (aan|uit)$/.test(s)){state.magicSettings.nouns=s.endsWith('aan');save();message('DE/HET-markering '+(nounMode()?'aan':'uit')+'.');return;}
 if(/^(tijd|weer|datum|seizoen)$/.test(s)){const info=clockWeather(r.area);message(info.summary+' — '+info.description);return;}
 if(s==='slaap'||/^wacht(?: [0-9]+)?$/.test(s)){const hours=s==='slaap'?8:s==='wacht'?1:Number(s.slice(6));if(!Number.isInteger(hours)||hours<1||hours>12){message('Gebruik wacht 1 tot en met wacht 12.');return;}clockAdvance(hours*60);save();message('De tijd verstrijkt. '+clockWeather(r.area).summary);return;}
 if(/^(personages|wissel personage|uitloggen)$/.test(s)){showCharacterGate();return;}
 if(wildAction(raw))return;
 if(/^vertaal(?:\s|$)/i.test(raw.trim())){translationHelp(raw);return;}
 if(/^(terug|avontuur|kamer|back)$/.test(s)){view='world';message('Je keert terug naar je avontuur.');}
 else if(/^(menu|opties)$/.test(s)){const menu=$('tabs');menu.hidden=!menu.hidden;message(menu.hidden?'Het menu is gesloten.':'Optionele menu’s geopend. Typ menu om ze weer te sluiten.');}
 else if(/^antwoord\s+/.test(s)){const answer=raw.trim().replace(/^antwoord\s+/i,'');if(view==='practice'){checkAnswer(answer);message('Antwoord nagekeken. Bekijk de feedback bij de oefening.')}else if(view==='sentences'){answerSentence(answer);message('Zin nagekeken. Bekijk de feedback bij Zinnen bouwen.')}else if(view==='school'){schoolAnswer(answer);message('Schoolantwoord nagekeken. Bekijk de feedback bij de situatie.')}else if(view==='encounters'){const stage=encounterStage(encounterHere());if(stage===0)answerEncounterWord(answer);else if(stage===2)answerEncounterSentence(answer);else message('Er is momenteel geen antwoordvraag in dit gesprek.')}else message('Open eerst oefen, zinnen, school of gesprek voordat je antwoord geeft.');}
 else if(/^(onderzoek)(?: |$)/.test(s)){const target=s.replace(/^onderzoek\s*/, '');if(target&&![norm(r.item.nl),norm(r.item.nl.replace(/^(de|het|een) /,'')),'omgeving','kamer','ruimte'].includes(target)){message('Dat zie je hier niet. Je kunt '+r.item.nl+' onderzoeken.');}else{mark('find_'+r.id);save();message('Je bekijkt '+r.item.nl+'. '+r.intro);}}
 else if(/^(kijk|look)$/.test(s))message(r.intro+' '+(r.item.collectible?'Je kunt meenemen: ':'Je kunt bekijken: ')+r.item.nl+'. '+wildHint(r));
 else if(/^(help|hulp|\?)$/.test(s)){document.querySelector('.command-cheats').open=true;message('Typ een commando zoals kijk, praat, neem, noord, oefen of zinnen. Bekijk de commandolijst bovenaan.');}
 else if(/^(woordenboek|grammatica|taalhulp)$/.test(s))view='help';
 else if(/^(personage|status|score)$/.test(s))view='character';
 else if(/^(uitrusting|magie|magisch)$/.test(s))view='bag';
 else if(/^(lees|betekenis|vertaal)\s+/.test(s)){const term=raw.replace(/^\s*(lees|betekenis|vertaal)\s+/i,'');document.querySelector('.reader-wrap').open=true;showReader(term);message('Woordhulp geopend voor: '+term);}
 else if(/^(regios|regio's|regio’s)$/.test(s)){message('Regio’s: '+W.areas.map(a=>(a.id+1)+' '+a.name).join(' · '));}
 else if(/^reis regio [0-9]+$/.test(s)){const number=Number(s.split(' ').pop());const area=W.areas.find(a=>a.id===number-1);if(area)travel(byId(area.hub));else message('Onbekende regio. Typ regios voor de lijst.');}
 else if(/^(waar ben ik|waar|locatie)$/.test(s))message('Je bent in '+r.name+' ('+districtOf(r).name+'). Uitgangen: '+Object.keys(r.exits).join(', ')+'.');
 else if(/^(atlas lijst|atlas overzicht)$/.test(s)){atlasRegion=r.area;view='atlas'}
 else if(/^(wereldatlas|atlas|wereldkaart)$/.test(s)){view='geoatlas'}
 else if(/^(kaart|map)/.test(s)){if(isWild(r))view='wildmap';else{mapRegion=r.area;view='map'}}
 else if(/^(praat|spreek|talk)/.test(s)){const e=encounterHere();if(!e)message('Je ziet geen gesprekspartner met een opdracht. '+(wildAnimal(r)?'Het dier reageert niet op je woorden.':''));else{message(r.npc+': “'+r.dialogue+'”');message('Typ gesprek om de uitgebreide dialoog te openen.');}}
 else if(/^(neem|pak|verzamel|take)/.test(s))take();
 else if(/^(draag|gebruik|equip)/.test(s)){if(state.inventory.includes(r.item.id))wear(r.item.id);else message('Neem eerst het voorwerp.')}
 else if(/^(inventaris|tas|bag)/.test(s))view='bag';
 else if(/^(oefen|leer|practice)/.test(s)){view='practice';nextQuiz()}
 else if(/^(verhaal|verhalen|story)/.test(s))view='stories';
 else if(/^(gesprek|gesprekken|conversation)/.test(s))view='encounters';
 else if(/^(school|kleuterschool|peuterklas|instapklas)/.test(s))view='school';
 else if(/^(zinnen|zin|zinsbouw|schrijven)/.test(s))view='sentences';
 else if(/^(opdrachten|quests)/.test(s))view='quests';
 else if(/^(noord|zuid|oost|west|n|z|o|w)$/.test(s)){const k={n:'noord',z:'zuid',o:'oost',w:'west'}[s]||s;if(r.exits[k])travel(byId(r.exits[k]));else message('Er is hier geen uitgang naar '+k+'.')}
 else if(/^(ga|reis|loop|go)\b/.test(s)){
 const dest=s.replace(/^(ga|reis|loop|go)\s+(naar\s+)?(de\s+|het\s+)?/,'');
 const direct=Object.entries(r.exits).find(([dir,id])=>norm(dir)===dest||norm(byId(id).name).includes(dest));
 if(direct)travel(byId(direct[1]));else if(/^(ingang|toegangspoort|start)$/.test(dest))travel(byId(districtOf(r).hub));else message('Je kunt alleen via uitgangen reizen. Kies een nabije uitgang of gebruik de wereldkaart.')
 }else message('Commando niet herkend: '+raw+'. Typ help of ? voor voorbeelden. Dit spel gebruikt vaste opdrachten, geen vrije AI-chat.')
}
// Sentence-construction course: available in ALL 128 subregions.
// Original locations use a grammatically checked reusable pattern; expeditions provide authored examples.
const sentenceCourses=new Map((window.EXPEDITION_SENTENCES||[]).map(x=>[x.district,x]));
const sentenceLevelExample=lev=>({A1:'Ik ga vandaag naar het dorp.',A2:'Gisteren heb ik een brief geschreven.',B1:'Ik bleef thuis omdat het hard regende.',B2:'Hoewel de brug gesloten was, vonden we een andere route.',C1:'Het blijft onzeker of de gegevens deze conclusie ondersteunen.'}[lev]||'Ik oefen vandaag Nederlands.');
function sentenceCourse(){const d=districtOf(current()),owned=sentenceCourses.get(d.id);
 if(owned)return owned;
 const r=byId(d.hub),w=r.words.find(x=>/^(de|het) /.test(x.nl))||{nl:'het onderwerp',en:'topic'};
 const sample=(window.SENTENCE_MODELS||{})[d.id]||sentenceLevelExample(d.level,w.nl);
 return {district:d.id,region:d.area,level:d.level,theme:d.name,terms:[w.nl],examples:[sample,sample],prompt:`Schrijf twee zinnen over ${d.name}. Gebruik een woord uit deze wijk.`};
}
const sentenceSample=()=>sentenceCourse().examples[sentenceIndex%2];
function gapSentence(str){const parts=str.replace(/[.!?]$/,'').split(' ');const verbs=['is','zijn','was','waren','werd','werden','heeft','hebben','had','hadden','moet','moeten','kan','kunnen','zou','zouden','werd','zocht','vond','vertrekt','draagt','begon','schreef','werd','onderzocht','ontwikkelden','moesten','veranderde','kunnen','werd'];
 const pos=parts.findIndex((p,i)=>i>0&&verbs.includes(p.toLowerCase()));const j=pos>=0?pos:Math.max(1,Math.floor(parts.length/2));return {prompt:parts.map((p,i)=>i===j?'______':p).join(' ')+'.',answer:parts[j]};}
function renderSentences(){const x=sentenceCourse(),sample=sentenceSample(),gap=gapSentence(sample),tokens=sample.replace(/[.!?]$/,'').split(' '),shuffled=[...tokens.slice(2),...tokens.slice(0,2)].reverse();
 const key=x.district,progress=state.sentenceProgress[key]||{order:0,gap:0,write:0};
 const prompt=sentenceMode==='order'?`Zet de woorden in de juiste volgorde (inclusief correcte werkwoordpositie):`:sentenceMode==='gap'?'Vul het ontbrekende woord in:':'Schrijf zelf twee zinnen in het Nederlands. Gebruik een begrip uit het thema.';
 const example=sentenceMode==='order'?shuffled.join(' / '):sentenceMode==='gap'?gap.prompt:x.prompt;
 return `<div class="card"><h2>Zinnen bouwen — ${esc(x.theme)}</h2><p><span class="tag">${esc(x.level)}</span> · Zinsbouw, werkwoordvolgorde en vakwoordenschat. Beschikbaar in elke wijk.</p><p class="muted">Voltooide oefeningen in deze wijk: ${progress.order||0} herschikkingen · ${progress.gap||0} invuloefeningen · ${progress.write||0} schrijfopdrachten.</p>
 <div class="actions">${['order','gap','write'].map((m,i)=>`<button data-sentencemode="${m}" ${sentenceMode===m?'class="primary"':''}>${['Woorden ordenen','Woord invullen','Vrij schrijven'][i]}</button>`).join('')}</div>
 <p><strong>${esc(prompt)}</strong></p><div class="prompt">${esc(example)}</div>
 <form id="sentenceform" class="answer"><input id="sentenceanswer" autocomplete="off" placeholder="Schrijf je antwoord in het Nederlands" required><button type="submit">Controleer</button></form>
 ${sentenceFeedback?`<p>${esc(sentenceFeedback)}</p>`:''}
 ${sentenceModel?`<div class="prompt"><strong>Modelzin:</strong> ${esc(sample)}<br><small>${sentenceMode==='write'?'Een voorbeeld, geen enig correct antwoord.':'Ook andere correcte formuleringen kunnen mogelijk zijn.'}</small></div>`:''}
 ${powerOn('writing')?`<div class="actions"><button data-magicwrite="1">🪶 Schrijversveer: geef mij een hint</button></div>${writingHint?`<div class="prompt">${esc(writingHint)}</div>`:''}`:''}<div class="actions"><button data-sentencenext="1">Volgende voorbeeldzin</button><button data-sentencemodel="1">${sentenceModel?'Verberg':'Toon'} modelantwoord</button></div><p class="muted">Let op: in deze offlineversie is ordenen exact gecontroleerd; het invulantwoord is een gekozen modelwoord. Vrij schrijven krijgt alleen een oppervlakkige woordenschat- en lengterecensie, géén betrouwbare grammaticacorrectie.</p></div>`;
}
function answerSentence(raw){const x=sentenceCourse(),sample=sentenceSample(),n=norm(raw),mode=sentenceMode;let ok=false;
 if(mode==='order'){ok=AnswerQuality.grade(raw,[sample])==='correct';sentenceFeedback=ok?'Correct: de woordvolgorde komt overeen met de modelzin.':'Nog niet dezelfde volgorde als de modelzin. Let op inversie en bijzinnen.';}
 else if(mode==='gap'){ok=AnswerQuality.grade(raw,[gapSentence(sample).answer])==='correct';sentenceFeedback=ok?'Correct: dit is het ontbrekende woord.':'Probeer opnieuw: controleer de werkwoordsvorm. Andere zinnen kunnen grammaticaal juist zijn, maar hier zoeken we één modelwoord.';}
 else {ok=false;sentenceFeedback='Je vrije tekst is een oefenpoging, geen automatisch goedgekeurd antwoord. Vergelijk met de voorbeeldzin of vraag een taalmodel/leraar om feedback.';state.sentenceProgress[x.district]=state.sentenceProgress[x.district]||{order:0,gap:0,write:0};state.sentenceProgress[x.district].writeAttempts=(state.sentenceProgress[x.district].writeAttempts||0)+1;save();}
 if(ok){const y=state.sentenceProgress[x.district]||{order:0,gap:0,write:0};y[mode]=(y[mode]||0)+1;state.sentenceProgress[x.district]=y;save();}
 sentenceModel=true;
}
// Contextual reading assistant. All explanations come from checked local data or explicit patterns.
// Unrecognized inflections/clauses are NOT translated by guessing.
const readerWords=(()=>{const map=new Map();for(const r of W.rooms)for(const w of (r.words||[])){const k=norm(w.nl);if(!map.has(k))map.set(k,w);}for(const sc of (SCHOOL_DATA.scenarios||[]))for(const w of (sc.vocabulary||[])){const k=norm(w.nl);if(!map.has(k))map.set(k,w);}return map})();
const readerVerbs=(()=>{const map=new Map();for(const v of W.verbs){const forms=[[v.base,'infinitief'],[v.present,'tegenwoordige tijd (ik)'],[v.past,'onvoltooid verleden tijd (ik)'],[v.participle,'voltooid deelwoord']];for(const [form,label] of forms){const k=norm(form);if(k&&!map.has(k))map.set(k,[]);if(k)map.get(k).push({v,label});} }return map})();
const readerGrammar=[
 {re:/\b(omdat|doordat|terwijl|hoewel|wanneer|voordat|nadat)\b/i,nl:'Bijzin / subordinate clause',en:'These conjunctions introduce a subordinate clause; the conjugated verb normally moves toward the end of that clause.'},
 {re:/\b(als|indien|tenzij)\b/i,nl:'Voorwaarde / conditional',en:'These words introduce conditions. Check both the verb position and whether the statement is factual or hypothetical.'},
 {re:/\b(zou|zouden)\b/i,nl:'Voorwaardelijke wijs / conditional',en:'Zou/zouden often expresses a possibility, polite proposal, or hypothetical situation.'},
 {re:/\b(werd|werden|wordt|worden)\b/i,nl:'Lijdende vorm / passive candidate',en:'Worden + past participle can create the passive voice. The form alone is not enough to establish a passive.'},
 {re:/\b(heb|hebt|heeft|hebben|ben|bent|is|zijn)\b.+\b(ge\w+|geweest|gedaan|gekomen)\b/i,nl:'Voltooide tijd / perfect candidate',en:'An auxiliary (hebben/zijn) with a past participle often expresses the perfect tense. Verify the complete sentence.'},
 {re:/\b(zal|zullen)\b/i,nl:'Toekomende tijd / future',en:'Zal/zullen + infinitive may express the future, a promise or expectation.'},
 {re:/\b(moet|moeten|kan|kunnen|mag|mogen|wil|willen)\b/i,nl:'Modale werkwoorden / modal verbs',en:'Modal verbs combine with an infinitive; in main clauses that infinitive often appears at the end.'}
];
const mathGlossary=Object.freeze({'de schatter':'estimator','de steekproef':'sample','de kansverdeling':'probability distribution','de verwachting':'expectation','de variantie':'variance','de regressie':'regression','de covariantie':'covariance','de betrouwbaarheidsinterval':'confidence interval','de likelihood':'likelihood','de nulhypothese':'null hypothesis','de toevalsvariabele':'random variable','de toetsingsgrootheid':'test statistic'});
function explainReader(raw){const query=String(raw||'').trim().slice(0,400),n=norm(query).replace(/^["“”‘’]+|["“”‘’]+$/g,'');if(!n)return '<p>Select text from the game or type a Dutch word/phrase above.</p>';
 const entries=[],seen=new Set();const add=(key,entry)=>{if(!seen.has(key)){seen.add(key);entries.push(entry)}};
 const check=t=>{const candidates=[t,t.replace(/^(de|het|een) /,''),`de ${t}`,`het ${t}`];for(const c of candidates){const w=readerWords.get(c);if(w)add('w'+norm(w.nl),`<div class="reader-note"><strong>${esc(w.nl)}</strong> — ${esc(w.en)}${/^(de|het) /.test(w.nl)?' · lidwoord: <b>'+esc(w.nl.split(' ')[0])+'</b>':''}</div>`);}for(const obj of readerVerbs.get(t)||[])add('v'+obj.v.base+obj.label,`<div class="reader-note"><strong>${esc(t)}</strong> — ${esc(obj.label)} van <b>${esc(obj.v.base)}</b><br><small>ik ${esc(obj.v.present)} · verleden tijd: ik ${esc(obj.v.past)} · voltooid deelwoord: ${esc(obj.v.participle)}</small></div>`)};
 const nounEntry=nounLexicon[n];if(nounEntry)add('noun'+n,`<div class="reader-note"><b>${esc(nounEntry.article)} ${esc(n)}</b> — ${esc(nounEntry.en||'Woord uit de ingebouwde lijst')} · lidwoord: <b>${esc(nounEntry.article)}</b>${nounEntry.pluralOf?' · meervoud; enkelvoud: <b>'+esc(nounEntry.pluralOf)+'</b>':''}</div>`);
 check(n);if(powerOn('technical')){for(const [nl,en] of Object.entries(mathGlossary))if(n===norm(nl)||n===norm(nl.replace(/^de /,'')))add('math-'+nl,`<div class="reader-note"><b>${esc(nl)}</b> — ${esc(en)} (vaktaal)</div>`)}const toks=n.match(/[\p{L}]+/gu)||[];if(toks.length>1){for(const t of toks.slice(0,30))check(t);for(let i=0;i<toks.length-1;i++)check(`${toks[i]} ${toks[i+1]}`)}
 const rules=readerGrammar.filter(x=>x.re.test(query));const chunks=[`<h3>Leesassistent: ${esc(query)}</h3>`,entries.length?`<p><strong>Woordenboek / werkwoorden</strong></p>${entries.slice(0,22).join('')}`:'<p>Geen gecontroleerde woordenboekvorm gevonden.</p>'];
 if(rules.length)chunks.push('<p><strong>Mogelijke grammaticale patronen</strong></p>'+rules.map(x=>`<div class="reader-note"><b>${esc(x.nl)}</b><br>${esc(x.en)}</div>`).join(''));
 if(toks.length>1)chunks.push('<p class="reader-muted">Full-sentence translation and syntactic parsing are not available offline. The entries above are word-level matches; grammatical hints are pattern-based, not proof of this sentence’s analysis.</p>');
 if(toks.length===1)chunks.push(`<button id="reader-add" data-word="${esc(n)}">Bewaar dit woord</button>`);
 chunks.push('<button id="reader-close">Sluiten</button>');return chunks.join('');}
function showReader(raw){const q=String(raw||'').trim();$('reader-query').value=q;const el=$('reader-result');el.hidden=false;el.innerHTML=explainReader(q);}
function readerNotebook(){const words=state.savedWords||[];const html=`<h3>Mijn woorden (${words.length})</h3>`+(words.length?words.slice(-150).map(w=>`<div class="reader-note">${esc(w)}</div>`).join(''):'<p>Je hebt nog geen woorden opgeslagen. Selecteer een woord in een kamerbeschrijving of dialoog en kies Bewaar dit woord.</p>')+'<button id="reader-close">Sluiten</button>';const el=$('reader-result');el.hidden=false;el.innerHTML=html;}
function addReaderWord(word){const n=norm(word);if(!n||n.length>80)return;if(!state.savedWords.includes(n)){state.savedWords.push(n);save()}readerNotebook()}
$('reader-explain').addEventListener('click',()=>showReader($('reader-query').value));
$('reader-selection').addEventListener('click',()=>showReader(window.getSelection()?.toString()||$('reader-query').value));
$('reader-notebook').addEventListener('click',readerNotebook);
$('reader-query').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();showReader(e.target.value)}});
$('reader-result').addEventListener('click',e=>{if(e.target.id==='reader-close')$('reader-result').hidden=true;else if(e.target.id==='reader-add')addReaderWord(e.target.dataset.word)});
function renderSaves(){return `<div class="card"><h2>Bewaarbestanden en back-ups</h2><p>Actief personage: <strong>${esc(slots.find(x=>x.id===activeSlot)?.name||activeSlot)}</strong>. Jouw voortgang wordt in de browser en als JSON-bestand op je eigen computer bewaard.</p><p class="muted">${esc(backupStatus)}</p><div class="actions"><button data-saveaction="export" class="primary">Exporteer JSON</button><button data-saveaction="import">Importeer JSON</button><button data-saveaction="restore">Herstel schijfback-up</button><button data-saveaction="new">Nieuw personage aanmaken</button></div><input id="save-import-file" type="file" accept=".json,application/json" hidden><p class="muted">Exporteer regelmatig een kopie naar een andere map of schijf. Een schijfback-up in dezelfde map beschermt niet tegen schijfverlies.</p></div><div class="card"><h3>Personages</h3>${slots.map(x=>`<div class="word"><span><strong>${esc(x.name)}</strong> ${x.id===activeSlot?'(actief)':''}</span><span><button data-loadslot="${esc(x.id)}" ${x.id===activeSlot?'disabled':''}>Laden</button> <button data-renameslot="${esc(x.id)}">Naam wijzigen</button></span></div>`).join('')}</div><div class="card"><h3>Compatibiliteit</h3><p>Oude voortgang uit V2–V5 wordt bij de eerste start overgenomen zonder de oorspronkelijke browseropslag te wissen. Het JSON-exportbestand bevat een versienummer; onbekende nieuwere formaten worden niet automatisch geladen.</p><p>Back-ups staan in <code>saves/</code> en maximaal tien oudere versies per personage in <code>saves/backups/</code>.</p></div>`}
function downloadSave(){const blob=new Blob([JSON.stringify(makeEnvelope(),null,2)],{type:'application/json'});const url=URL.createObjectURL(blob);const link=document.createElement('a');link.href=url;link.download='taalreiziger_'+activeSlot+'_'+new Date().toISOString().slice(0,10)+'.json';document.body.appendChild(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)}
function setLoaded(raw){const imported=normalizeState(raw);state=imported;quiz=null;feedback='';view='world';save();message('Bewaarbestand geladen.');render()}
async function handleImport(file){if(!file)return;try{if(file.size>8*1024*1024)throw Error('Bestand is groter dan 8 MB.');const obj=parseJSON(await file.text());if(!obj)throw Error('Ongeldig JSON-bestand.');if(obj.format&&obj.format!=='de-taalreiziger-save')throw Error('Niet een De Taalreiziger-bestand.');if(obj.version&&obj.version>6)throw Error('Dit bestand komt uit een nieuwere spelversie.');const imported=normalizeState(obj.state||obj);if(!confirm('De huidige voortgang van dit personage wordt vervangen. Eerst een JSON-back-up exporteren? Kies Annuleren om af te breken.'))return;downloadSave();setLoaded(imported)}catch(e){alert('Importeren mislukt: '+e.message)}}
async function restoreDisk(){try{const data=await apiRequest(encodeURIComponent(activeSlot));if(!data||!data.state)throw Error('Geen schijfbestand gevonden.');const imported=normalizeState(data.state);if(!confirm('Herstel het schijfbestand voor dit personage? Je huidige browservoortgang wordt vervangen.'))return;downloadSave();setLoaded(imported)}catch(e){alert('Herstellen mislukt: '+e.message)}}
function changeSlot(id){if(!slots.some(x=>x.id===id))return;activeSlot=id;try{state=normalizeState(parseJSON(localStorage.getItem(saveKey(id))))}catch(e){state=fresh()}quiz=null;feedback='';view='world';rememberSlots();render()}
function createSlot(){if(slots.length>=20){alert('Maximum 20 personages.');return}const id='slot_'+Date.now().toString(36);slots.push({id,name:'Nieuw personage'});const data=fresh();localStorage.setItem(saveKey(id),JSON.stringify(data));changeSlot(id);view='create';render()}
function renameSlot(id){if(!slots.some(x=>x.id===id))return;changeSlot(id);view='create';render()}
function act(e){const b=e.target.closest('button');if(!b)return;if(b.dataset.readterm){showReader(b.dataset.readterm);return}if(b.dataset.claimmagic){collectMagic(b.dataset.claimmagic);render();return}if(b.dataset.equipmagic){wear(b.dataset.equipmagic);render();return}if(b.dataset.unequipmagic){unequipMagic(b.dataset.unequipmagic);render();return}if(b.dataset.magicreview){readerNotebook();return}if(b.dataset.magicwrite){const sample=sentenceSample();writingHint=sentenceMode==='order'?'Zoek eerst het vervoegde werkwoord; in een hoofdzin staat het meestal op positie twee.':sentenceMode==='gap'?'Bekijk het onderwerp, de tijdsaanduiding en de werkwoordsvorm.':'Begin met een korte hoofdzin (onderwerp + werkwoord), daarna een zin met omdat, dat of hoewel. '+(state.magicSettings.help==='intensive'?'Voorbeeld: '+sample:'');render();return}if(b.dataset.saveaction){const a=b.dataset.saveaction;if(a==='export')downloadSave();if(a==='import')$('save-import-file').click();if(a==='restore')void restoreDisk();if(a==='new')createSlot();return}
 else if(b.dataset.loadslot){changeSlot(b.dataset.loadslot);return}
 else if(b.dataset.renameslot){renameSlot(b.dataset.renameslot);return}
 else if(b.dataset.schooltopic!==undefined){schoolTopic=Number(b.dataset.schooltopic);schoolFeedback='';schoolShowModel=false;}
 else if(b.dataset.schoollevel){schoolLevel=b.dataset.schoollevel;schoolFeedback='';schoolShowModel=false;}
 else if(b.dataset.schoolmodel){schoolShowModel=!schoolShowModel;}
 else if(b.dataset.schoolnext){schoolTopic=(schoolTopic+1)%SCHOOL_DATA.topics;schoolFeedback='';schoolShowModel=false;}
 else if(b.dataset.sentencemode){sentenceMode=b.dataset.sentencemode;sentenceFeedback='';sentenceModel=false;writingHint='';}
 else if(b.dataset.sentencenext){sentenceIndex++;sentenceFeedback='';sentenceModel=false;}
 else if(b.dataset.sentencemodel){sentenceModel=!sentenceModel;}
 else if(b.dataset.view){view=b.dataset.view;quiz=null;feedback='';if(view==='map')mapRegion=current().area;if(view==='atlas')atlasRegion=current().area}
 else if(b.dataset.room){travel(byId(b.dataset.room));view='world'}
 else if(b.dataset.area){mapRegion=Number(b.dataset.area);view='map'}
 else if(b.dataset.story){chooseStory(b.dataset.story,Number(b.dataset.choice))}
 else if(b.dataset.chapter){finishChapter(b.dataset.chapter)}
 else if(b.dataset.encadvance){const e=encounterHere(),r=byId(e.target);if(encounterStage(e)===1&&current().id===e.target&&state.inventory.includes(r.item.id)&&state.done.includes('study_'+e.target)){state.encounterStages[e.id]=2;save();view='encounters'}}
 else if(b.dataset.encchoice!==undefined){chooseEncounter(Number(b.dataset.encchoice))}
 else if(b.dataset.storytravel!==undefined){const a=STORY.arcs[Number(b.dataset.storytravel)];if(a){const room=a.stages[Math.min(storyStage(a),2)].room;travel(byId(room));view='stories'}}
 else if(b.dataset.wear)wear(b.dataset.wear)
 else if(b.dataset.act){const a=b.dataset.act;if(a==='talk')talk();if(a==='take')take();if(a==='equip'){if(state.inventory.includes(current().item.id))wear(current().item.id);else message('Neem eerst het voorwerp.')}if(a==='practice'){view='practice';nextQuiz()}if(a==='nextquiz')nextQuiz();if(a==='bagprev')bagPage--;if(a==='bagnext')bagPage++;}else return;
 if(b.dataset.view||b.dataset.room||b.dataset.area){const drawer=document.querySelector('.tool-drawer');if(drawer)drawer.open=false;}
 render()}
document.addEventListener('click',act);
document.getElementById('main-command-form').addEventListener('submit',e=>{e.preventDefault();const input=$('main-command');const value=input.value.trim();if(!value)return;mudHistory.push(value);if(mudHistory.length>80)mudHistory.shift();mudHistoryIndex=mudHistory.length;input.value='';command(value);render();input.focus();});
document.getElementById('main-command').addEventListener('keydown',e=>{if(e.key!=='ArrowUp'&&e.key!=='ArrowDown')return;if(!mudHistory.length)return;e.preventDefault();mudHistoryIndex=Math.max(0,Math.min(mudHistory.length,mudHistoryIndex+(e.key==='ArrowUp'?-1:1)));e.currentTarget.value=mudHistory[mudHistoryIndex]||'';});
document.addEventListener('submit',e=>{if(e.target.id==='createform'){e.preventDefault();const fd=new FormData(e.target);const name=String(fd.get('charname')||'').trim().slice(0,60),gender=String(fd.get('gender')||'unspecified');if(!name){alert('Vul een naam in.');return}state.profile={name,gender:['female','male','nonbinary','unspecified'].includes(gender)?gender:'unspecified'};const slot=slots.find(x=>x.id===activeSlot);if(slot)slot.name=name;save();view='character';render();return}if(e.target.id==='answerform'){e.preventDefault();checkAnswer($('answer').value);render()}else if(e.target.id==='encwordform'){e.preventDefault();answerEncounterWord($('encword').value);render()}else if(e.target.id==='encsentenceform'){e.preventDefault();answerEncounterSentence($('encsentence').value);render()}else if(e.target.id==='schoolform'){e.preventDefault();schoolAnswer($('schoolanswer').value);render()}else if(e.target.id==='sentenceform'){e.preventDefault();answerSentence($('sentenceanswer').value);render()}});
document.addEventListener('change',e=>{if(e.target.id==='magic-highlight'){adjustMagic('highlight',e.target.value);render();return}if(e.target.id==='magic-help'){adjustMagic('help',e.target.value);render();return}if(e.target.id==='noun-highlight'){state.magicSettings.nouns=e.target.checked;save();render();return}if(e.target.id==='save-import-file'){void handleImport(e.target.files[0]);e.target.value='';return}if(e.target.id==='atlas-picker'){atlasRegion=Number(e.target.value);render()}else if(e.target.id==='region-picker'){mapRegion=Number(e.target.value);render()}else if(e.target.id==='school-picker'){schoolTopic=Number(e.target.value);schoolFeedback='';schoolShowModel=false;render()}});
document.addEventListener('input',e=>{const id=e.target.id;if(id!=='verb-search'&&id!=='word-search')return;const value=e.target.value;const pos=e.target.selectionStart;if(id==='verb-search')verbSearch=value;else wordSearch=value;render();const el=$(id);el.focus();el.setSelectionRange(pos,pos)});
document.addEventListener('keydown',e=>{if(['INPUT','TEXTAREA','SELECT'].includes(document.activeElement?.tagName))return;const dir={ArrowUp:'noord',ArrowDown:'zuid',ArrowLeft:'west',ArrowRight:'oost'}[e.key];if(!dir||view!=='world')return;e.preventDefault();command(dir);render()});
$('reset').addEventListener('click',()=>{if(confirm('Dit wist de voortgang van het actieve personage. Exporteer eerst een back-up indien nodig. Doorgaan?')){state=fresh();quiz=null;feedback='';log.length=0;log.push('Je begint opnieuw.');view='world';save();render()}});
// v9.2: Startup is always a deliberate character choice; no automatic saves.
const gate=$('character-gate');
const gateError=text=>{$('character-gate-error').textContent=text};
function showCharacterGate(){
 characterSelected=false;document.body.classList.add('select-character');gate.hidden=false;
 $('character-name').focus();
 const entries=new Map();
 slots.forEach(x=>entries.set(x.id,{id:x.id,name:x.name}));
 diskCharacters.forEach(x=>entries.set(x.id,x));
 $('character-list').innerHTML=[...entries.values()].map(x=>`<button type="button" data-pickchar="${esc(x.id)}">${esc(x.name)} <small>(${esc(x.id)})</small></button>`).join('');
}
async function enterCharacter(id){
 const found=diskCharacters.find(x=>x.id===id);
 if(!slots.some(x=>x.id===id))slots.push({id,name:found?.name||id});
 activeSlot=id;
 let local=null,disk=null;
 const rawLocal=parseJSON(localStorage.getItem(saveKey(id)));
 if(rawLocal){try{local=normalizeState(rawLocal)}catch(e){gateError('Lokale opslag beschadigd. Probeer een schijfback-up.');return}}
 if(found){
   try{const env=await apiRequest(encodeURIComponent(id));disk=normalizeState(env.state)}
   catch(e){gateError('Schijfbestand kan niet gelezen worden; niets is overschreven.');return}
 }
 if(!local&&!disk){gateError('Geen bewaard personage gevonden. Maak een nieuw personage.');return}
 let loaded=disk||local;
 if(local&&disk&&JSON.stringify(local)!==JSON.stringify(disk)){
   // Disk is shared with terminal; don't overwrite divergent progress implicitly.
   const useDisk=confirm('Browser- en schijfvoortgang verschillen. OK = gedeeld schijfbestand (ook terminal). Annuleren = lokale browsergegevens. Maak vooraf een back-up als je twijfelt.');
   loaded=useDisk?disk:local;
 }
 state=loaded;rememberSlots();characterSelected=true;
 document.body.classList.remove('select-character');gate.hidden=true;
 view='world';quiz=null;feedback='';log.length=0;
 message('Welkom terug, '+(state.profile.name||found?.name||id)+'! Typ kijk om rond te kijken.');render();
 $('main-command').focus();
}
$('load-character-form').addEventListener('submit',async e=>{
 e.preventDefault();const name=$('character-name').value.trim().toLocaleLowerCase('nl-BE');
 const entries=[...new Map([...slots,...diskCharacters].map(x=>[x.id,x])).values()];
 const found=entries.filter(x=>x.name.trim().toLocaleLowerCase('nl-BE')===name||x.id.toLowerCase()===name);
 if(found.length!==1){gateError(found.length?'Meerdere personages met die naam. Kies er een uit de lijst.':'Personage niet gevonden. Controleer de naam of maak een nieuw personage.');return}
 await enterCharacter(found[0].id);
});
$('character-list').addEventListener('click',async e=>{const b=e.target.closest('[data-pickchar]');if(b)await enterCharacter(b.dataset.pickchar)});
$('new-character-form').addEventListener('submit',e=>{
 e.preventDefault();if(slots.length>=20){gateError('Maximum 20 personages.');return}
 const name=$('new-character-name').value.trim().slice(0,60);
 if(!name){gateError('Vul een naam in.');return}
 const all=[...slots,...diskCharacters];
 if(all.some(x=>x.name.toLocaleLowerCase('nl-BE')===name.toLocaleLowerCase('nl-BE'))){gateError('Deze naam bestaat al. Kies Laden om dat personage te openen.');return}
 let id;do{id='slot_'+Math.random().toString(36).slice(2,11)}while(all.some(x=>x.id===id));
 const gender=$('new-character-gender').value;
 const newState=fresh();newState.profile={name,gender:['female','male','nonbinary','unspecified'].includes(gender)?gender:'unspecified'};
 slots.push({id,name});activeSlot=id;state=newState;
 characterSelected=true;document.body.classList.remove('select-character');gate.hidden=true;
 view='world';quiz=null;feedback='';log.length=0;
 message('Welkom, '+name+'! Typ help voor uitleg.');save();render();$('main-command').focus();
});
async function initializeCharacters(){
 document.body.classList.add('select-character');gate.hidden=false;
 try{const resp=await fetch('/api/characters');if(!resp.ok)throw Error('server');const info=await resp.json();diskCharacters=Array.isArray(info.characters)?info.characters.filter(x=>validSlot(x.id)&&typeof x.name==='string'):[]}
 catch(e){diskCharacters=[];gateError('Schijfpersonages konden niet worden opgehaald; browseropslag blijft beschikbaar.')}
 showCharacterGate();
}
void initializeCharacters();
