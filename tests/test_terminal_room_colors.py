"""Terminal heading visual contract and per-room colours."""
import sys,io,contextlib,os,json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from taalreiziger import terminal
from taalreiziger.quests.linked_quest import Source
from taalreiziger.terminal_colors import dialogue, spoken_line
assert set(terminal.ROOM_SETTINGS)==set(terminal.ROOMS)
assert set(terminal.ROOM_SETTINGS.values())==set(terminal.SETTING_COLORS)
r=terminal.ROOMS['r0_0_0']
assert r['level']=='A1'
assert terminal.ROOM_SETTINGS[r['id']]=='urban'
# Non-TTY must always display plain, bracketed CEFR level.
assert terminal.colorize_room_name(r)==r['name']
assert terminal.colorize_level('A1')=='[A1]'
# TTY uses category-specific, separated segments, red level, and neutral region.
old=terminal.sys.stdout
try:
 class FakeTTY(io.StringIO):
  def isatty(self):return True
 terminal.sys.stdout=FakeTTY()
 os.environ.pop('NO_COLOR',None)
 assert '\033[1;38;5;15m' in terminal.colorize_room_name(r)
 assert '\033[1;31m[A1]\033[0m'==terminal.colorize_level('A1')
 assert '\033[1;38;5;28m' in terminal.colorize_room_name(next(x for x in terminal.ROOMS.values() if terminal.ROOM_SETTINGS[x['id']]=='forest'))
 speech = dialogue('Samira', '\033[4;36mhet dorp\033[0m blijft open.')
 assert speech == '\033[1mSamira:\033[0m \033[3m“\033[4;36mhet dorp\033[0m\033[3m blijft open.”\033[0m'
 assert spoken_line('Sam: “Kom mee.” Hij wijst naar de deur.').endswith('\033[0m Hij wijst naar de deur.')
 assert '\033[3m' in Source('praat sam', 'Kom binnen.').display()
 written = 'Op het bord staat: “Op maandag gesloten.”'
 assert Source('onderzoek bord', written).display() == written

 with TemporaryDirectory() as folder, patch.multiple(terminal, SAVES=Path(folder), BACKUPS=Path(folder)/'backups'):
  terminal.persist('style', terminal.fresh())
  game = terminal.Game('style')
  game.look()
  game.run('praat mevrouw peeters')
  output = terminal.sys.stdout.getvalue()
  assert ('\033[1mMEVROUW PEETERS:\033[0m (Typ \033[3mpraat mevrouw Peeters\033[0m.)'
          '\n\033[3m“Goedemorgen!') in output
  game.run('newbie off')
  game.look()
  assert '\033[1mMEVROUW PEETERS:\033[0m\n\033[3m“Goedemorgen!' in terminal.sys.stdout.getvalue()
  assert '\033[1mMevrouw Peeters:\033[0m \033[3m“Goedemorgen!' in output
  assert '\033[1mUitgangen:\033[0m noord' in output
 os.environ['NO_COLOR']='1'
 assert terminal.colorize_room_name(r)==r['name']
 assert terminal.colorize_level('A1')=='[A1]'
 assert dialogue('Samira', 'Kom binnen.') == 'Samira: “Kom binnen.”'
 assert Source('praat sam', 'Kom binnen.').display() == 'Kom binnen.'
finally:
 terminal.sys.stdout=old
 os.environ.pop('NO_COLOR',None)
# No room-type inference from area alone: wilderness has distinct types.
wild={terminal.ROOM_SETTINGS[x['id']] for x in terminal.ROOMS.values() if x['area']==33}
assert len(wild)>=3,wild
print('PASS: room and CEFR colors, bold labels, italic dialogue, written sources, and NO_COLOR')
