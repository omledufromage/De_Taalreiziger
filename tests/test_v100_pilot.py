import sys,tempfile,io,contextlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import echo  # noqa: E402
import echo_switch; echo_switch.apply(echo)  # these checks read the terse lines (default `uit`); TAALREIZIGER_TEST_ECHO=volledig runs them with the echo on, see tests/echo_switch.py
from taalreiziger import terminal
from taalreiziger.engine import foundation
from taalreiziger.engine.professions import JOBS
original=(terminal.SAVES, terminal.BACKUPS)
with tempfile.TemporaryDirectory() as tmp:
 terminal.SAVES=Path(tmp)/'saves';terminal.BACKUPS=terminal.SAVES/'backups'
 s=terminal.fresh();s['profile']={'name':'Proef','gender':'unspecified','race':'elf','specialisation':'geleerde'};s['room']='fd_wd_market';s['visited'].append(s['room']); terminal.persist('test',s)
 g=terminal.Game('test')
 def cmd(x):
  capture=io.StringIO()
  with contextlib.redirect_stdout(capture):g.run(x)
  return capture.getvalue()
 assert 'Koopvrouw Linde' in cmd('bekijk koopvrouw linde')
 assert 'donker krullend' in cmd('onderzoek linde')
 assert 'de rugzak' in cmd('prijzen')
 assert purse.purse_value(g.s['foundation'])==300
 assert 'Gekocht' in cmd('koop rugzak')
 assert 'Gekocht' in cmd('koop brood')
 assert purse.purse_value(g.s['foundation'])==212
 assert 'Je stopt' in cmd('leg brood in rugzak')
 assert 'het brood' in cmd('onderzoek rugzak')
 assert 'Je haalt' in cmd('haal brood uit rugzak')
 assert 'Verkocht' in cmd('verkoop brood')
 assert purse.purse_value(g.s['foundation'])==215
 g.s['room']='fd_wd_guild';g.save()
 assert 'huidige beroep' in cmd('beroep')
 assert 'betaalde opleiding' in cmd('beroep geleerde')
 for job in JOBS['geleerde']:
  output=cmd('werk'); assert job['text'] in output,(job['id'],output)
  before=purse.purse_value(g.s['foundation'])
  assert 'Tip:' in cmd('werk antwoord onzin')
  assert purse.purse_value(g.s['foundation'])==before
  assert 'niet de gezochte' not in cmd('werk antwoord '+job['answers'][0])
  assert purse.purse_value(g.s['foundation'])==before+25
 assert 'reiskas' in cmd('werk')
 assert purse.purse_value(g.s['foundation'])==215+3*25
 assert len(g.s['foundation']['learning_evidence'])==3
 assert g.s['foundation']['profession_xp']=={'geleerde':3}
 g.s['room']='fd_wd_stop';g.save()
 assert 'koopvrouw' in cmd('opdracht start').lower()
 assert 'prijs' in cmd('opdracht lees')
 coins=purse.purse_value(g.s['foundation'])
 assert 'Herlees' in cmd('opdracht antwoord gewone 40')
 assert purse.purse_value(g.s['foundation'])==coins
 assert 'Herlees' not in cmd('opdracht antwoord gewone 40 2')
 assert purse.purse_value(g.s['foundation'])==coins
 assert g.s['foundation']['quest_state']=='delivery'
 clock=g.s['worldClock'].copy()
 assert '48 uur' in cmd('reis gewone')
 assert g.s['room']=='fd_nw_stop'
 assert purse.purse_value(g.s['foundation'])==coins-40
 assert g.s['worldClock']!=clock
 assert 'Koetsier Daan' in cmd('bekijk koetsier daan')
 assert terminal.load('test')['foundation']['profession_xp']['geleerde']==3
 assert terminal.load('test')['room']=='fd_nw_stop'
 # Career earnings persist during the completed parcel trip
 g.s['room']='fd_nw_guild';g.save()
 assert 'ontvanger' in cmd('opdracht afleveren verkeerde persoon').lower() or 'Kijk wie' in cmd('opdracht afleveren verkeerde persoon')
 assert 'Bibliothecaris Fien' in cmd('onderzoek fien')
 assert 'neemt het pakket' in cmd('opdracht afleveren fien')
 assert g.s['foundation']['quest_state']=='complete'
 assert purse.purse_value(g.s['foundation'])==coins+70
 assert 'reiskas' in cmd('werk')
 # NPC check whole pilot
 assert all(terminal.ROOMS[x]['npc_description'] for x in foundation.MARKETS | foundation.GUILDS | foundation.STOPS | foundation.FIND_SPOTS)
 terminal.SAVES,terminal.BACKUPS=original
print('PASS pilot: NPC examination, purchases, bag, resale, paid first training, three distinct jobs, wrong-answer recovery, travel and persistence')
