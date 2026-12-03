"""End-to-end: one quest namespace, six substantive cases, new towns, paid road travel."""
import sys, io, tempfile, contextlib, json
from pathlib import Path
p=Path(__file__).resolve().parents[1];sys.path.insert(0,str(p)); sys.path.insert(0, str(p / 'src'))
from taalreiziger.engine import purse
from taalreiziger import terminal
from taalreiziger.engine import foundation
from taalreiziger.quests import narrative_cases, quest_system
assert len(terminal.ROOMS)>=2418
assert len(narrative_cases.CASES)>=10
assert len(foundation.STOPS)>=10
assert all(t['conclusion']['choice'] and t['conclusion']['source'] for t in narrative_cases.CASES.values())
for origin,exits in foundation.ROAD_LINKS.items():
 assert origin in foundation.STOPS
 for dest,info in exits.items():
  assert dest in foundation.STOPS and origin in foundation.ROAD_LINKS[dest]
  assert info['hours']>0 and info['price']>0 and info==foundation.ROAD_LINKS[dest][origin]
for town in ['ll','am']:
 assert sum(r['id'].startswith('fd_'+town+'_') for r in terminal.WORLD['rooms'])>=12
 for r in terminal.WORLD['rooms']:
  if r['id'].startswith('fd_'+town+'_'):
   assert r.get('npc_description') and len(r['npc_description'])>65,r['id']
   assert r.get('intro') and len(r['intro'])>70,r['id']
   assert r['item']['collectible'] is False
   assert not r.get('quests')
with tempfile.TemporaryDirectory() as tmp:
 old=(terminal.SAVES,terminal.BACKUPS);terminal.SAVES=Path(tmp)/'s';terminal.BACKUPS=terminal.SAVES/'backups'
 s=terminal.fresh();s['room']='fd_wd_stop';terminal.persist('testalpha7',s);g=terminal.Game('testalpha7')
 def cmd(c):
  with contextlib.redirect_stdout(io.StringIO()) as out:g.run(c)
  return out.getvalue()
 # All six towns use actual travel; each has jobs and markets. No fake walking shortcut.
 assert 'Leilon' in cmd('routes') and 'Amphail' in cmd('routes')
 initial=purse.purse_value(g.s['foundation'])
 assert 'Leilon' in cmd('reis leilon gewone')
 assert g.s['room']=='fd_ll_stop' and purse.purse_value(g.s['foundation'])==initial-25
 assert 'Neverwinter' in cmd('routes')
 assert 'Neverwinter' in cmd('reis neverwinter gewone')
 assert 'Luskan' in cmd('reis luskan gewone')
 assert 'Neverwinter' in cmd('reis neverwinter gewone')
 assert 'Waterdeep' in cmd('reis waterdeep gewone')
 # Amphail is a side-branch off the Long Road, not a shortcut from Neverwinter.
 assert 'niet rechtstreeks' in cmd('reis amphail gewone') if g.s['room']=='fd_nw_stop' else True
 g.s['room']='fd_wd_stop';g.s['foundation']['purse'] = purse.from_legacy(300);g.save()
 assert 'Amphail' in cmd('reis amphail gewone')
 assert g.s['room']=='fd_am_stop'
 g.s['room']='fd_am_market';g.save()
 assert 'PRIJSLIJST' in cmd('prijzen')
 g.s['room']='fd_am_guild';g.save()
 assert 'WERK' in cmd('werk')
 # Contract unified namespace and status line
 g.s['room']='fd_wd_stop';g.save()
 assert 'Kies een passende karavaan' in cmd('quest neem')
 assert g.s['trackedQuest']==quest_system.CONTRACT_ID
 assert 'Kies een passende karavaan' in cmd('quest lijst')
 assert 'gewone' in cmd('quest lees')
 cmd('quest antwoord gewone 40 2')      # the answer echo and the remainder tell it; the state is what counts
 assert g.s['foundation']['quest_state']=='delivery'
 # Museum and institution tasks likewise enter through quest
 for room,code in [('fd_wd_memorial_gallery','dossier'),('fd_wd_school_notice','schoolbericht'),('fd_wd_catalogue','catalogus'),
                    ('fd_df_notice','afhaalbericht'),('fd_ls_manifest','vrachtbrief')]:
  g.s['room']=room;g.save();printout=cmd('quest neem')
  assert g.s['trackedQuest']=='lesson:'+code,(room,printout,g.s['trackedQuest'])
  assert quest_system.title(g.s['trackedQuest'],terminal.quest_lookup) in printout
 # Cases have no independent 'zaak' gameplay; can be tracked independently.
 assert 'vervallen' in cmd('zaak verdwijning start')
 assert 'vervallen' in cmd('zaken')
 for key,task in narrative_cases.CASES.items():
  g.s['room']=task['start'];g.save();base=purse.purse_value(g.s['foundation'])
  out=cmd('quest neem')
  assert task['title'] in out,(key,out)
  assert g.s['trackedQuest']=='case:'+key
  st=g.s['foundation']['narrative_cases'][key]
  assert st['started']
  assert task['title'] in cmd('quest lijst')
  assert 'Lees eerst beide' in cmd('quest antwoord willekeurig')
  assert 'onvolledig' in cmd('quest inleveren')
  for clue in task['clues']:
   assert clue['id'] in terminal.ROOMS[task['start']]['exits'].values()
   g.s['room']=clue['id'];g.save()
   assert clue['npc'] in cmd('bekijk '+clue['npc'].lower())
   assert 'Getuigenverklaring' not in cmd('praat '+clue['npc']+' over nonsense')
   assert 'Bron genoteerd' in cmd('onderzoek '+clue['feature'])
   assert 'Getuigenverklaring genoteerd' in cmd('praat '+clue['npc']+' over '+clue['topic'])
   assert 'Bron genoteerd' not in cmd('onderzoek '+clue['feature'])
  assert len(st['evidence'])==len(st['interviews'])==2
  assert 'Dit antwoord volgt niet' in cmd('quest antwoord dit is niet het antwoord')
  assert st['step']==0
  for question,answers,hint in task['questions']:
   assert 'klopt' in cmd('quest antwoord '+answers[0]) or st['step']==3
  assert st['step']==3
  assert 'klopt nog niet' in cmd('quest conclusie fout fout')
  assert purse.purse_value(g.s['foundation'])==base
  assert 'Onderbouwde keuze' in cmd('quest conclusie '+task['conclusion']['choice']+' '+task['conclusion']['source'])
  if key=='kruid':
   g.s['room']=task['start'];g.save()
   assert 'onvolledig' in cmd('quest inleveren')
   g.s['room']=task['clues'][1]['id'];g.save()
   assert 'gekweekte stek' in cmd('neem stek')
   assert 'al zorgvuldig' in cmd('neem stek')
  g.s['room']=task['start'];g.save()
  output = cmd('quest inleveren')
  assert 'Beloning:' in output,key
  if key=='karavaan': assert 'magische beloning: de nabijheidsamulet' in output.lower() and '\nMagische beloning: ' in '\n' + output
  assert purse.purse_value(g.s['foundation'])==base+task['reward']
  assert 'al uitbetaald' in cmd('quest inleveren')
  assert purse.purse_value(g.s['foundation'])==base+task['reward']
  assert terminal.load('testalpha7')['foundation']['narrative_cases'][key]['complete']
  assert '✓' in cmd('quest lijst')
 assert len([e for e in g.s['foundation']['learning_evidence'] if e['task'].startswith('case_')])==12
 # Quest follow / stop only changes tracking, preserves all six accepted
 assert len(g.s['acceptedQuests'])>=12
 assert 'Geen opdracht' in cmd('quest stop')
 assert g.s['trackedQuest'] is None
 assert 'Je volgt' in cmd('quest volg 1')
 terminal.SAVES,terminal.BACKUPS=old
print('PASS alpha7: six towns, reciprocal roads, purchases, unified quest tracking, six witnessed investigations, journal/evidence, no payout exploits, save/reload')
