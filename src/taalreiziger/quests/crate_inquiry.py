"""A three-town investigation with alternate sources and persistent outcomes."""
from taalreiziger.records.economy import amount as economy_amount
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from dataclasses import dataclass

from taalreiziger.terminal_colors import source_text
from taalreiziger.language.answer_quality import normalize, strip_article
from taalreiziger.engine.foundation import finish_paid_quest

TITLE = CONTENT.title
CITY = CONTENT.text('city')
DESK = 'crate_wd_desk'
LEILON = 'crate_ll_desk'
DEPOT = 'crate_nw_desk'
LEADS = {
    'mensen': ('gesprek', 'volmacht'),
    'register': ('overdracht', 'bewaarregel'),
}
OUTCOMES = {
    'balie': (
        'mensen', CONTENT.text('outcomes_balie_2'),
        CONTENT.text('outcomes_balie_3'),
    ),
    'bewaren': (
        'register', CONTENT.text('outcomes_bewaren_2'),
        CONTENT.text('outcomes_bewaren_3'),
    ),
}


@dataclass(frozen=True)
class Evidence:
    name: str
    room: str
    command: str
    text: str
    note: str


SOURCES = {
    'klacht': Evidence(CONTENT.text('sources_klacht_name'), DESK, 'onderzoek het bericht uit triboar',
        CONTENT.text('sources_klacht_text'),
        CONTENT.text('sources_klacht_note')),
    'omslag': Evidence(CONTENT.text('sources_omslag_name'), 'crate_wd_archive', 'onderzoek de verzendomslag',
        CONTENT.text('sources_omslag_text'),
        CONTENT.text('sources_omslag_note')),
    'index': Evidence(CONTENT.text('sources_index_name'), 'crate_wd_labels', 'onderzoek de labelindex',
        CONTENT.text('sources_index_text'),
        CONTENT.text('sources_index_note')),
    'loket': Evidence(CONTENT.text('sources_loket_name'), LEILON, 'onderzoek het zoekbriefje',
        CONTENT.text('sources_loket_text'),
        CONTENT.text('sources_loket_note')),
    'gesprek': Evidence(CONTENT.text('sources_gesprek_name'), 'crate_ll_bench', 'praat dina over de tijden',
        CONTENT.text('sources_gesprek_text'),
        CONTENT.text('sources_gesprek_note')),
    'volmacht': Evidence(CONTENT.text('sources_volmacht_name'), 'crate_ll_bench', 'onderzoek de volmacht',
        CONTENT.text('sources_volmacht_text'),
        CONTENT.text('sources_volmacht_note')),
    'overdracht': Evidence(CONTENT.text('sources_overdracht_name'), 'crate_ll_register', 'onderzoek het overdrachtsregister',
        CONTENT.text('sources_overdracht_text'),
        CONTENT.text('sources_overdracht_note')),
    'bewaarregel': Evidence(CONTENT.text('sources_bewaarregel_name'), 'crate_ll_register', 'onderzoek de bewaarinstructie',
        CONTENT.text('sources_bewaarregel_text'),
        CONTENT.text('sources_bewaarregel_note')),
    'ontvangst': Evidence(CONTENT.text('sources_ontvangst_name'), DEPOT, 'onderzoek het ontvangstboek',
        CONTENT.text('sources_ontvangst_text'),
        CONTENT.text('sources_ontvangst_note')),
    'zegel': Evidence(CONTENT.text('sources_zegel_name'), 'crate_nw_storage', 'onderzoek het depotrapport',
        CONTENT.text('sources_zegel_text'),
        CONTENT.text('sources_zegel_note')),
    'claim': Evidence(CONTENT.text('sources_claim_name'), 'crate_nw_claims', 'onderzoek de aanvraag',
        CONTENT.text('sources_claim_text'),
        CONTENT.text('sources_claim_note')),
}


@dataclass(frozen=True)
class Chapter:
    KEY: str
    TITLE: str
    LEVEL: str
    START: str
    location: str
    goal: str
    required: tuple[str, ...]
    question: str
    options: tuple[str, ...]
    choices: tuple[str, ...]
    correct: int
    hint: str
    result: str
    reward: int

    def state(self, save):
        return save['foundation'].setdefault(self.KEY, {})

    def progress(self, save):
        chapter = self.state(save)
        if chapter.get('checked'):
            return CONTENT.text('progress_return_2')
        return CONTENT.text('progress_return')

    def perform(self, game, action):
        case = dossier(game.s)
        chapter = self.state(game.s)
        if action == 'journaal':
            journal(case)
        elif action == 'voorbeeld' and self.START == DEPOT:
            writing_model(case)
        elif chapter.get('complete'):
            print(case.get('resolution', self.result) if self.START == DEPOT else self.result)
        elif action in {'start', 'lees'}:
            brief(self, case)
        elif game.s['room'] != self.START:
            print(CONTENT.text('perform_print', location=self.location))
        elif action.startswith('antwoord '):
            self.answer(game, case, chapter, action.removeprefix('antwoord '))
        elif action.startswith('keuze ') and self.START == DEPOT:
            choose_outcome(game, case, chapter, action.removeprefix('keuze '))
        elif action == 'inleveren':
            self.finish(game, case, chapter)
        else:
            print(CONTENT.text('perform_print_2'))
        return True

    def answer(self, game, case, chapter, reply):
        read = set(case['sources'])
        if not set(self.required) <= read:
            print(CONTENT.text('answer_print'))
            return
        if self.START == LEILON and not any(set(keys) <= read for keys in LEADS.values()):
            print(CONTENT.text('answer_print_2'))
            return
        if chapter.get('checked'):
            print(self.result)
            return
        answer = normalize(reply.rstrip('.!?'))
        if answer not in set(self.choices) | {str(i) for i in range(1, 4)}:
            print(CONTENT.text('answer_print_3'))
            return
        chapter['attempts'] = chapter.get('attempts', 0) + 1
        if answer == str(self.correct) or answer == self.choices[self.correct - 1]:
            chapter['checked'] = True
            print(self.result)
            if self.START == DEPOT:
                show_outcomes()
            else:
                print(CONTENT.text('answer_print_4'))
        else:
            print(self.hint)
        game.save()

    def finish(self, game, case, chapter):
        if not chapter.get('checked'):
            print(CONTENT.text('finish_print_3'))
            return
        end = case.get('ending')
        if self.START == DEPOT and end is None:
            show_outcomes()
            return
        chapter['complete'] = True
        if self.START == DEPOT:
            case['resolution'] = OUTCOMES[end][2]
        result = case['resolution'] if self.START == DEPOT else self.result
        finish_paid_quest(game.s, 'koerier', self.reward, {
            'task': self.KEY, 'attempts': chapter['attempts'], 'result': result,
            'assessment_limits': CONTENT.text('finish_assessment_limits'),
        })
        game.save()
        print(result)
        print(CONTENT.text('finish_print', reward=self.reward))
        if self.START == DEPOT:
            print(CONTENT.text('finish_print_4'))
        else:
            next_chapter = STAGES[STAGES.index(self) + 1]
            print(CONTENT.text('finish_print_2', location=next_chapter.location))


STAGES = (
    Chapter('crate:label', CONTENT.text('stages_1_title'), 'A2', DESK,
        CONTENT.text('stages_1_2'),
        CONTENT.text('first_chapter_goal'),
        (CONTENT.text('stages_1_6'), CONTENT.text('stages_1_2_2'), CONTENT.text('stages_1_3_2')), CONTENT.text('stages_1_3'),
        CONTENT.answers('stages_1'),
        (CONTENT.text('stages_1_7'), CONTENT.text('stages_1_2_3'), CONTENT.text('stages_1_3_3')), CONTENT.answers('correct_indices')[0], CONTENT.text('stages_1_4'),
        CONTENT.text('stages_1_5'), economy_amount('quests', 'crate:label', 'reward')),
    Chapter('crate:handover', CONTENT.text('stages_2_title'), 'B1', LEILON,
        CONTENT.text('stages_2_2'),
        CONTENT.text('second_chapter_goal'),
        (CONTENT.text('stages_2_1'),), CONTENT.text('stages_2_3'),
        CONTENT.answers('stages_2'),
        (CONTENT.text('stages_2_1_2'), CONTENT.text('stages_2_6'), CONTENT.text('stages_2_3_2')), CONTENT.answers('correct_indices')[1],
        CONTENT.text('stages_2_4'),
        CONTENT.text('stages_2_5'), economy_amount('quests', 'crate:handover', 'reward')),
    Chapter('crate:report', CONTENT.text('stages_3_title'), 'B2', DEPOT,
        CONTENT.text('stages_3_2'),
        CONTENT.text('third_chapter_goal'),
        (CONTENT.text('stages_3_1'), CONTENT.text('stages_3_2_2'), CONTENT.text('stages_3_6')), CONTENT.text('stages_3_3'),
        CONTENT.answers('stages_3'),
        (CONTENT.text('stages_3_1_2'), CONTENT.text('stages_3_2_3'), CONTENT.text('stages_3_7')), CONTENT.answers('correct_indices')[2],
        CONTENT.text('stages_3_4'),
        CONTENT.text('stages_3_5'), economy_amount('quests', 'crate:report', 'reward')),
)


SOURCE_CHAPTER = {source: chapter.KEY for chapter in STAGES for source in chapter.required}
SOURCE_CHAPTER.update((source, STAGES[1].KEY) for keys in LEADS.values() for source in keys)


def open_lead(game, action):
    if (action.startswith('spoor ') and game.s['room'] == LEILON
            and STAGES[1].KEY in game.s.get('acceptedQuests', [])):
        # A missing document may still be recovered after the Leilon handoff.
        choose_lead(game, dossier(game.s), action.removeprefix('spoor '))
        return True
    return False


def dossier(save):
    return save['foundation'].setdefault('crate_inquiry', {'sources': [], 'leads': []})


def show_outcomes():
    for key, (_, description, _) in OUTCOMES.items():
        print(CONTENT.text('show_outcomes_print', key=key, description=description))
    print(CONTENT.text('show_outcomes_print_2'))


def brief(chapter, case):
    print(chapter.goal)
    sources = list(chapter.required)
    if chapter.START == LEILON:
        print(CONTENT.text('brief_print_4'))
        for lead in case['leads']:
            sources.extend(LEADS[lead])
    if chapter.START == DEPOT:
        print(CONTENT.text('brief_print_5'))
    for key in sources:
        source = SOURCES[key]
        from_room = {  # The player-facing room labels are reference points.
            DESK: 'dossierloket', 'crate_wd_archive': CONTENT.text('brief_from_room_crate_wd_archive'),
            'crate_wd_labels': CONTENT.text('brief_from_room_crate_wd_labels'), LEILON: 'tussenbalie',
            'crate_ll_bench': CONTENT.text('brief_from_room_crate_ll_bench'), 'crate_ll_register': CONTENT.text('brief_from_room_crate_ll_register'),
            DEPOT: 'ontvangstloket', 'crate_nw_storage': CONTENT.text('brief_from_room_crate_nw_storage'), 'crate_nw_claims': CONTENT.text('brief_from_room_crate_nw_claims'),
        }[source.room]
        print(CONTENT.text('brief_print', command=source.command, from_room=from_room))
    print(chapter.question)
    for number, choice in enumerate(chapter.options, 1):
        print(CONTENT.text('brief_print_2', number=number, choice=choice))
    print(CONTENT.text('brief_print_3'))
    if chapter.START == DEPOT and set(chapter.required) <= set(case['sources']):
        show_outcomes()


def choose_lead(game, case, lead):
    if lead not in LEADS:
        print(CONTENT.text('choose_lead_print'))
        return
    if lead not in case['leads']:
        case['leads'].append(lead)
        game.save()
    print(CONTENT.text('choose_lead_print_2') if lead == 'mensen' else
          CONTENT.text('choose_lead_print_3'))


def choose_outcome(game, case, chapter, ending):
    if not chapter.get('checked'):
        print(CONTENT.text('choose_outcome_print_3'))
        return
    if ending not in OUTCOMES:
        show_outcomes()
        return
    lead, _, outcome = OUTCOMES[ending]
    necessary = LEADS[lead][1]
    if necessary not in case['sources']:
        source = SOURCES[necessary]
        print(CONTENT.text('choose_outcome_print', value=source.name.lower()))
        return
    case['ending'] = ending
    game.save()
    print(CONTENT.text('choose_outcome_print_2'))
    print(outcome)


def writing_model(case):
    if 'resolution' not in case:
        print(CONTENT.text('writing_model_print_3'))
        return
    print(CONTENT.text('writing_model_print'))
    print(CONTENT.text('writing_model_print_4_message', value=case['resolution']))
    print(CONTENT.text('writing_model_print_2'))


def journal(case):
    print(CONTENT.text('journal_print_message', TITLE=TITLE))
    if not case['sources']:
        print(CONTENT.text('journal_print_2'))
    for key in case['sources']:
        print(CONTENT.text('journal_print_4_message', name=SOURCES[key].name, note=SOURCES[key].note))
    if case.get('resolution'):
        print(case['resolution'])


def observe(game, command):
    accepted = game.s.get('acceptedQuests', [])
    if not any(chapter.KEY in accepted for chapter in STAGES):
        return False
    case = dossier(game.s)
    if game.s['room'] == DEPOT and command in {'onderzoek eindbericht', 'onderzoek het eindbericht',
                                                'bekijk eindbericht', 'bekijk het eindbericht'}:
        print(case.get('resolution', CONTENT.text('no_final_report')))
        return True
    verb, _, subject = command.partition(' ')
    for key, source in SOURCES.items():
        if source.room != game.s['room']:
            continue
        expected, _, target = source.command.partition(' ')
        if command != source.command and not (
            expected == 'onderzoek' and verb in {'onderzoek', 'bekijk'}
            and strip_article(subject) == strip_article(target)
        ):
            continue
        if SOURCE_CHAPTER[key] not in accepted:
            print(CONTENT.text('observe_print'))
            return True
        lead = next((name for name, keys in LEADS.items() if key in keys), None)
        if lead and lead not in case['leads']:
            print(CONTENT.text('observe_print_2'))
            return True
        if key not in case['sources']:
            case['sources'].append(key)
            game.save()
        print(source_text(source.command, source.text))
        return True
    return False
