"""A six-chapter missing-person investigation with an accumulating journal."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests.linked_quest import Source, Stage, chosen

TITLE = CONTENT.title
CITY = CONTENT.text('city')

PRIVATE_EV = CONTENT.text('private_ev')
PUBLIC_EV = CONTENT.text('public_ev')
PUBLIC_END = CONTENT.text('public_end')

PRESSURE_LINKS = {
    PRIVATE_EV: Source(
        'onderzoek het begeleidingsbewijs',
        CONTENT.text('pressure_links_text'),
        'witness_sm_relay', CONTENT.text('pressure_links_location'),
    ),
    PUBLIC_EV: Source(
        'onderzoek het afhaalbewijs',
        CONTENT.text('pressure_links_text_2'),
        'witness_sm_copy', CONTENT.text('pressure_links_location_2'),
    ),
}

DRAFT_TASKS = (
    CONTENT.text('draft_tasks_1'),
    CONTENT.text('draft_tasks_2'),
    CONTENT.text('draft_tasks_3'),
    CONTENT.text('draft_tasks_4'),
    CONTENT.text('draft_tasks_5'),
    CONTENT.text('draft_tasks_6'),
)


def pressure_link(save):
    chapter = STAGES[2]
    return PRESSURE_LINKS[chosen(chapter.state(save), chapter.KEY, PRIVATE_EV)]



class WitnessChapter(Stage):
    def observe(self, game, command):
        if self.KEY == 'witness:pressure' and self.observe_handover(game, command):
            return True
        if (self.KEY == 'witness:resolution' and game.s['room'] == 'witness_ca_board'
                and self.state(game.s).get('complete')
                and command.partition(' ')[0] in {'onderzoek', 'bekijk'}
                and strip_article(command.partition(' ')[2]) == 'publicatieblad'):
            print(self.outcome_text(self.state(game.s)))
            return True
        if self.KEY not in game.s.get('acceptedQuests', []):
            verb, _, subject = command.partition(' ')
            for source in self.sources:
                if (source.room or self.START) != game.s['room']:
                    continue
                expected, _, target = source.command.partition(' ')
                if command == source.command or (
                    verb in {'onderzoek', 'bekijk'} and expected == 'onderzoek'
                    and strip_article(subject) == strip_article(target)
                ):
                    print(CONTENT.text('observe_print'))
                    return True
            return False
        return super().observe(game, command)

    def observe_handover(self, game, command):
        verb, _, target = command.partition(' ')
        if verb not in {'onderzoek', 'bekijk'}:
            return False
        for source in PRESSURE_LINKS.values():
            if source.room != game.s['room'] or strip_article(target) != strip_article(source.command[10:]):
                continue
            accepted = game.s.get('acceptedQuests', [])
            if self.KEY not in accepted:
                print(CONTENT.text('observe_handover_print'))
            elif source != pressure_link(game.s):
                print(CONTENT.text('observe_handover_print_2'))
            else:
                state = self.state(game.s)
                if not state.get('handover_read'):
                    state['handover_read'] = True
                    game.save()
                print(source.display())
            return True
        return False

    def writing_feedback(self):
        print(CONTENT.text('writing_feedback_print'))

    def perform(self, game, action):
        state = self.state(game.s)
        if action == 'journaal':
            show_journal(game.s)
            return True
        if action == 'schrijf':
            if state.get('complete'):
                self.draft(state)
            else:
                print(CONTENT.text('perform_print_2'))
            return True
        if action.startswith('stuur ') and self.KEY == 'witness:consent':
            action = 'antwoord ' + action.removeprefix('stuur ')
        if self.KEY == 'witness:pressure' and not state.get('complete'):
            if action in {'start', 'lees'}:
                super().perform(game, action)
                source = pressure_link(game.s)
                print(CONTENT.text('perform_print', command=source.command, location=source.location))
                return True
            if action.startswith('antwoord ') and game.s['room'] == self.START and not state.get('handover_read'):
                print(CONTENT.text('perform_print_3'))
                return True
        return super().perform(game, action)

    def draft(self, state):
        print(DRAFT_TASKS[STAGES.index(self)])
        try:
            text = input(CONTENT.text('draft_text_input')).strip()
        except EOFError:
            return
        if not text:
            return
        if self.KEY == 'witness:resolution':
            model = (CONTENT.text('draft_model')
                     if chosen(state, self.KEY) == PUBLIC_END else
                     CONTENT.text('draft_model_2'))
            print(CONTENT.text('draft_print_3_message', model=model))
        print(CONTENT.text('draft_print_2_message', self_check=self.self_check))
        print(CONTENT.text('draft_print'))



STAGES = (
    WitnessChapter(
        'witness:missed', CONTENT.text('stages_1_title'), 'A2', 'witness_wd_desk',
        (
            Source('onderzoek de afspraakkaart', CONTENT.text('stages_sources_1_text')),
            Source('onderzoek het vertrekblad', CONTENT.text('1_sources_2_text'),
                   'witness_wd_lodge', CONTENT.text('1_sources_2_location')),
            Source('onderzoek het doorstuurbriefje', CONTENT.text('1_sources_3_text'),
                   'witness_wd_post', CONTENT.text('1_sources_3_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'), economy_amount('quests', 'witness:missed', 'reward'),
        CONTENT.text('stages_1_location'),
        CONTENT.text('stages_1_self_check'),
        'afspraakbericht', 'koerier',
    ),
    WitnessChapter(
        'witness:copies', CONTENT.text('stages_2_title'), 'B1', 'witness_yt_desk',
        (
            Source('onderzoek het verzendboek', CONTENT.text('2_sources_1_text')),
            Source('onderzoek het afschrift', CONTENT.text('stages_sources_2_text'),
                   'witness_yt_copy', CONTENT.text('stages_sources_2_location')),
            Source('onderzoek de ontvangstbevestiging', CONTENT.text('2_sources_3_text'),
                   'witness_yt_dispatch', CONTENT.text('2_sources_3_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'), economy_amount('quests', 'witness:copies', 'reward'),
        CONTENT.text('stages_2_location'),
        CONTENT.text('stages_2_self_check'),
        'correctiebericht', 'geleerde',
    ),
    WitnessChapter(
        'witness:consent', CONTENT.text('stages_3_title'), 'B1', 'witness_ev_desk',
        (
            Source('praat maren over lindes verzoek', CONTENT.text('3_sources_1_text')),
            Source('onderzoek het toestemmingsblad', CONTENT.text('3_sources_2_text'),
                   'witness_ev_consent', CONTENT.text('3_sources_2_location')),
            Source('onderzoek de twee verzoeken', CONTENT.text('stages_sources_3_text'),
                   'witness_ev_requests', CONTENT.text('stages_sources_3_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        PRIVATE_EV,
        CONTENT.text('stages_3_followup'), economy_amount('quests', 'witness:consent', 'reward'),
        CONTENT.text('stages_3_location'),
        CONTENT.text('stages_3_self_check'),
        'doorgeefbriefje', 'koerier',
        ((('uitstel', CONTENT.text('3_alternatives_1_2')), PUBLIC_EV),),
    ),
    WitnessChapter(
        'witness:pressure', CONTENT.text('stages_4_title'), 'B2', 'witness_sm_desk',
        (
            Source('onderzoek de brief van linde', CONTENT.text('4_sources_1_text')),
            Source('onderzoek de kopie van de aanmaning', CONTENT.text('4_sources_2_text'),
                   'witness_sm_mail', CONTENT.text('4_sources_2_location')),
            Source('praat esra over de kopie', CONTENT.text('4_sources_3_text'),
                   'witness_sm_contact', CONTENT.text('4_sources_3_location')),
        ),
        CONTENT.text('stages_4_goal'),
        CONTENT.text('stages_4_prompt'),
        CONTENT.answers('stages_4_answers'),
        CONTENT.feedback('stages_4_feedback'),
        CONTENT.feedback('stages_4_result'),
        CONTENT.text('stages_4_followup'), economy_amount('quests', 'witness:pressure', 'reward'),
        CONTENT.text('stages_4_location'),
        CONTENT.text('stages_4_self_check'),
        'gespreksverslag', 'geleerde',
    ),
    WitnessChapter(
        'witness:authority', CONTENT.text('stages_5_title'), 'B1', 'witness_ca_desk',
        (
            Source('onderzoek het gebruikersreglement', CONTENT.text('5_sources_1_text')),
            Source('onderzoek het openbare register', CONTENT.text('5_sources_2_text'),
                   'witness_ca_registry', CONTENT.text('5_sources_2_location')),
            Source('onderzoek het bericht van de griffier', CONTENT.text('5_sources_3_text'),
                   'witness_ca_clerk', CONTENT.text('5_sources_3_location')),
        ),
        CONTENT.text('stages_5_goal'),
        CONTENT.text('stages_5_prompt'),
        CONTENT.answers('stages_5_answers'),
        CONTENT.feedback('stages_5_feedback'),
        CONTENT.feedback('stages_5_result'),
        CONTENT.text('stages_5_followup'), economy_amount('quests', 'witness:authority', 'reward'),
        CONTENT.text('stages_5_location'),
        CONTENT.text('stages_5_self_check'),
        'inzagebriefje', 'geleerde',
    ),
    WitnessChapter(
        'witness:resolution', CONTENT.text('stages_6_title'), 'B2', 'witness_ca_hearing',
        (
            Source('praat linde over haar keuze', CONTENT.text('6_sources_1_text')),
            Source('onderzoek de herstelrichtlijn', CONTENT.text('6_sources_2_text'),
                   'witness_ca_form', CONTENT.text('6_sources_2_location')),
            Source('onderzoek het publicatieblad', CONTENT.text('6_sources_3_text'),
                   'witness_ca_board', CONTENT.text('6_sources_3_location')),
        ),
        CONTENT.text('stages_6_goal'),
        CONTENT.text('stages_6_prompt'),
        CONTENT.answers('stages_6_answers'),
        CONTENT.feedback('stages_6_feedback'),
        PUBLIC_END,
        CONTENT.text('stages_6_followup'), economy_amount('quests', 'witness:resolution', 'reward'),
        CONTENT.text('stages_6_location'),
        CONTENT.text('stages_6_self_check'),
        'sluitstuk', 'geleerde',
        (((CONTENT.text('stages_6_alternatives_1'), CONTENT.text('6_alternatives_1_2_2')),
          CONTENT.text('6_alternatives_1_2')),),
    ),
)


ENTRY_REQUIREMENTS = {('fd_ca_r11', 'witness_ca_hearing'): 'witness:authority'}


def show_journal(save):
    print(CONTENT.text('show_journal_print_2_message', TITLE=TITLE))
    for chapter in STAGES:
        if chapter.KEY not in save.get('acceptedQuests', []):
            continue
        state = chapter.state(save)
        print(CONTENT.text('show_journal_print', TITLE=chapter.TITLE, location=chapter.location))
        for source in chapter.sources:
            if source.command in state.get('sources', []):
                print(CONTENT.text('show_journal_print_6_message', value=source.display(chapter.noted_text(save, source))))
        if chapter.KEY == 'witness:pressure' and state.get('handover_read'):
            print(CONTENT.text('show_journal_print_3_message', text=pressure_link(save).text))
        if state.get('complete'):
            print(CONTENT.text('show_journal_print_4_message', value=chapter.outcome_text(state)))
    for chapter in STAGES:
        if not save['foundation'].get(chapter.KEY, {}).get('complete'):
            print(CONTENT.text('show_journal_print_5_message', location=chapter.location))
            break
