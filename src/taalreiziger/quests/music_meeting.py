"""An original inter-town rehearsal arrangement with two playable itineraries."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests.linked_quest import ConditionalUpdate, Source, Stage, WritingPractice, chosen

TITLE = CONTENT.title
CITY = CONTENT.text('city')
ROOM = CONTENT.text('small_room_booking')
COURT = CONTENT.text('court')
ROOM_CHANGE = CONTENT.text('room_change')
COURT_CHANGE = CONTENT.text('court_change')
UPDATES = {
    ROOM: (CONTENT.text('updates_1'),
           (CONTENT.text('updates_2_1'),CONTENT.text('updates_2'),CONTENT.text('updates_2_3')), ROOM_CHANGE),
    COURT: (CONTENT.text('updates_1_2'),
            (CONTENT.text('updates_2_1_2'),CONTENT.text('updates_2_2'),CONTENT.text('updates_2_3_2')), COURT_CHANGE),
}


class RehearsalUpdate(ConditionalUpdate):
    predecessor = 'rehearsal:venue'
    default_choice = ROOM
    updates = UPDATES
    update_fixture = 'bericht van de zaalwachter'
    wrong_branch_feedback = CONTENT.feedback('wrong_branch_feedback')


class AudienceNotice(Stage):
    def draft_model_index(self, task, save):
        latest = chosen(save['foundation']['rehearsal:update'], 'rehearsal:update')
        return int(latest == COURT_CHANGE)

    def observe(self, game, command):
        verb, _, target = command.partition(' ')
        if (game.s['room'] == self.START and verb in {'onderzoek', 'bekijk'}
                and strip_article(target) in {'publieksbord', 'deelnemersbrief'}):
            if not self.state(game.s).get('complete'):
                print(CONTENT.text('observe_print'))
            elif strip_article(target) == 'publieksbord':
                print(CONTENT.text('observe_print_2'))
            else:
                latest = chosen(game.s['foundation']['rehearsal:update'], 'rehearsal:update')
                print(CONTENT.text('observe_print_3_message', latest=latest))
            return True
        return super().observe(game, command)


STAGES = (
    Stage(
        'rehearsal:needs', CONTENT.text('stages_1_title'), 'A2', 'music_meeting_sm_offer',
        (
            Source('onderzoek het repetitieverzoek', CONTENT.text('stages_sources_1_text')),
            Source('onderzoek de deelnemersnotitie', CONTENT.text('1_sources_2_text'),
                   'music_meeting_sm_offer_note', CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'), economy_amount('quests', 'rehearsal:needs', 'reward'),
        CONTENT.text('stages_1_location'),
        CONTENT.text('stages_1_self_check'),
        'voorwaardenbriefje','koerier',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model'),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')),
             (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2'))),
        ),
    ),
    Stage(
        'rehearsal:venue', CONTENT.text('stages_2_title'), 'B1', 'music_meeting_ev_options',
        (
            Source('onderzoek het overzicht van de balie', CONTENT.text('2_sources_1_text')),
            Source('onderzoek het bord bij de kleine zaal', CONTENT.text('stages_sources_2_text'),
                   'music_meeting_ev_room',CONTENT.text('stages_sources_2_location')),
            Source('onderzoek het bord bij de binnenplaats', CONTENT.text('2_sources_3_text'),
                   'music_meeting_ev_court',CONTENT.text('2_sources_3_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        ROOM,
        CONTENT.text('stages_2_followup'), economy_amount('quests', 'rehearsal:venue', 'reward'),
        CONTENT.text('stages_2_location'),
        CONTENT.text('stages_2_self_check'),
        'reserveringskaart','koerier',
        (((CONTENT.text('stages_2_alternatives_1'),CONTENT.text('stages_alternatives_1_2')),COURT),),
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            (CONTENT.text('2_writing_model_1'),
             CONTENT.text('stages_writing_model_2')),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')),
             (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2'))),
        ),
    ),
    RehearsalUpdate(
        'rehearsal:update', CONTENT.text('stages_3_title'), 'B1', 'music_meeting_ev_update',
        (
            Source('onderzoek het bericht van de zaalwachter', CONTENT.text('3_sources_1_text')),
            Source('onderzoek de afsprakenkaart', CONTENT.text('3_sources_2_text'),
                   'music_meeting_ev_update_note',CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        UPDATES[ROOM][1], CONTENT.feedback('stages_3_feedback'),
        ROOM_CHANGE,
        CONTENT.text('stages_3_followup'), economy_amount('quests', 'rehearsal:update', 'reward'),
        CONTENT.text('stages_3_location'),
        CONTENT.text('stages_3_self_check'),
        'repetitiebevestiging','koerier',
        ((UPDATES[COURT][1],COURT_CHANGE),),
        writing=WritingPractice(
            CONTENT.text('stages_3_writing_prompt'),
            CONTENT.text('stages_3_writing_checklist'),
            (CONTENT.text('3_writing_model_1'),
             CONTENT.text('3_writing_model_2')),
            ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_3')),
             (CONTENT.text('writing_vocabulary_2_1_3'), CONTENT.text('3_writing_vocabulary_2'))),
        ),
    ),
    AudienceNotice(
        'rehearsal:announce', CONTENT.text('stages_4_title'), 'B2', 'music_meeting_sm_public',
        (
            Source('onderzoek de bezoekerslijst', CONTENT.text('4_sources_1_text')),
            Source('onderzoek het bericht van de organisator', CONTENT.text('4_sources_2_text'),
                   'music_meeting_sm_public_note',CONTENT.text('4_sources_2_location')),
        ),
        CONTENT.text('stages_4_goal'),
        CONTENT.text('stages_4_prompt'),
        CONTENT.answers('stages_4_answers'),
        CONTENT.feedback('stages_4_feedback'),
        CONTENT.feedback('stages_4_result'),
        CONTENT.text('stages_4_followup'), economy_amount('quests', 'rehearsal:announce', 'reward'),
        CONTENT.text('stages_4_location'),
        CONTENT.text('stages_4_self_check'),
        'verdeelbriefje','geleerde',
        writing=WritingPractice(
            CONTENT.text('stages_4_writing_prompt'),
            CONTENT.text('stages_4_writing_checklist'),
            (CONTENT.text('4_writing_model_1'),
             CONTENT.text('4_writing_model_2')),
            ((CONTENT.text('4_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_4')),
             (CONTENT.text('writing_vocabulary_2_1_4'), CONTENT.text('4_writing_vocabulary_2'))),
        ),
    ),
)
