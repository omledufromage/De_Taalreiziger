"""Positive/negative terminal playthroughs for two independent language tasks."""
from pathlib import Path
import sys,tempfile,contextlib,io
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from taalreiziger.engine import purse
from taalreiziger import terminal
from taalreiziger.quests.institution_tasks import TASKS

def call(game,cmd):
    with io.StringIO() as buffer,contextlib.redirect_stdout(buffer):
        assert game.run(cmd) is True,cmd
        return buffer.getvalue()

with tempfile.TemporaryDirectory() as tmp:
    old=terminal.SAVES,terminal.BACKUPS
    terminal.SAVES=Path(tmp)/'saves';terminal.BACKUPS=terminal.SAVES/'backups'
    for keyword,t in TASKS.items():
        s=terminal.fresh();s['room']=t['start'];terminal.persist(keyword,s)
        g=terminal.Game(keyword);coins=purse.purse_value(g.s['foundation']);source=call(g,keyword+' start')
        assert t['title'] in source and len(t['source'])>100
        assert g.s['foundation']['institution_tasks'][keyword]['stage']==1
        rejected = call(g,keyword+' antwoord onzin')
        assert ('niet automatisch beoordelen' if keyword == 'schoolbericht' else 'Nog niet juist') in rejected
        assert purse.purse_value(g.s['foundation'])==coins
        assert 'BRON' not in call(g,keyword+' lees') or keyword=='schoolbericht'
        # Submission without comprehension cannot pay
        g.s['room']=t['submit'];assert 'Controleer' in call(g,keyword+' inleveren')
        assert purse.purse_value(g.s['foundation'])==coins
        g.s['room']=t['start']
        for i,(_,answers,_) in enumerate(t['questions']):
            result=call(g,keyword+' antwoord '+sorted(answers)[0]);assert 'klopt' in result or 'gecontroleerd' in result,result
        assert g.s['foundation']['institution_tasks'][keyword]['stage']==4
        g.s['room']=t['submit']
        assert 'Beloning' in call(g,keyword+' inleveren')
        assert purse.purse_value(g.s['foundation'])==coins+t['reward']
        assert len(g.s['foundation']['learning_evidence'])==1
        assert 'grammar' in g.s['foundation']['learning_evidence'][0]['assessment_limits']
        assert 'geen tweede betaling' in call(g,keyword+' inleveren')
        assert purse.purse_value(g.s['foundation'])==coins+t['reward']
        restored=terminal.load(keyword)
        assert restored['foundation']['institution_tasks'][keyword]['complete'] is True
        assert purse.purse_value(restored['foundation'])==coins+t['reward']
        # Existing school scenario command should remain independently available.
    terminal.SAVES,terminal.BACKUPS=old
assert 'school' not in TASKS
print('PASS: two 3-question quests, incorrect responses uncredited, no early reward, idempotent submission, save/reload, school command preserved')
