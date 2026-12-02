"""Regression: four pre-existing cases survive migration out of the zaak namespace."""
import sys,io,tempfile,contextlib
from pathlib import Path
p=Path(__file__).resolve().parents[1];sys.path.insert(0,str(p)); sys.path.insert(0, str(p / 'src'))
from taalreiziger import terminal
from taalreiziger.quests import narrative_cases
assert set(['verdwijning','vrijspraak','kruid','overstroming']).issubset(narrative_cases.CASES)
with tempfile.TemporaryDirectory() as tmp:
 old=(terminal.SAVES,terminal.BACKUPS);terminal.SAVES=Path(tmp)/'s';terminal.BACKUPS=terminal.SAVES/'b'
 state=terminal.fresh();terminal.persist('a6',state);g=terminal.Game('a6')
 def cmd(c):
  with contextlib.redirect_stdout(io.StringIO()) as out:g.run(c)
  return out.getvalue()
 for key in ('verdwijning','vrijspraak','kruid','overstroming'):
  task=narrative_cases.CASES[key]
  g.s['room']=task['start'];g.save()
  assert task['title'] in cmd('quest neem')
  for clue in task['clues']:
   g.s['room']=clue['id'];g.save();assert clue['text'] in cmd('onderzoek '+clue['feature'])
   assert 'Getuigenverklaring' in cmd('praat '+clue['npc']+' over '+clue['topic'])
  assert 'niet' in cmd('quest antwoord onwaar')
  for q,accepted,hint in task['questions']:cmd('quest antwoord '+accepted[0])
  cmd('quest conclusie '+task['conclusion']['choice']+' '+task['conclusion']['source'])
  if key=='kruid':g.s['room']=task['clues'][1]['id'];cmd('neem stek')
  g.s['room']=task['start'];g.save();assert 'Beloning' in cmd('quest inleveren')
  assert g.s['foundation']['narrative_cases'][key]['complete']
 assert 'vervallen' in cmd('zaak vrijspraak lees')
 terminal.SAVES,terminal.BACKUPS=old
print('PASS: four alpha6 cases migrated to quest, specific source reading, witness dialogue and delayed one-time payout')
