"""Recovery from zero currency at every caravan hub, plus atlas/transport single source."""
from pathlib import Path
import sys, tempfile, io, contextlib
p=Path(__file__).resolve().parents[1];sys.path.insert(0,str(p)); sys.path.insert(0, str(p / 'src'))
from taalreiziger.engine import purse
from taalreiziger import terminal
from taalreiziger.engine import foundation
from fare_recovery import earn_fare
with tempfile.TemporaryDirectory() as tmp:
 old=(terminal.SAVES,terminal.BACKUPS);terminal.SAVES=Path(tmp)/'s';terminal.BACKUPS=terminal.SAVES/'b'
 terminal.persist('economy',terminal.fresh());g=terminal.Game('economy')
 def cmd(c):
  with contextlib.redirect_stdout(io.StringIO()) as buf:g.run(c)
  return buf.getvalue()
 atlas=cmd('atlas')
 for origin,targets in foundation.ROAD_LINKS.items():
  for dest,edge in targets.items():
   a,b=foundation.STOP_NAMES[origin],foundation.STOP_NAMES[dest]
   assert f'{a} ↔ {b}' in atlas or f'{b} ↔ {a}' in atlas,(a,b)
 for prefix in ('fd_wd','fd_nw','fd_df','fd_ls','fd_ll','fd_am','fd_tr','fd_yt','fd_lo','fd_mi'):
  guild,stop,market=((prefix+'_r08',prefix+'_stop',prefix+'_r07') if prefix in ('fd_tr','fd_yt','fd_lo','fd_mi') else (prefix+'_'+suffix for suffix in ('guild','stop','market')))
  assert all(k in terminal.ROOMS for k in (guild,stop,market))
  g.s['room']=stop
  g.s['foundation']['purse'] = purse.from_legacy(0)
  g.save()
  target=next(iter(foundation.ROAD_LINKS[stop]));dest=foundation.STOP_NAMES[target]
  cost=foundation.ROAD_LINKS[stop][target]['price']
  earn_fare(g, cmd, cost)
  balance=purse.purse_value(g.s['foundation'])
  assert dest in cmd('reis '+dest.casefold()+' gewone')
  assert g.s['room']==target
  assert purse.purse_value(g.s['foundation'])==balance-cost
  assert terminal.load('economy')['room']==target
 terminal.SAVES,terminal.BACKUPS=old
print('PASS alpha7: all ten stops can recover fares from zero coins; incorrect work earns nothing; route atlas matches every implemented link')
