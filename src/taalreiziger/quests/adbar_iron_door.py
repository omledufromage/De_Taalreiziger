"""An original incident in Citadel Adbar's existing fortress rooms."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.quests.linked_quest import ConditionalUpdate, Source, Stage, WritingPractice

CITY = CONTENT.text('city')
TITLE = CONTENT.title
FOUNDRY = 'fd_ca_foundry_service'
ARCHIVE = 'fd_ca_r09'
INSPECTION = 'fd_ca_inspection'
REPAIRS = 'fd_ca_r06'
PASSAGE = 'fd_ca_r01'
RECEPTION = 'fd_ca_reception'
HALL = 'fd_ca_r10'

CLOSED = (CONTENT.text('closed'))
GUIDED = (CONTENT.text('guided'))
ARCHIVE_CLOSED = (CONTENT.text('archive_closed'))
ARCHIVE_GUIDED = (CONTENT.text('archive_guided'))


class ArchiveCopy(ConditionalUpdate):
    predecessor = 'adbar_iron_door:notice'
    default_choice = CLOSED
    update_fixture = 'verslagmap'
    updates = {
        CLOSED: (CONTENT.text('updates_1'), (
            CONTENT.text('updates_2_1'), CONTENT.text('updates_2'),
            CONTENT.text('updates_2_3'), CONTENT.text('updates_2_4'),
        )),
        GUIDED: (CONTENT.text('updates_1_2'), (
            CONTENT.text('updates_2_1_2'), CONTENT.text('updates_2_2'),
            CONTENT.text('updates_2_3_2'), CONTENT.text('updates_2_4_2'),
        )),
    }
    wrong_branch_feedback = (CONTENT.feedback('wrong_branch_feedback'))


STAGES = (
    Stage(
        'adbar_iron_door:shift', CONTENT.text('stages_1_title'), 'B1', FOUNDRY,
        (
            Source('praat elke over de avondploeg',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek het ploegregister',
                   CONTENT.text('1_sources_2_text'),
                   ARCHIVE, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'adbar_iron_door:shift', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='aanvraag voor het ploegverslag',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model'),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2')), (CONTENT.text('writing_vocabulary_4_1'), CONTENT.text('writing_vocabulary_4_2'))),
        ),
    ),
    Stage(
        'adbar_iron_door:witness', CONTENT.text('stages_2_title'), 'B2', REPAIRS,
        (
            Source('onderzoek het advies van drorn',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek het briefje op tafel',
                   CONTENT.text('stages_sources_2_text'),
                   HALL, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'adbar_iron_door:witness', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='beoordeling van de melding',
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            CONTENT.text('stages_2_writing_model'),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2')),
             (CONTENT.text('writing_vocabulary_4_1_2'), CONTENT.text('writing_vocabulary_4_2_2'))),
        ),
    ),
    Stage(
        'adbar_iron_door:notice', CONTENT.text('stages_3_title'), 'B2', PASSAGE,
        (
            Source('onderzoek de voorlopige instructie',
                   CONTENT.text('3_sources_1_text')),
            Source('praat brina over de ingang',
                   CONTENT.text('3_sources_2_text'),
                   RECEPTION, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        CLOSED,
        CONTENT.text('stages_3_followup'),
        economy_amount('quests', 'adbar_iron_door:notice', 'reward'), CONTENT.text('stages_3_location'), outcome_fixture='tijdelijk bericht',
        alternatives=((CONTENT.answers('stages_3_alternatives_1_answers'), GUIDED),),
        writing=WritingPractice(
            CONTENT.text('stages_3_writing_prompt'),
            CONTENT.text('stages_3_writing_checklist'),
            (CONTENT.text('3_writing_model_1'),
             CONTENT.text('3_writing_model_2')),
            ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_3')), (CONTENT.text('writing_vocabulary_2_1_3'), CONTENT.text('3_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_3'), CONTENT.text('writing_vocabulary_3_2_3')),
             (CONTENT.text('writing_vocabulary_4_1_3'), CONTENT.text('writing_vocabulary_4_2_3'))),
        ),
    ),
    ArchiveCopy(
        'adbar_iron_door:archive', CONTENT.text('stages_4_title'), 'B2', ARCHIVE,
        (
            Source('onderzoek de verslagmap',
                   CONTENT.text('4_sources_1_text')),
            Source('onderzoek het tijdelijk bericht',
                   CONTENT.text('4_sources_2_text'),
                   PASSAGE, CONTENT.text('4_sources_2_location')),
        ),
        CONTENT.text('stages_4_goal'),
        CONTENT.text('stages_4_prompt'),
        ArchiveCopy.updates[CLOSED][1],
        CONTENT.feedback('stages_4_feedback'),
        ARCHIVE_CLOSED,
        CONTENT.text('stages_4_followup'),
        economy_amount('quests', 'adbar_iron_door:archive', 'reward'), CONTENT.text('stages_4_location'), outcome_fixture='archiefafschrift',
        alternatives=((ArchiveCopy.updates[GUIDED][1], ARCHIVE_GUIDED),),
        writing=WritingPractice(
            CONTENT.text('stages_4_writing_prompt'),
            CONTENT.text('stages_4_writing_checklist'),
            (CONTENT.text('4_writing_model_1'),
             CONTENT.text('4_writing_model_2')),
            ((CONTENT.text('4_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_4')), (CONTENT.text('writing_vocabulary_2_1_4'), CONTENT.text('4_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_4'), CONTENT.text('writing_vocabulary_3_2_4')),
             (CONTENT.text('writing_vocabulary_4_1_4'), CONTENT.text('writing_vocabulary_4_2_4'))),
        ),
    ),
)


def observe_archive_notice(game, command):
    """Keep the posted notice and the clerk's copy visible after submission."""
    if game.s['room'] == INSPECTION and command == 'praat drorn over de peilgalerij':
        print(spoken_line(CONTENT.text('observe_archive_notice_print_spoken_line')))
        return True
    notice, archive = STAGES[2:]
    if game.s['room'] == RECEPTION and command == 'praat brina over het afschrift':
        outcome = archive.state(game.s)
        if outcome.get('complete'):
            print(spoken_line(CONTENT.text('observe_archive_notice_print_spoken_line_2') + (
                CONTENT.text('observe_archive_notice_print_spoken_line_3')
                if archive.outcome_text(outcome) == ARCHIVE_CLOSED else
                CONTENT.text('observe_archive_notice_print_spoken_line_4')
            )))
            return True
    if game.s['room'] != PASSAGE or command not in {
        'onderzoek het tijdelijk bericht', 'onderzoek tijdelijk bericht',
        'bekijk het tijdelijk bericht', 'bekijk tijdelijk bericht',
    }:
        return False
    if not notice.state(game.s).get('complete'):
        return False
    archive.observe(game, command)
    return notice.observe(game, command)
