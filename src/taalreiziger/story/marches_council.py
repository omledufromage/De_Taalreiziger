"""Resolve the Silver Marches talks and enact place-specific mutual aid."""
from taalreiziger.records.economy import amount as economy_amount
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import RequiredAction, Source, WritingPractice, choice_code
from taalreiziger.story import marches_adbar as adbar
from taalreiziger.story import marches_felbarr as felbarr
from taalreiziger.story import marches_inland as inland
from taalreiziger.story import marches_siege as siege
from taalreiziger.story import marches_south as south

ROAD_OFFICE = 'fd_ev_r02'
MARKET = 'fd_ev_r01'
WATCH = 'fd_sm_r11'
SUNDABAR_GATE = 'fd_su_gatehouse'
FELBARR_COURT = 'fd_fe_court'

TRIAL = 'marches:trial'
DECISION = 'marches:decision'
SIGNAL_ACTION = 'hang de gele doek bij de doorgang'
READY = CONTENT.text('ready')
RENEWED = CONTENT.text('renewed')
LIMITED = CONTENT.text('limited')
LOCAL = CONTENT.text('local')
OUTCOME_TEXT = {'renewed': RENEWED, 'limited': LIMITED, 'local': LOCAL}
HISTORICAL_OUTCOMES = {text: code for code, text in OUTCOME_TEXT.items()}

REFUGE_REPORT = Source(
    'praat nemi over de tweede groep',
    CONTENT.text('refuge_report_text'),
    inland.REFUGE, CONTENT.text('refuge_report_location'),
)
SIGNAL_REPORT = Source(
    'praat ilse over het nieuwe sein',
    CONTENT.text('signal_report_text'),
    WATCH, CONTENT.text('signal_report_location'),
)
TERMS_REPORT = Source(
    'praat ria over de afgevaardigden',
    CONTENT.text('terms_report_text'),
)
ROAD_REPORT = Source(
    'praat sander over de afspraken',
    CONTENT.text('road_report_text'),
    ROAD_OFFICE, CONTENT.text('road_report_location'),
)


def stages(source_stage, council_stage):
    return (
        source_stage(
            TRIAL, CONTENT.text('stages_return_1'), 'B1–B2', ROAD_OFFICE,
            (REFUGE_REPORT, SIGNAL_REPORT),
            CONTENT.text('stages_return_1_2'),
            CONTENT.text('stages_return_1_3'),
            CONTENT.answers('stages_return_1_7_answers'),
            CONTENT.text('stages_return_1_4'),
            READY,
            CONTENT.text('stages_return_1_5'),
            economy_amount('quests', 'marches:trial', 'reward'), CONTENT.text('stages_return_1_6'),
            outcome_fixture='uitslag van de proef', profession='koerier',
            required_action=RequiredAction(
                'signal_hung', SIGNAL_ACTION, MARKET, CONTENT.text('return_1_required_action_location'),
                CONTENT.text('return_1_required_action_before'),
                CONTENT.text('return_1_required_action_done'),
                CONTENT.text('return_1_required_action_repeated'),
            ),
            writing=WritingPractice(
                CONTENT.text('return_1_writing_prompt'),
                CONTENT.text('return_1_writing_checklist'),
                CONTENT.text('return_1_writing_model'),
                ((CONTENT.text('return_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2'))),
            ),
        ),
        council_stage(
            DECISION, CONTENT.text('stages_return_2'), 'B2', MARKET,
            (TERMS_REPORT, ROAD_REPORT),
            CONTENT.text('stages_return_2_2'),
            CONTENT.text('stages_return_2_3'),
            CONTENT.answers('stages_return_2_1_answers'),
            CONTENT.text('stages_return_2_4'),
            RENEWED,
            CONTENT.text('stages_return_2_5'),
            economy_amount('quests', 'marches:decision', 'reward'), CONTENT.text('stages_return_2_6'),
            outcome_fixture='afspraak van everlund', profession='koerier',
            choice_codes=('renewed', 'limited', 'local'),
            alternatives=((CONTENT.answers('return_2_alternatives_1_answers'), LIMITED),
                          (CONTENT.answers('return_alternatives_2_1_answers'), LOCAL)),
            writing=WritingPractice(
                CONTENT.text('return_2_writing_prompt'),
                CONTENT.text('return_2_writing_checklist'),
                (CONTENT.text('2_writing_model_1'),
                 CONTENT.text('return_writing_model_2'),
                 CONTENT.text('2_writing_model_3')),
                ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('return_writing_vocabulary_2'))),
            ),
        ),
    )


def can_renew(save):
    state = save['foundation']
    terms = state.get(felbarr.TERMS, {})
    return (terms.get('complete') and felbarr.terms_choice(state) == 'trial'
            and all(state.get(stage, {}).get('complete') for stage in (TRIAL, adbar.HANDOFF, siege.HEARTH_TRACE)))


def delegate_source(save):
    if can_renew(save):
        decision = (CONTENT.text('delegate_source_decision'))
    else:
        decision = (CONTENT.text('delegate_source_decision_2'))
    reception = (CONTENT.text('delegate_source_reception'))
    return TERMS_REPORT._replace(text=f'{TERMS_REPORT.text} {decision} {reception}')


BASE_STATIONS = {inland.REFUGE: CONTENT.text('base_stations')}
PACT_STATIONS = {adbar.AWNING: CONTENT.text('pact_stations'), FELBARR_COURT: CONTENT.text('pact_stations_2')}
LEAGUE_STATIONS = {SUNDABAR_GATE: CONTENT.text('league_stations')}
ALL_STATIONS = BASE_STATIONS | PACT_STATIONS | LEAGUE_STATIONS
SOUTH_STATION = {south.COURT: CONTENT.text('south_station')}


def outcome(save):
    task = save['foundation'].get(DECISION, {})
    return OUTCOME_TEXT.get(choice_code(task, DECISION, OUTCOME_TEXT), '') if task.get('complete') else ''


def stations(save):
    choice = outcome(save)
    northern = {
        RENEWED: ALL_STATIONS,
        LIMITED: BASE_STATIONS | PACT_STATIONS,
        LOCAL: BASE_STATIONS,
    }.get(choice, {})
    southern = SOUTH_STATION if south.reception(save['foundation']) else {}
    return northern | southern


def archive_text(save):
    places = '\n'.join(CONTENT.text('archive_text_places', i=i, place=place) for i, place in enumerate(stations(save).values(), 1))
    extra = south.reception(save['foundation'])
    text = CONTENT.text('archive_text_text', value=outcome(save), places=places)
    if extra == 'nacht':
        text += CONTENT.text('archive_text')
    elif extra == 'tafel':
        text += CONTENT.text('archive_text_2')
    return text


def pending_signal(save):
    task = save['foundation'].get(TRIAL, {})
    return task.get('checked') and not (task.get('signal_hung') or task.get('complete'))


def observe(game, command):
    room = game.s['room']
    if room not in ALL_STATIONS and room not in SOUTH_STATION:
        return False
    if command not in {'vul', 'vul fles', 'vul de fles', 'vul water'}:
        return False
    if room not in stations(game.s):
        print(CONTENT.text('observe_print'))
    elif game.s['wilderness'].get('water'):
        print(CONTENT.text('observe_print_2'))
    else:
        game.s['wilderness']['water'] = 1
        game.save()
        print(CONTENT.text('observe_print_3'))
    return True


def local_scene(game):
    room = game.s['room']
    if room == MARKET:
        if outcome(game.s):
            return archive_text(game.s)
        task = game.s['foundation'].get(TRIAL, {})
        if task.get('complete'):
            return CONTENT.text('local_scene_return_2')
        if task.get('signal_hung'):
            return CONTENT.text('local_scene_return_3')
        if pending_signal(game.s):
            return CONTENT.text('local_scene_return_5') + SIGNAL_ACTION + '.'
    if room in stations(game.s):
        if room in SOUTH_STATION:
            return CONTENT.text('local_scene_return_4')
        return CONTENT.text('local_scene_return')
    return ''
