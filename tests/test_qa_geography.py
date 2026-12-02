"""Current alpha5 connectivity and traceable educational gateway contract."""
from pathlib import Path
import json,sys,tempfile,io,contextlib
p=Path(__file__).resolve().parents[1];sys.path.insert(0,str(p)); sys.path.insert(0, str(p / 'src'))
from taalreiziger.paths import DATA_DIR
from taalreiziger import terminal
from taalreiziger.engine import foundation, geography
w=json.loads((DATA_DIR / 'world_export.json').read_text());reg=json.loads((DATA_DIR / 'legacy_region_registry.json').read_text());R={r['id']:r for r in w['rooms']}
manifest=json.loads((DATA_DIR / 'world_manifest.json').read_text())
assert len(R)==manifest['rooms']
assert len(reg['entries'])==33
assert len({x['legacy_area_id'] for x in reg['entries']})==33
assert all(x['status']=='legacy_unreviewed' for x in reg['entries'])
assert all(x['access_mode'] in {'modern_practice','historical_exhibit','fictional_book','literary_study','research_simulation'} for x in reg['entries'])
for entry in reg['entries']:
 a=w['areas'][entry['legacy_area_id']]
 assert entry['legacy_hub']==a['hub']
 assert entry['entry_room'] in R
 assert R[entry['entry_room']]['exits'][entry.get('entry_exit',f'leerwereld {a["id"]+1}')]==a['hub']
 assert R[a['hub']]['exits'][entry.get('return_exit','terug naar de instelling')]==entry['entry_room']
assert 'zuid' in R['fd_wd_gate']['exits']
assert R['fd_wd_gate']['exits']['zuid']=='fd_wd_knowledge_court'
assert R['fd_wd_knowledge_court']['exits']['noord']=='fd_wd_gate'
# World is traversable by real walking plus the actual working caravan route.
walk={'r0_0_0'};todo=list(walk)
while todo:
 for x in R[todo.pop()]['exits'].values():
  if x not in walk:walk.add(x);todo.append(x)
assert len(walk)==manifest['room_exit_reachability'],(len(walk),set(R)-walk)
full = geography.reachable('r0_0_0', R, terminal.LEGACY_AREAS, foundation.travel_services, True, True)
assert full == R.keys()
assert foundation.ROUTES['gewone']['price']>0 and foundation.ROUTES['gewone']['hours']>0
# A real terminal path: physical city street then educational simulation then return.
with tempfile.TemporaryDirectory() as tmp:
 old=(terminal.SAVES,terminal.BACKUPS);terminal.SAVES=Path(tmp)/'s';terminal.BACKUPS=terminal.SAVES/'backup'
 s=terminal.fresh();s['room']='fd_wd_gate';terminal.persist('qa',s);g=terminal.Game('qa')
 def command(c):
  out=io.StringIO()
  with contextlib.redirect_stdout(out):g.run(c)
  return out.getvalue()
 assert 'INSTELLINGEN' in command('instellingen')
 assert 'uitgezet' in command('reis regio 29')
 assert g.s['room']=='fd_wd_gate'
 command('zuid');assert g.s['room']=='fd_wd_knowledge_court'
 command('west');assert g.s['room']=='fd_wd_museum'
 command('zuid');assert g.s['room']=='fd_wd_memorial_gallery'
 assert 'leerwereld 29' in command('kaart')
 command('ga leerwereld 29');assert g.s['room']=='r28_0_0'
 command('ga terug naar de instelling');assert g.s['room']=='fd_wd_memorial_gallery'
 assert terminal.load('qa')['room']=='fd_wd_memorial_gallery'
 terminal.SAVES,terminal.BACKUPS=old
print(f'PASS: 33 reciprocal curated institution gateways; {len(walk):,} exit-reachable / {len(full):,} multimodal rooms; terminal map, deprecation and museum traversal')
