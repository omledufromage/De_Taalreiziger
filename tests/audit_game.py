from pathlib import Path
import json,collections,re,subprocess,sys,tempfile,shutil,os,importlib.util,builtins
P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P)); sys.path.insert(0, str(P / 'src'))
from taalreiziger.paths import DATA_DIR
W=json.loads((DATA_DIR / 'world_export.json').read_text());R=W['rooms']; by={r['id']:r for r in R};L=json.loads((DATA_DIR / 'noun_lexicon.json').read_text()); notes=[]
manifest=json.loads((DATA_DIR / 'world_manifest.json').read_text())
assert len(R)==len(by)==manifest['rooms']
assert len(W['areas'])==manifest['regions'] and len(W['districts'])==manifest['subregions']
assert all(r.get('intro') and r.get('name') for r in R)
assert all(t in by for r in R for t in r['exits'].values())
seen={'r0_0_0'};stack=['r0_0_0']
while stack:
 for id in by[stack.pop()]['exits'].values():
  if id not in seen:seen.add(id);stack.append(id)
assert len(seen)==manifest['room_exit_reachability'],(len(seen),set(by)-seen)
sys.path.insert(0,str(P)); sys.path.insert(0, str(P / 'src'))
from taalreiziger.engine import foundation, geography
from taalreiziger import terminal
seen2 = geography.reachable('r0_0_0', by, terminal.LEGACY_AREAS, foundation.travel_services, True, True)
assert seen2 == by.keys(), set(by) - seen2
print('WORLD rooms/areas/subregions',len(R),len(W['areas']),len(W['districts']),'reachable',len(seen),'unique intro',len(set(r['intro'] for r in R)))
print('NPC rooms',sum(bool(r['npc']) for r in R),'distinct dialogues',len(set(r['dialogue'] for r in R if r['npc'])))
print('objects collectible',sum(r['item'].get('collectible',False) for r in R),'scenery',sum(not r['item'].get('collectible',False) for r in R))
# All physical objects are explicitly marked; no person/abstract word in takeable item set.
not_portable={'de buur','de vriend','de vrouw','hallo','bedankt','de stilte','de statistiek','het bewustzijn'}
assert not any(r['item'].get('collectible',False) and r['item']['nl'] in not_portable for r in R)
# Exercise answer articles should match their reference entries when recognized.
contrad=[]
for r in R:
 for item in r['words']+[r['item']]:
  m=re.match(r'^(de|het) (.+)$',item['nl'])
  if m and m[2] in L and L[m[2]]['article']!=m[1]:
   if not (m[2] in {'binnenhof'}):contrad.append((r['id'],item['nl'],L[m[2]]['article']))
assert not contrad,contrad[:10]
# Plain rules: diminutives het, plurals de, nouns with explicit article in prose match labels.
wrong_diminutives=[k for k,v in L.items() if k.endswith(('je','tje','pje','kje','etje')) and v['article']!='het']
wrong_plural=[k for k,v in L.items() if v.get('pluralOf') and v['article']!='de']
assert not wrong_diminutives,wrong_diminutives
assert not wrong_plural,wrong_plural
for k,v in {'dorp':'het','ziekenhuis':'het','buurthuis':'het','tuinpad':'het','veld':'het','ouderschap':'het','marktplein':'het','café':'het','dieren':'de','kinderen':'de','raam':'het'}.items():assert L[k]['article']==v,(k,L[k])
unknown_context=[];unseen=set()
for r in R:
 for field in ['intro','dialogue']:
  for art,word in re.findall(r'\b(de|het)\s+([\wÀ-ÿ]+)\b',r[field],re.I):
   if word.casefold() in L and L[word.casefold()]['article']!=art.lower():
    unknown_context.append((r['id'],art,word,L[word.casefold()]['article']))
   elif word.casefold() not in L:unseen.add((art.lower(),word.casefold()))
assert not unknown_context,unknown_context[:20]
print('LEXICON entries',len(L),'explicit prose disagreements',len(unknown_context),'raw article+next-token not in dictionary',len(unseen))
# Test standardized answer grading and typo / article / alternative logic.
sys.path.insert(0,str(P)); sys.path.insert(0, str(P / 'src'))
from taalreiziger.language.answer_quality import grade
assert grade('de buur',['de buur'],True)=='correct'
assert grade('buurr',['de buur'],True)=='typo'
assert grade('het buur',['de buur'],True)=='wrong_article'
assert grade('de boom',['de buur'],True)=='incorrect'
assert grade('Hoewel de brug gesloten was vonden we een andere route', ['Hoewel de brug gesloten was, vonden we een andere route.'])=='correct'
assert grade('de leerkracht',['de juf','de leerkracht'],True)=='correct'
assert len(json.loads((DATA_DIR / 'sentence_models.json').read_text()))==136
print('ANSWER QUALITY exact/typo/article/alternatives/punctuation OK')
for f in ['terminal.py','src/taalreiziger/terminal.py','src/taalreiziger/engine/world_clock.py','src/taalreiziger/language/answer_quality.py']:subprocess.run([sys.executable,'-m','py_compile',str(P/f)],check=True)
for f in ['data.js','quality_data.js','quality_story.js','noun_lexicon.js','answer_quality.js','wilderness.js','room_prose.js','sentence_models.js']:subprocess.run(['node','--check',str(P/'legacy/world_generator'/f)],check=True)
print('SYNTAX Python and JavaScript OK')
# Terminal exercise and save state test in temporary folder; DO NOT touch users' saves.
from taalreiziger import terminal
with tempfile.TemporaryDirectory() as tmp:
 original=(terminal.SAVES,terminal.BACKUPS)
 terminal.SAVES=Path(tmp)/'saves';terminal.BACKUPS=terminal.SAVES/'backups'
 st=terminal.fresh();st['profile']['name']='Audit';terminal.persist('audit',st)
 g=terminal.Game('audit');g.run('lidwoorden uit');assert not g.s['magicSettings']['nouns'];g.run('lidwoorden aan');assert g.s['magicSettings']['nouns']
 g.run('noord');assert g.s['room'] in by
 assert g.s['worldClock']['minute']!=480
 g.run('kaart');g.run('tijd');g.run('tips uit');assert not g.s['wilderness']['tips']
 assert terminal.load('audit')['room']==g.s['room']
 terminal.SAVES,terminal.BACKUPS=original
print('TERMINAL integration: movement, date, noun toggles, tips, save OK')
# JS cross-reference validation with all shipped data sources loaded.
js='''const fs=require('fs'),vm=require('vm');const P=process.argv[1];const ctx={window:{}};vm.createContext(ctx);for(const f of ['data.js','story_data.js','encounters.js','school_data.js','expeditions.js','wilderness.js','room_prose.js','quality_data.js','quality_story.js','noun_lexicon.js','answer_quality.js','sentence_models.js']) vm.runInContext(fs.readFileSync(P+'/'+f,'utf8'),ctx,{filename:f});const w=ctx.window.WORLD,lookup=new Map(w.rooms.map(r=>[r.id,r])); if(w.rooms.length!==2176)throw Error('JS rooms changed');let err=[];for(const a of ctx.window.STORY_DATA.arcs){for(const st of a.stages){if(!lookup.has(st.room))err.push('missing story '+st.room);if(st.requires_item&&!lookup.get(st.room).item.collectible)err.push('story item inaccessible '+st.room);}}for(const e of ctx.window.ENCOUNTERS.encounters){if(!lookup.has(e.target))err.push('encounter target '+e.target)}if(err.length)throw Error(err.slice(0,6).join('; '));if(Object.keys(ctx.window.SENTENCE_MODELS||{}).length!==136)throw Error('sentence models missing');console.log(JSON.stringify({rooms:w.rooms.length,areas:w.areas.length,stories:ctx.window.STORY_DATA.arcs.length,encounters:ctx.window.ENCOUNTERS.encounters.length,lexicon:Object.keys(ctx.window.NOUN_LEXICON).length}));'''
p=subprocess.run(['node','-e',js,str(P/'legacy/world_generator')],text=True,capture_output=True)
assert p.returncode==0,p.stderr
print('WORLD DATA REFERENCES',p.stdout.strip())
print('AUDIT TESTS PASSED')
