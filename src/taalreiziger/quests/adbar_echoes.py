"""An independent night scene in Adbar's inhabited public passages."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.quests.linked_quest import RequiredAction, Source, Stage, WritingPractice
from taalreiziger.engine.world_clock import clean_clock

CITY = CONTENT.text('city')
TITLE = CONTENT.title
NOTICE = 'fd_ca_hall_notice'
GALLERY = 'fd_ca_quiet_gallery'
BENCH = 'fd_ca_boot_bench'
LANDING = 'fd_ca_shared_landing'
TRACK = 'adbar_echoes:track'
LAMP = 'adbar_echoes:lamp'
PLACE_LAMP = 'zet de lamp bij de bank'
HELPER = 'praat gerte over de stem'
WALL = 'onderzoek de gang onder de mantels'
COMFORT = 'praat jaar over de donkere gang'
GERTE_HOURS = range(15, 22)

FOUND = CONTENT.text('found')
REUNION = CONTENT.text('reunion')


STAGES = (
    Stage(
        TRACK, CONTENT.text('stages_1_title'), 'A2–B1', NOTICE,
        (
            Source('praat elsa over jaar',
                   CONTENT.text('stages_sources_1_text')),
            Source(WALL,
                   CONTENT.text('1_sources_2_text'),
                   GALLERY, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        FOUND, CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'adbar_echoes:track', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='waar elsa jaar hoort', profession='koerier',
        vocabulary=((CONTENT.text('stages_vocabulary_1'), CONTENT.text('stages_vocabulary_1_2')), (CONTENT.text('stages_vocabulary_2_1'), CONTENT.text('stages_1_vocabulary_2')), (CONTENT.text('stages_vocabulary_3_1'), CONTENT.text('1_vocabulary_3_2'))),
    ),
    Stage(
        LAMP, CONTENT.text('stages_2_title'), 'A2–B1', BENCH,
        (
            Source('praat elsa over een lamp',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek de doorgang bij het bordes',
                   CONTENT.text('stages_sources_2_text'),
                   LANDING, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        REUNION, CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'adbar_echoes:lamp', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='plek voor de lamp', profession='koerier',
        required_action=RequiredAction(
            'lamp_placed', PLACE_LAMP, BENCH, CONTENT.text('stages_2_required_action_location'),
            CONTENT.text('stages_2_required_action_before'),
            CONTENT.text('stages_2_required_action_done'),
            CONTENT.text('stages_2_required_action_repeated'),
        ),
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            CONTENT.text('stages_2_writing_model'),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('stages_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
        ),
    ),
)


def observe(game, command):
    save = game.s
    room = save['room']
    state = save['foundation']
    if room == NOTICE and command in {'bekijk jaar', 'onderzoek jaar'} and state.get(LAMP, {}).get('complete'):
        print(CONTENT.text('observe_print'))
        return True
    if (room == BENCH and command in {'bekijk gerte', 'onderzoek gerte'}
            and state.get(TRACK, {}).get('presence_located')):
        if clean_clock(save['worldClock'])['minute'] // 60 in GERTE_HOURS:
            print(CONTENT.text('observe_print_2'))
        else:
            print(CONTENT.text('observe_print_3'))
        return True
    if room == NOTICE and command == COMFORT and state.get(LAMP, {}).get('complete'):
        print(spoken_line(CONTENT.text('observe_print_spoken_line')))
        return True
    return False


def local_scene(room, state):
    task = state.get(LAMP, {})
    if room == BENCH and task.get('complete'):
        return CONTENT.text('local_scene_return')
    if room == NOTICE and task.get('complete'):
        return CONTENT.text('local_scene_return_3') + COMFORT + '.'
    if room == GALLERY and not task.get('complete'):
        return CONTENT.text('local_scene_return_2')
    return ''
