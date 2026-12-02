"""Silver rewards (spec 03, 7.2; W3 pulled forward): every one-time reward that the registry counts in silver is
paid as silver coins, not as 10 copper coins each, and is printed in its own coin."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))

from taalreiziger import terminal  # noqa: E402
from taalreiziger.records import economy  # noqa: E402
from taalreiziger.records.economy import Money  # noqa: E402
from taalreiziger.engine import foundation, purse  # noqa: E402
from taalreiziger.quests import archive_editing, coastal_dispatch, delivery_correction, linked_quest  # noqa: E402

SILVER = {key for key, entry in economy.records()['quests'].items() if entry.get('coin') == 'zilver'}
assert len(SILVER) == 29, len(SILVER)

# 1. Every linked-quest stage with a silver entry: the value in copper is 10 per coin, the Money is in silver.
stages = [stage for stage in linked_quest.STAGES_BY_KEY.values() if stage.KEY in SILVER]
assert len(stages) >= 20, len(stages)
for stage in stages:
    count = economy.records()['quests'][stage.KEY]['reward']
    assert stage.reward == count * 10 and stage.reward_money == Money(count, 'zilver'), stage.KEY
# a stage without a registry entry, or with another value, pays copper
assert economy.reward_money('no:such:entry', 7) == Money(7, 'koper')
assert economy.reward_money('adbar:entry', 99) == Money(99, 'koper')

# 2. The other reward sites hold a silver Money next to the copper value.
for module in (archive_editing, delivery_correction):
    assert module.REWARD_MONEY == Money(3, 'zilver') and module.REWARD == 30
assert coastal_dispatch.BRIEFS['omleiding']['reward_money'] == Money(12, 'zilver') and coastal_dispatch.BRIEFS['omleiding']['reward'] == 120
assert coastal_dispatch.BRIEFS['depot']['reward_money'].coin == 'koper'
assert foundation.CONTRACT['reward_money'] == Money(11, 'zilver') and foundation.CONTRACT['reward'] == 110

# 3. Receiving: the coins arrive as silver, one per count; the wallet maximum counts their value.
f = {'purse': purse.empty()}
assert purse.receive(f, Money(11, 'zilver')) == Money(11, 'zilver')
assert f['purse'] == {'goud': 0, 'zilver': 11, 'koper': 0} and purse.purse_value(f) == 110

# 4. The paid-quest path (finish_paid_quest, used by every stage): silver in, no copper.
save = terminal.fresh()
before = dict(save['foundation']['purse'])
foundation.finish_paid_quest(save, 'koerier', stages[0].reward_money, {'task': 'x'})
after = save['foundation']['purse']
assert after['zilver'] == before['zilver'] + economy.records()['quests'][stages[0].KEY]['reward'] and after['koper'] == before['koper']

# 5. End to end: the starting delivery pays 11 silver coins, printed as such, and the purse survives a reload.
with TemporaryDirectory() as folder, patch.multiple(terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups'):
    save = terminal.fresh()
    save['room'] = 'fd_nw_guild'
    save['foundation']['quest_state'] = 'delivery'
    save['foundation']['journeys'].append({'from': 'fd_wd_stop', 'to': 'fd_nw_stop', 'kind': 'gewone', 'contract_delivery': True})
    save['magicSettings']['echo'] = 'uit'
    terminal.persist('silver', save)
    game = terminal.Game('silver')
    before = dict(game.s['foundation']['purse'])
    out = StringIO()
    with redirect_stdout(out):
        assert game.run('geef pakket aan fien')
    assert '11 zilverstukken' in out.getvalue(), out.getvalue()
    after = game.s['foundation']['purse']
    assert after['zilver'] == before['zilver'] + 11 and after['koper'] == before['koper'] and after['goud'] == before['goud'], (before, after)
    assert terminal.Game('silver').s['foundation']['purse'] == after
print('PASS: silver rewards are received and printed as silver coins')
