"""Rebuild a small everyday gathering on the accessible surface of Sundabar."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from dataclasses import replace

from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice, chosen
from taalreiziger.story import marches_siege

CITY = CONTENT.text('city')
TITLE = CONTENT.title
PROVISIONS = 'fd_su_provisions'
GATE = 'fd_su_gatehouse'
OVEN = marches_siege.HEARTH
SITE = 'sundabar_table:site'
BREAD = 'sundabar_table:bread'
CARRY = 'neem de broodmand'
SET_DOWN = 'zet de broodmand neer'
GATE_PLAN = CONTENT.text('gate_plan')
OVEN_PLAN = CONTENT.text('oven_plan')
GATE_MEAL = CONTENT.text('gate_meal')
OVEN_MEAL = CONTENT.text('oven_meal')


def plan(state):
    return GATE if chosen(state.get(SITE, {}), SITE) == GATE_PLAN else OVEN


class BreadDelivery(Stage):
    def perform(self, game, action):
        state = game.s['foundation']
        progress = state.get(self.KEY, {})
        destination = plan(state)

        if action in {'start', 'lees'} and not progress.get('complete'):
            if destination == GATE:
                print(CONTENT.text('perform_print_2'))
            else:
                print(CONTENT.text('perform_print_3'))
            print(CONTENT.text('perform_print_6_message', CARRY=CARRY, SET_DOWN=SET_DOWN))
        if action == 'inleveren' and game.s['room'] == self.START and progress.get('checked') and not progress.get('placed'):
            print(CONTENT.text('perform_print'))
            return True
        if action.startswith('antwoord '):
            if destination == GATE:
                return Stage.perform(replace(self, answers=()), game, action)
            return Stage.perform(replace(self, alternatives=()), game, action)
        return super().perform(game, action)


STAGES = (
    Stage(
        SITE, CONTENT.text('stages_1_title'), 'A2–B1', PROVISIONS,
        (
            Source('praat loek over brood aan tafel',
                   CONTENT.text('stages_sources_1_text')),
            Source('praat sef over ruimte voor een tafel',
                   CONTENT.text('1_sources_2_text'),
                   GATE, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        OVEN_PLAN,
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'sundabar_table:site', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='plek voor de broodtafel',
        profession='koerier',
        vocabulary=((CONTENT.text('stages_vocabulary_1'), CONTENT.text('stages_vocabulary_1_2')), (CONTENT.text('stages_vocabulary_2_1'), CONTENT.text('stages_1_vocabulary_2')), (CONTENT.text('stages_vocabulary_3_1'), CONTENT.text('1_vocabulary_3_2'))),
        alternatives=((CONTENT.answers('stages_alternatives_1_answers'), GATE_PLAN),),
    ),
    BreadDelivery(
        BREAD, CONTENT.text('stages_2_title'), 'A2–B1', PROVISIONS,
        (
            Source('praat loek over de broodmand',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek de vrijgemaakte broodstrook',
                   CONTENT.text('stages_sources_2_text'),
                   GATE, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        OVEN_MEAL, CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'sundabar_table:bread', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='waar de broodmand staat',
        profession='koerier', alternatives=((CONTENT.answers('stages_2_alternatives_1_answers'), GATE_MEAL),),
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            (CONTENT.text('2_writing_model_1'),
             CONTENT.text('stages_writing_model_2')),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('stages_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
        ),
    ),
)


def observe(game, command):
    room = game.s['room']
    if (command, room) != (CARRY, PROVISIONS) and not (command == SET_DOWN and room in {GATE, OVEN}):
        return False
    state = game.s['foundation']
    task = state.get(BREAD, {})
    if BREAD not in game.s['acceptedQuests']:
        print(CONTENT.text('observe_print'))
    elif task.get('placed'):
        print(CONTENT.text('observe_print_2'))
    elif command == CARRY and task.get('carrying'):
        print(CONTENT.text('observe_print_3'))
    elif command == CARRY:
        game.s['foundation'].setdefault(BREAD, {})['carrying'] = True
        game.save()
        print(CONTENT.text('observe_print_4'))
    elif room != plan(state):
        print(CONTENT.text('observe_print_5'))
    elif not task.get('carrying'):
        print(CONTENT.text('observe_print_6'))
    else:
        task.pop('carrying', None)
        task['placed'] = True
        game.save()
        print(CONTENT.text('observe_print_7'))
    return True


def local_scene(room, state):
    task = state.get(BREAD, {})
    if room != plan(state):
        return ''
    if task.get('complete'):
        return chosen(task, BREAD, OVEN_MEAL)
    if task.get('placed'):
        return CONTENT.text('local_scene_return')
    if state.get(SITE, {}).get('complete'):
        return CONTENT.text('local_scene_return_2')
    return ''
