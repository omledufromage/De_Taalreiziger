"""Playtest 2026-12-02 older items: PT-O1-2 (drinkwater sale), PT-O1-3 (bare koop/verkoop), PT-O1-6 (status line), PT-O1-9."""
from pathlib import Path
import sys, tempfile, io, contextlib
p = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(p)); sys.path.insert(0, str(p / 'src'))
from taalreiziger.engine import purse
from taalreiziger import terminal
from taalreiziger.engine import foundation

with tempfile.TemporaryDirectory() as tmp:
    old = (terminal.SAVES, terminal.BACKUPS); terminal.SAVES = Path(tmp) / 's'; terminal.BACKUPS = terminal.SAVES / 'b'
    terminal.persist('o1', terminal.fresh()); g = terminal.Game('o1')

    def cmd(c):
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            g.run(c)
        return buf.getvalue()

    market = next(r for r in foundation.MARKETS if r in terminal.ROOMS and foundation.SHOP_ROOMS.get(r) != 'awning')
    g.s['room'] = market
    f = g.s['foundation']; f['purse'] = purse.from_legacy(50)
    # PT-O1-3: bare koop / verkoop are not answered with the price-list or protection lines
    for word, usage_key, wrong in (('koop', 'buy_usage', 'run_print_27'), ('verkoop', 'sell_usage', 'run_print_78')):
        out = cmd(word)
        usage = foundation.CONTENT.text(usage_key)
        assert usage.strip() in out, (word, out)
        assert foundation.CONTENT.text(wrong).strip() not in out, (word, out)

    # PT-O1-2: drinking water is owned; the refusal never claims otherwise and nothing is sold or lost
    cmd('koop drinkwater'); cmd('koop drinkwater')
    water, coins = g.s['wilderness']['water'], purse.purse_value(f)
    out = cmd('verkoop drinkwater')
    assert g.s['wilderness']['water'] == water and purse.purse_value(f) == coins, out
    assert foundation.CONTENT.text('sell_water_refused').strip() in out, out

    # PT-O1-9: a backpack-only item names the item
    f['has_bag'] = True; f['goods'].pop('brood', None); f['bag'] = ['brood']
    out = cmd('verkoop brood')
    name = foundation.SHOP['brood']['name']
    assert foundation.CONTENT.text('run_print_41', item=name).strip() in out, out
    # PT-O1-6: the running delivery shows in the status line
    f['quest_state'] = 'delivery'
    g.s['trackedQuest'] = None
    prompt = terminal.prompt_text(g.s, g.room)
    label = foundation.CONTENT.text('status_delivery')
    assert label in prompt and foundation.CONTRACT['title'] not in prompt, prompt
    assert terminal.CONTENT.text('prompt_text_label') not in prompt, prompt
    # a tracked quest wins over the parcel label
    g.s['trackedQuest'] = 'lesson:dossier'
    prompt = terminal.prompt_text(g.s, g.room)
    assert label not in prompt, prompt
    g.s['trackedQuest'] = None
    # after hand-in the delivery label is gone and the idle label is back
    f['quest_state'] = 'complete'
    prompt = terminal.prompt_text(g.s, g.room)
    assert label not in prompt and terminal.CONTENT.text('prompt_text_label') in prompt, prompt
    f['quest_state'] = 'delivery'
    f['quest_state'] = 'none'
    assert terminal.CONTENT.text('prompt_text_label') in terminal.prompt_text(g.s, g.room)

    # PT-B1-2: the parcel is not for sale; nothing changes
    from taalreiziger.engine import natural_commands
    receiver = natural_commands.display(g, max(foundation.CONTRACT_RECEIVERS, key=len))
    f['quest_state'] = 'delivery'; g.s['room'] = market
    before = (purse.purse_value(f), dict(f['goods']), list(f['bag']), f['quest_state'])
    for word in ('verkoop pakket', 'verkoop het pakket'):
        out = cmd(word)
        assert foundation.CONTENT.text('sell_parcel_refused', receiver=receiver).strip() in out, out
        assert foundation.CONTENT.text('run_print_78').strip() not in out, out
        assert before == (purse.purse_value(f), dict(f['goods']), list(f['bag']), f['quest_state'])
    # CR-B1-1: drinkwater with 0 water gets the generic refusal, not the water one
    g.s['wilderness']['water'] = 0
    out = cmd('verkoop drinkwater')
    assert foundation.CONTENT.text('sell_water_refused').strip() not in out, out
    assert g.s['wilderness']['water'] == 0 and purse.purse_value(f) == before[0], out

    # PT-B1-3: the free change is announced only while it is still free
    from taalreiziger.engine import advancement
    free = advancement.CONTENT.text('specialization_print', SWITCH_FEE=advancement.SWITCH_FEE).strip()
    paid = advancement.CONTENT.text('specialization_print_paid', SWITCH_FEE=advancement.SWITCH_FEE).strip()
    g.s['profile'].pop('specialisation_changed', None)
    out = cmd('specialisatie')
    assert free in out and paid not in out, out
    g.s['profile']['specialisation_changed'] = True
    out = cmd('specialisatie')
    assert paid in out and free not in out, out
    terminal.SAVES, terminal.BACKUPS = old
print('PASS playtest O1 fixes')
