"""A Luskan apprenticeship under pressure, separate from the main campaign."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice, chosen
from taalreiziger.engine import magic_items

CITY = CONTENT.text('city')
TITLE = CONTENT.title
MARKET = 'fd_ls_market'
QUAY = 'fd_ls_quay'
PIER = 'fd_ls_coast_pier'
CHECK = 'luskan_apprentice:check'
REPAIR = 'luskan_apprentice:repair'
OTTE_CLAIM = 'praat otte over de groene sjaal'
OTTE_REPLY = 'praat otte over de nieuwe ploeg'
RISKE_REPLY = 'praat riske over haar volgende dienst'
CORRECTED = CONTENT.text('corrected')
PRIVATE = CONTENT.text('private')


class ClearlyFalseClaim(Stage):
    def observe(self, game, command):
        handled = super().observe(game, command)
        if (handled and command == OTTE_CLAIM and self.KEY in game.s['acceptedQuests']
                and not game.s['foundation'].get(self.KEY, {}).get('complete')
                and magic_items.ring_worn(game.s)):
            print(magic_items.CHIME)
        return handled


STAGES = (
    ClearlyFalseClaim(
        CHECK, CONTENT.text('stages_1_title'), 'B1', MARKET,
        (
            Source('praat elin over riske',
                   CONTENT.text('stages_sources_1_text')),
            Source(OTTE_CLAIM,
                   CONTENT.text('1_sources_2_text'),
                   QUAY, CONTENT.text('1_sources_2_location')),
            Source('praat marit over de dienst van riske',
                   CONTENT.text('1_sources_3_text'),
                   PIER, CONTENT.text('1_sources_3_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'luskan_apprentice:check', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='wie elin bedoelde', profession='koerier',
        vocabulary=((CONTENT.text('stages_vocabulary_1'), CONTENT.text('stages_vocabulary_1_2')), (CONTENT.text('stages_vocabulary_2_1'), CONTENT.text('stages_1_vocabulary_2')), (CONTENT.text('stages_vocabulary_3_1'), CONTENT.text('1_vocabulary_3_2'))),
    ),
    Stage(
        REPAIR, CONTENT.text('stages_2_title'), 'B1–B2', QUAY,
        (
            Source(OTTE_REPLY,
                   CONTENT.text('2_sources_1_text')),
            Source('praat riske over wat voor haar helpt',
                   CONTENT.text('stages_sources_2_text'),
                   MARKET, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CORRECTED, CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'luskan_apprentice:repair', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='afspraak met riske', profession='koerier',
        alternatives=((CONTENT.answers('stages_2_alternatives_1_answers'), PRIVATE),),
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            (CONTENT.text('2_writing_model_1'),
             CONTENT.text('stages_writing_model_2')),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('stages_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
        ),
    ),
)


def observe(game, command):
    state = game.s['foundation']
    task = state.get(REPAIR, {})
    room = game.s['room']
    riske_room = QUAY if chosen(task, REPAIR) == CORRECTED and task.get('complete') else MARKET
    if room == QUAY and command in {'bekijk otte', 'onderzoek otte'}:
        print(CONTENT.text('observe_print'))
    elif room == riske_room and command in {'bekijk riske', 'onderzoek riske'}:
        print(CONTENT.text('observe_print_2'))
    elif task.get('complete') and room == QUAY and command == OTTE_CLAIM:
        print(spoken_line(CONTENT.text('observe_print_spoken_line')))
    elif task.get('complete') and room == riske_room and command == RISKE_REPLY:
        print(spoken_line(CONTENT.text('observe_print_spoken_line_2')))
    else:
        return False
    return True


def local_scene(room, state):
    task = state.get(REPAIR, {})
    if task.get('complete') and (room, chosen(task, REPAIR)) in {(QUAY, CORRECTED), (MARKET, PRIVATE)}:
        return chosen(task, REPAIR) + CONTENT.text('type_hint', command=RISKE_REPLY)
    if room == MARKET and not task.get('complete'):
        return CONTENT.text('local_scene_return')
    return ''
