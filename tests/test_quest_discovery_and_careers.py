"""Find an ordinary beginner quest and follow each professional milestone."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import campaign_rewards
from taalreiziger.engine.echo import capitalize_first
from taalreiziger.quests import coastal_dispatch
from taalreiziger.engine import journey_planner
from taalreiziger.engine import journey_progress
from taalreiziger.quests import quest_system
from taalreiziger import terminal


def run(game, action, snippet=''):
    with redirect_stdout(StringIO()) as out:
        assert game.run(action), action
    assert snippet in out.getvalue(), (action, snippet, out.getvalue())
    return out.getvalue()


def follow(game, target):
    steps = journey_planner.find_route(game.s['room'], target, terminal.ROOMS,
                                       terminal.LEGACY_AREAS, lambda _a, _b: False)
    for step in steps:
        assert step.walking
        output = run(game, step.command)
        assert game.s['room'] == step.destination
    return output


assert set(campaign_rewards.REWARD_QUESTS) == {
    chain.STAGES[-1].KEY for chain in quest_system.CHAINS
    if len(chain.STAGES) >= 5 and not getattr(chain, "IN_DEVELOPMENT", False)
}


authored = {key for key in quest_system.all_ids(terminal.ROOMS) if quest_system.level(key)}
assert quest_system.OPENING_TEXT.keys() <= authored
for key in authored:
    opening = quest_system.opening(key)
    assert opening.situation.strip(), key
    room = quest_system.quest_destination(key, terminal.quest_lookup)
    assert opening.command or terminal.ROOMS[room]['npc'], key
    if opening.command:
        assert opening.matches(opening.command), key


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    terminal.persist('new', terminal.fresh())
    game = terminal.Game('new')
    for key in sorted(authored):
        lead = quest_system.opening(key)
        game.s = terminal.fresh()
        game.s['room'] = quest_system.quest_destination(key, terminal.quest_lookup)
        game.s['wilderness']['tips'] = False
        with patch.object(quest_system, 'new_offers', return_value=[key]):
            invitation = 'quest neem ' + quest_system.title(key, terminal.quest_lookup)
            response = run(game, lead.command or 'praat', invitation)
        assert not game.s['acceptedQuests'] and 'Hier beschikbaar:' not in response, key

    game = terminal.Game('new')
    run(game, 'ga leerportaal waterdeep', 'quest route waar kan ik wachten')
    starter = quest_system.LOCAL_QUESTS[quest_system.STARTER_ID]
    run(game, 'quest route waar kan ik wachten', starter.location)
    run(game, 'newbie off')
    arrived = follow(game, starter.START)
    found = 'Bij Lotte wacht een bezoeker die niet weet waar hij terechtkan.'
    assert found in arrived
    assert '[Nieuwe opdracht' not in arrived and 'quest aanbod' not in arrived
    before = deepcopy(game.s)
    run(game, 'praat lotte', 'quest neem Waar kan ik wachten?')
    assert game.s == before
    run(game, 'quest neem Waar kan ik wachten?', 'Opdracht aanvaard: Waar kan ik wachten?')
    assert game.s['trackedQuest'] == starter.KEY
    assert found not in run(game, 'kijk')
    game = terminal.Game('new')
    assert found not in run(game, 'kijk')
    for source in starter.sources:
        run(game, source.command, source.text)
    run(game, 'quest antwoord ' + starter.answers[0])
    run(game, 'quest inleveren', '14 koperstukken')
    assert found not in run(game, 'kijk')

    game.s['room'] = coastal_dispatch.START
    arrived = run(game, 'kijk', 'verzegeld bericht')
    assert '[Nieuwe opdracht' not in arrived and 'quest aanbod' not in arrived
    snapshot = deepcopy(game.s)
    run(game, 'quest neem', 'quest neem <titel>')
    assert game.s == snapshot
    assert len(quest_system.new_offers(game)) >= 2
    assert coastal_dispatch.TITLE in run(game, 'quest aanbod', 'Hier beschikbaar:')
    dialogue = run(game, 'praat nele', 'quest neem ' + coastal_dispatch.TITLE)
    assert 'Hier beschikbaar:' not in dialogue
    assert 'Hier beschikbaar:' not in run(game, 'quest lijst')
    run(game, 'quest neem ' + coastal_dispatch.TITLE, 'Opdracht aanvaard')
    assert game.s['trackedQuest'] == coastal_dispatch.KEY

    for profession, track in journey_progress.TRACKS.items():
        state = terminal.fresh()
        state['room'] = 'fd_wd_gate'
        career = state['foundation']['career']
        state['foundation']['profession'] = profession
        career.update(started=True, qualified=[profession])
        terminal.persist(profession, state)
        game = terminal.Game(profession)
        run(game, 'personage', '0/2 praktijkopdrachten')
        run(game, 'loopbaan', track.arc.TITLE)
        first = track.assignments[0]
        chain = next((chain for chain in quest_system.CHAINS
                      if any(stage.KEY == first for stage in chain.STAGES)), None)
        first_stage = chain.STAGES[0].TITLE if chain else quest_system.title(first, terminal.quest_lookup)
        run(game, 'loopbaan route', first_stage)
        run(game, 'loopbaan aanbeveling', 'na je opleiding en beide praktijkopdrachten')
        for task in track.assignments:
            quest_system.LOCAL_QUESTS[task].state(game.s)['complete'] = True
        run(game, 'loopbaan aanbeveling', track.recommendation)
        run(game, 'loopbaan route', track.arc.STAGES[0].TITLE)
        run(game, 'personage', 'aanbevolen voor')
        code, reward = next((code, reward) for code, reward in campaign_rewards.REWARDS.items()
                            if reward.chain is track.arc)
        assert 'nog niet verdiend' in run(game, 'verzameling ' + code)
        track.arc.STAGES[-1].state(game.s)['complete'] = True
        game.save()
        game = terminal.Game(profession)
        run(game, 'personage', 'erkend ' + profession)
        run(game, 'loopbaan route', 'Je bent erkend ' + profession)
        run(game, 'verzameling ' + code, capitalize_first(reward.title))
        assert purse.purse_value(game.s['foundation']) == 300
        assert not game.s['foundation']['profession_xp']

print('PASS: first quest from the starting portal, multiple offers, independent career goals and retroactive rewards')
