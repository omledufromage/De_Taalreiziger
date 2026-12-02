"""Language-first museum task: evidence, wrong answers, true route and one-time payment."""
from pathlib import Path
import sys,tempfile,contextlib,io
p=Path(__file__).resolve().parents[1];sys.path.insert(0,str(p)); sys.path.insert(0, str(p / 'src'))
from taalreiziger.engine import purse
from taalreiziger import terminal
with tempfile.TemporaryDirectory() as tmp:
 old=(terminal.SAVES,terminal.BACKUPS);terminal.SAVES=Path(tmp)/'save';terminal.BACKUPS=terminal.SAVES/'backups'
 s=terminal.fresh();s['room']='fd_wd_memorial_gallery';terminal.persist('museumqa',s);g=terminal.Game('museumqa')
 def cmd(x):
  out=io.StringIO()
  with contextlib.redirect_stdout(out):g.run(x)
  return out.getvalue()
 coins=purse.purse_value(g.s['foundation'])
 assert 'BRON A' in cmd('dossier start')
 assert 'BRON B' in cmd('dossier lees')
 assert 'Nog niet juist' in cmd('dossier antwoord b 1944 horen')
 assert purse.purse_value(g.s['foundation'])==coins
 assert '1917' in cmd('dossier antwoord a 1917 zelf')
 assert 'Bron B' in cmd('dossier lees')
 assert 'Nog niet juist' in cmd('dossier antwoord b 1917 zelf')
 assert '1944' in cmd('dossier antwoord b 1944 horen')
 assert 'museumhal' in cmd('dossier inleveren')
 cmd('noord');assert g.s['room']=='fd_wd_museum'
 assert 'Beloning: 3 zilverstukken' in cmd('dossier inleveren')
 assert purse.purse_value(g.s['foundation'])==coins+30
 assert g.s['foundation']['purse']['zilver']==3 and g.s['foundation']['purse']['koper']==0   # 3 silver coins, not 30 copper
 assert 'afgesloten' in cmd('dossier lees')
 assert 'al' in cmd('dossier start')
 assert purse.purse_value(g.s['foundation'])==coins+30
 assert terminal.load('museumqa')['foundation']['museum_dossier']=='complete'
 evidence=[e for e in g.s['foundation']['learning_evidence'] if e['task']=='museum_sources_1917_1944']
 assert len(evidence)==1 and evidence[0]['attempts']==4
 terminal.SAVES,terminal.BACKUPS=old
print('PASS museum: documentary source comparison, two stages, two wrong answers, no early payment, real delivery, saved completion, no repeated payout')
