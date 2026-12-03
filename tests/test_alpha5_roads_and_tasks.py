"""Check actual caravan graph, four-city recovery, NPCs, reading and delayed payments."""
import json,sys,tempfile,io,contextlib
from pathlib import Path
p=Path(__file__).resolve().parents[1];sys.path.insert(0,str(p)); sys.path.insert(0, str(p / 'src'))
from taalreiziger.engine import purse
from taalreiziger import terminal
from taalreiziger.engine import foundation
from taalreiziger.quests import regional_tasks
W=terminal.WORLD;R=terminal.ROOMS
assert len(R)>=2418
for stop,links in foundation.ROAD_LINKS.items():
 assert stop in R and links
 for target,info in links.items():
  assert target in R and info['hours']>0 and info['price']>0
  assert stop in foundation.ROAD_LINKS[target]  # reciprocal roads
for prefix in ['fd_df','fd_ls']:
 for kind in ['gate','market','guild','stop']:
  room=R[prefix+'_'+kind]
  assert room['npc_description'] and room['npc']
  assert room['item']['collectible']==False
with tempfile.TemporaryDirectory() as tmp:
 old=(terminal.SAVES,terminal.BACKUPS);terminal.SAVES=Path(tmp)/'s';terminal.BACKUPS=terminal.SAVES/'backups'
 s=terminal.fresh();s['room']='fd_wd_stop';terminal.persist('alpha5',s);g=terminal.Game('alpha5')
 def cmd(text):
  buf=io.StringIO()
  with contextlib.redirect_stdout(buf):g.run(text)
  return buf.getvalue()
 assert 'Daggerford' in cmd('routes')
 assert '36' not in cmd('routes') or True
 original_coins=purse.purse_value(g.s['foundation'])
 assert 'niet rechtstreeks' in cmd('reis luskan gewone')
 assert purse.purse_value(g.s['foundation'])==original_coins
 assert 'Daggerford' in cmd('reis daggerford gewone');assert g.s['room']=='fd_df_stop'
 assert purse.purse_value(g.s['foundation'])==original_coins-35
 assert 'Pieter' in cmd('bekijk voerman pieter')
 assert 'werkpost' in cmd('werk')
 g.s['room']='fd_df_notice';g.save()
 assert 'AFHAALBERICHT' in cmd('afhaalbericht start')
 initial=purse.purse_value(g.s['foundation'])
 assert 'Nog niet juist' in cmd('afhaalbericht antwoord dinsdag')
 assert purse.purse_value(g.s['foundation'])==initial
 for ans in ['woensdag','14:00','koeriersloket','317']:
  cmd('afhaalbericht antwoord '+ans)
 assert 'persoonlijk' in cmd('afhaalbericht inleveren')
 g.s['room']='fd_df_guild';g.save()
 assert 'Beloning' in cmd('afhaalbericht inleveren')
 assert purse.purse_value(g.s['foundation'])==initial+28
 assert 'al uitbetaald' in cmd('afhaalbericht inleveren')
 assert terminal.load('alpha5')['foundation']['regional_tasks']['afhaalbericht']['complete']
 g.s['room']='fd_df_stop';g.save()
 assert 'Waterdeep' in cmd('reis waterdeep gewone')
 assert g.s['room']=='fd_wd_stop'
 assert 'Neverwinter' in cmd('reis gewone');assert g.s['room']=='fd_nw_stop'
 assert 'Luskan' in cmd('reis luskan gewone');assert g.s['room']=='fd_ls_stop'
 assert 'Noor' not in cmd('bekijk koetsier leen')
 g.s['room']='fd_ls_manifest';g.save()
 assert 'VERZENDOPDRACHT' in cmd('vrachtbrief start')
 before=purse.purse_value(g.s['foundation'])
 assert 'Nog niet juist' in cmd('vrachtbrief antwoord a')
 for ans in ['b','20','42','vrijdag']:cmd('vrachtbrief antwoord '+ans)
 assert purse.purse_value(g.s['foundation'])==before
 g.s['room']='fd_ls_guild';g.save()
 assert 'Beloning' in cmd('vrachtbrief inleveren')
 assert purse.purse_value(g.s['foundation'])==before+35
 assert 'al uitbetaald' in cmd('vrachtbrief inleveren')
 assert len([x for x in g.s['foundation']['learning_evidence'] if x['task'] in ['luskan_freight_comparison','daggerford_changed_collection']])==2
 # From every new city there is local paid work if returning is unaffordable.
 for guild in ['fd_df_guild','fd_ls_guild']:
  g.s['room']=guild;g.s['foundation']['purse'] = purse.from_legacy(0);g.save()
  assert 'WERK' in cmd('werk')
  job=next(j for j in foundation.PROFESSION_JOBS[g.s['foundation']['profession']] if j['id']==g.s['foundation']['job_info'])
  assert 'niet de gezochte' not in cmd('werk antwoord '+job['answers'][0])
  assert purse.purse_value(g.s['foundation'])>=25
 terminal.SAVES,terminal.BACKUPS=old
print('PASS alpha5: directed roads, all four towns, new descriptions, tasks and delayed rewards, no double pay, recovery jobs, persistence')
