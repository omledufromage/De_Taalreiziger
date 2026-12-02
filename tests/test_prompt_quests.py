"""Persistent prompt and unified room-quest tracking smoke test."""
from pathlib import Path
import sys,tempfile,contextlib,io
sys.path.insert(0,str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger import terminal
s=terminal.fresh();r=terminal.ROOMS[s['room']]
assert '4 Alturiak 1490 DR' in terminal.prompt_text(s,r)
assert 'N Z O' in terminal.prompt_text(s,r)
assert 'Geen opdracht' in terminal.prompt_text(s,r)
with tempfile.TemporaryDirectory() as d:
 old=(terminal.SAVES,terminal.BACKUPS);terminal.SAVES=Path(d)/'s';terminal.BACKUPS=terminal.SAVES/'b';terminal.persist('q',s);g=terminal.Game('q')
 def cmd(text):
  with contextlib.redirect_stdout(io.StringIO()) as o:g.run(text)
  return o.getvalue()
 assert 'quest neem <titel>' in cmd('quest neem')
 assert 'Hier beschikbaar' in cmd('quest aanbod')
 assert not g.s['acceptedQuests']
 assert 'Opdracht aanvaard' in cmd('quest neem 1')
 assert len(g.s['acceptedQuests'])==1 and g.s['trackedQuest']==r['quests'][0]['id']
 assert 'Opdracht aanvaard' in cmd('quest neem 1')
 assert len(g.s['acceptedQuests'])==2
 assert 'Je volgt' in cmd('quest volg 1')
 assert g.s['trackedQuest']==r['quests'][0]['id']
 g.s['done'].append(g.s['trackedQuest'])
 assert '✓' in terminal.prompt_text(g.s,r)
 for mode in ('minimaal','standaard','uitgebreid','uit'):
  g.s['promptMode']=mode
  assert terminal.prompt_text(g.s,r).endswith('>> ')
 assert terminal.prompt_text(g.s,r)=='>> '
 g.s['promptMode']='uitgebreid';assert 'Kamers' in terminal.prompt_text(g.s,r)
 assert 'Geen opdracht' in cmd('quest stop')
 assert g.s['trackedQuest'] is None and len(g.s['acceptedQuests'])==2
 assert terminal.quest_lookup('does_not_exist') is None
 terminal.SAVES,terminal.BACKUPS=old
print('PASS: room quests, unified prompt, following, completion, modes, saved state')
