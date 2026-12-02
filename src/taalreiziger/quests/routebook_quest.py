"""A regional inquiry into how travel information changed in circulation."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice, chosen

TITLE = CONTENT.title
CITY = CONTENT.text('city')
FIELD = {
    'kust': (
        'Leilon',
        Source('onderzoek de kustwaarneming',
            CONTENT.text('field_kust_2_text'),
            'routebook_leilon_field', CONTENT.text('field_kust_2_location')),
        ('kust voetgangers', 'kust alleen voetgangers'),
    ),
    'binnenland': (
        'Amphail',
        Source('onderzoek de binnenlandwaarneming',
            CONTENT.text('field_binnenland_2_text'),
            'routebook_amphail_field', CONTENT.text('field_binnenland_2_location')),
        ('binnenland laadbon', 'binnenland alleen met laadbon'),
    ),
}
CAUTION = CONTENT.text('caution')
SPECIFIC = CONTENT.text('specific')
CORRECTIONS = {
    'kust': CONTENT.text('corrections_kust'),
    'binnenland': CONTENT.text('corrections_binnenland'),
}
CHECK_OTHER_ROUTE = CONTENT.text('check_other_route')


def field_state(save):
    return save['foundation'].get('routebook:field', {})


def pending_field_source(save):
    state = field_state(save)
    route = state.get('route')
    if route in FIELD and route not in state.get('field_read', ()):
        return FIELD[route][1]
    return None


class RouteChapter(Stage):
    def perform(self, game, action):
        if action == 'journaal':
            journal(game.s)
            return True
        return super().perform(game, action)


class FieldChapter(RouteChapter):
    def available_sources(self, save):
        route = field_state(save).get('route')
        return (*self.sources, FIELD[route][1]) if route in FIELD else self.sources

    def has_read_source(self, save, source):
        state = field_state(save)
        route = state.get('route')
        if route in FIELD and source == FIELD[route][1]:
            return route in state.get('field_read', ())
        return super().has_read_source(save, source)

    def observe(self, game, command):
        verb, _, subject = command.partition(' ')
        if verb not in {'onderzoek', 'bekijk'}:
            return super().observe(game, command)
        for key, (_, source, _) in FIELD.items():
            if (game.s['room'] != source.room
                    or strip_article(subject) != strip_article(source.command[10:])):
                continue
            if self.KEY not in game.s.get('acceptedQuests', []):
                print(CONTENT.text('observe_print'))
                return True
            state = self.state(game.s)
            if state.get('route') != key:
                print(CONTENT.text('observe_print_2'))
                return True
            if key not in state.get('field_read', []):
                state.setdefault('field_read', []).append(key)
                game.save()
            print(source.display())
            return True
        return super().observe(game, command)

    def perform(self, game, action):
        state = self.state(game.s)
        if state.get('complete') or game.s['room'] != self.START:
            return super().perform(game, action)
        if action in {'start', 'lees'}:
            super().perform(game, action)
            if state.get('route'):
                _, source, _ = FIELD[state['route']]
                print(CONTENT.text('perform_print_2', command=source.command, location=source.location))
            return True
        if action.startswith('spoor '):
            if len(state.get('sources', ())) != len(self.sources):
                print(CONTENT.text('perform_print_3'))
                return True
            key = action.removeprefix('spoor ')
            if key not in FIELD:
                print(CONTENT.text('perform_print_4'))
                return True
            if state.get('route') != key:
                if state.get('field_read'):
                    print(CONTENT.text('perform_print_7'))
                    return True
                state['route'] = key
                state.pop('checked', None)
                state.pop('result', None)
                game.save()
            town, source, _ = FIELD[key]
            print(CONTENT.text('perform_print', town=town, command=source.command, location=source.location))
            return True
        if action.startswith('antwoord ') and len(state.get('sources', ())) == len(self.sources):
            route = state.get('route')
            if route not in state.get('field_read', ()):
                print(CONTENT.text('perform_print_5'))
                return True
            reply = action.removeprefix('antwoord ').rstrip('.!?')
            if reply not in FIELD[route][2] and any(reply in row[2] for row in FIELD.values()):
                state['attempts'] = state.get('attempts', 0) + 1
                game.save()
                print(CONTENT.text('perform_print_6'))
                return True
        return super().perform(game, action)


class FieldAwareChapter(RouteChapter):
    def draft_model_index(self, task, save):
        if self.outcome_text(task) == self.result:
            return 0
        return 2 if field_state(save).get('route') == 'binnenland' else 1


class PublishChapter(FieldAwareChapter):
    def observe(self, game, command):
        handled = super().observe(game, command)
        verb, _, subject = command.partition(' ')
        state = game.s['foundation'].get(self.KEY, {})
        if (handled and game.s['room'] == self.START and verb in {'onderzoek', 'bekijk'}
                and strip_article(subject) == self.outcome_fixture
                and state.get('complete') and chosen(state, self.KEY) == SPECIFIC):
            print(CONTENT.text('observe_print_3_message', correction=correction(game.s)))
        return handled


def correction(save):
    return CORRECTIONS[field_state(save)['route']]


STAGES = (
    RouteChapter(
        'routebook:copies', CONTENT.text('stages_1_title'), 'B1', 'routebook_wd_counter',
        (
            Source('onderzoek de uitleenkaart', CONTENT.text('stages_sources_1_text')),
            Source('onderzoek het werkblad', CONTENT.text('1_sources_2_text'),
                   'routebook_wd_shelf', CONTENT.text('1_sources_2_location')),
            Source('onderzoek het bericht van de bode', CONTENT.text('1_sources_3_text'),
                   'routebook_wd_dispatch', CONTENT.text('1_sources_3_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'), CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'), economy_amount('quests', 'routebook:copies', 'reward'),
        CONTENT.text('stages_1_location'),
        outcome_fixture='kopienotitie', profession='geleerde',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model'),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')),
             (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
        ),
    ),
    FieldChapter(
        'routebook:field', CONTENT.text('stages_2_title'), 'B1', 'routebook_wd_field',
        (
            Source('onderzoek het veldformulier', CONTENT.text('2_sources_1_text')),
            Source('onderzoek de tweesprongkaart', CONTENT.text('stages_sources_2_text'),
                   'routebook_wd_map', CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        FIELD['kust'][2], CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'), economy_amount('quests', 'routebook:field', 'reward'),
        CONTENT.text('stages_2_location'),
        outcome_fixture='veldnotitie', profession='koerier',
        alternatives=((FIELD['binnenland'][2], CONTENT.text('stages_alternatives_1_2')),),
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            (CORRECTIONS['kust'] + CONTENT.text('2_writing_model_1'),
             CORRECTIONS['binnenland'] + CONTENT.text('stages_writing_model_2')),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')),
             (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2'))),
        ),
    ),
    RouteChapter(
        'routebook:copying', CONTENT.text('stages_3_title'), 'B2', 'routebook_yt_copy',
        (
            Source('onderzoek de zetinstructie', CONTENT.text('3_sources_1_text')),
            Source('onderzoek de proefdruk', CONTENT.text('3_sources_2_text'),
                   'routebook_yt_tray', CONTENT.text('3_sources_2_location')),
            Source('onderzoek de bezorglijst', CONTENT.text('stages_sources_3_text'),
                   'routebook_yt_book', CONTENT.text('stages_sources_3_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        CONTENT.feedback('stages_3_result'),
        CONTENT.text('stages_3_followup'), economy_amount('quests', 'routebook:copying', 'reward'), CONTENT.text('stages_3_location'),
        outcome_fixture='kopieerverslag', profession='geleerde',
        writing=WritingPractice(
            CONTENT.text('stages_3_writing_prompt'),
            CONTENT.text('stages_3_writing_checklist'),
            CONTENT.text('stages_3_writing_model'),
            ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_3')),
             (CONTENT.text('writing_vocabulary_2_1_3'), CONTENT.text('3_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_3'), CONTENT.text('writing_vocabulary_3_2_3'))),
        ),
    ),
    FieldAwareChapter(
        'routebook:audience', CONTENT.text('stages_4_title'), 'B1', 'routebook_ev_notice',
        (
            Source('onderzoek het publieksverzoek', CONTENT.text('4_sources_1_text')),
            Source('onderzoek het verdeelblad', CONTENT.text('4_sources_2_text'),
                   'routebook_ev_rack', CONTENT.text('4_sources_2_location')),
        ),
        CONTENT.text('stages_4_goal'),
        CONTENT.text('stages_4_prompt'),
        CONTENT.answers('stages_4_answers'), CONTENT.feedback('stages_4_feedback'),
        CONTENT.feedback('stages_4_result'),
        CONTENT.text('stages_4_followup'), economy_amount('quests', 'routebook:audience', 'reward'),
        CONTENT.text('stages_4_location'),
        outcome_fixture='verdeelbriefje', profession='koerier',
        alternatives=((CONTENT.answers('stages_4_alternatives_1_answers'),
                       CONTENT.text('4_alternatives_1_2')),),
        writing=WritingPractice(
            CONTENT.text('stages_4_writing_prompt'),
            CONTENT.text('stages_4_writing_checklist'),
            (CONTENT.text('4_writing_model_1'),
             CONTENT.text('4_writing_model_2') + CORRECTIONS['kust'],
             CONTENT.text('4_writing_model_3') + CORRECTIONS['binnenland']),
            ((CONTENT.text('4_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_4')),
             (CONTENT.text('writing_vocabulary_2_1_4'), CONTENT.text('4_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_4'), CONTENT.text('writing_vocabulary_3_2_4'))),
        ),
    ),
    RouteChapter(
        'routebook:revision', CONTENT.text('stages_5_title'), 'B2', 'routebook_sm_compare',
        (
            Source('onderzoek het redactiereglement', CONTENT.text('5_sources_1_text')),
            Source('onderzoek de margeschets', CONTENT.text('5_sources_2_text'),
                   'routebook_sm_margin', CONTENT.text('5_sources_2_location')),
            Source('onderzoek de drukproef', CONTENT.text('5_sources_3_text'),
                   'routebook_sm_print', CONTENT.text('5_sources_3_location')),
        ),
        CONTENT.text('stages_5_goal'),
        CONTENT.text('stages_5_prompt'),
        CONTENT.answers('stages_5_answers'),
        CONTENT.feedback('stages_5_feedback'),
        CONTENT.feedback('stages_5_result'),
        CONTENT.text('stages_5_followup'), economy_amount('quests', 'routebook:revision', 'reward'),
        CONTENT.text('stages_5_location'),
        outcome_fixture='redactieblad', profession='geleerde',
        writing=WritingPractice(
            CONTENT.text('stages_5_writing_prompt'),
            CONTENT.text('stages_5_writing_checklist'),
            CONTENT.text('stages_5_writing_model'),
            ((CONTENT.text('5_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_5')),
             (CONTENT.text('writing_vocabulary_2_1_5'), CONTENT.text('5_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_5'), CONTENT.text('writing_vocabulary_3_2_5'))),
        ),
    ),
    PublishChapter(
        'routebook:publish', CONTENT.text('stages_6_title'), 'B2', 'routebook_ca_notice',
        (
            Source('onderzoek de publicatierichtlijn', CONTENT.text('6_sources_1_text')),
            Source('onderzoek het bericht van de griffier', CONTENT.text('6_sources_2_text'),
                   'routebook_ca_clerk', CONTENT.text('6_sources_2_location')),
            Source('onderzoek het controleformulier', CONTENT.text('6_sources_3_text'),
                   'routebook_ca_form', CONTENT.text('6_sources_3_location')),
        ),
        CONTENT.text('stages_6_goal'),
        CONTENT.text('stages_6_prompt'),
        CONTENT.answers('stages_6_answers'),
        CONTENT.feedback('stages_6_feedback'),
        CAUTION,
        CONTENT.text('stages_6_followup'), economy_amount('quests', 'routebook:publish', 'reward'),
        CONTENT.text('stages_6_location'),
        outcome_fixture='uitgavebericht', profession='geleerde',
        alternatives=((CONTENT.answers('stages_6_alternatives_1_answers'), SPECIFIC),),
        writing=WritingPractice(
            CONTENT.text('stages_6_writing_prompt'),
            CONTENT.text('stages_6_writing_checklist'),
            (CONTENT.text('6_writing_model_1'),
             CORRECTIONS['kust'] + CONTENT.text('6_writing_model_2') + CHECK_OTHER_ROUTE,
             CORRECTIONS['binnenland'] + CONTENT.text('6_writing_model_3') + CHECK_OTHER_ROUTE),
            ((CONTENT.text('6_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_6')),
             (CONTENT.text('writing_vocabulary_2_1_6'), CONTENT.text('6_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_6'), CONTENT.text('writing_vocabulary_3_2_6'))),
        ),
    ),
)


def journal(save):
    print(CONTENT.text('journal_print_2_message', TITLE=TITLE))
    for chapter in STAGES:
        if chapter.KEY in save.get('acceptedQuests', []):
            state = save['foundation'].get(chapter.KEY, {})
            print(CONTENT.text('journal_print_4_message', TITLE=chapter.TITLE, location=chapter.location))
            for source in chapter.sources:
                if source.command in state.get('sources', []):
                    print(CONTENT.text('journal_print_6_message', value=source.display(chapter.noted_text(save, source))))
            if isinstance(chapter, FieldChapter):
                for route in state.get('field_read', []):
                    print(CONTENT.text('journal_print_7_message', text=FIELD[route][1].text))
            if state.get('complete'):
                print(CONTENT.text('journal_print_5_message', value=chapter.outcome_text(state)))
                if chapter.KEY == 'routebook:publish' and chosen(state, chapter.KEY) == SPECIFIC:
                    print(CONTENT.text('journal_print_8_message', correction=correction(save)))
    next_step = next((c for c in STAGES if not save['foundation'].get(c.KEY, {}).get('complete')), None)
    if next_step:
        fieldwork = pending_field_source(save) if next_step.KEY == 'routebook:field' else None
        if fieldwork:
            print(CONTENT.text('journal_print', location=fieldwork.location, command=fieldwork.command))
        else:
            print(CONTENT.text('journal_print_3_message', location=next_step.location))
