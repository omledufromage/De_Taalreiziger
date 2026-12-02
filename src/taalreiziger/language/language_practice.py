"""Optional A2–B1 writing practice based on situations from existing quests."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from dataclasses import dataclass

from taalreiziger.language.answer_quality import normalize


@dataclass(frozen=True)
class Exercise:
    name: str
    level: str
    quest: str
    context: str
    sentence: str
    answers: tuple[str, ...]
    hint: str


EXERCISES = {
    'doos': Exercise(
        CONTENT.text('exercises_doos_name'), 'A2', 'northern_everyday:threshold',
        CONTENT.text('exercises_doos_context'),
        CONTENT.text('exercises_doos_sentence'), CONTENT.answers('exercises_doos_answers'),
        CONTENT.text('exercises_doos_hint'),
    ),
    'pakket': Exercise(
        CONTENT.text('exercises_pakket_name'), 'A2', 'northern_everyday:threshold',
        CONTENT.text('exercises_pakket_context'),
        CONTENT.text('exercises_pakket_sentence'), CONTENT.answers('exercises_pakket_answers'),
        CONTENT.text('exercises_pakket_hint'),
    ),
    'afgeven': Exercise(
        CONTENT.text('exercises_afgeven_name'), 'A2', 'northern_everyday:threshold',
        CONTENT.text('exercises_afgeven_context'),
        CONTENT.text('exercises_afgeven_sentence'), CONTENT.answers('exercises_afgeven_answers'),
        CONTENT.text('exercises_afgeven_hint'),
    ),
    'ophalen': Exercise(
        CONTENT.text('exercises_ophalen_name'), 'A2', 'northern_everyday:threshold',
        CONTENT.text('exercises_ophalen_context'),
        CONTENT.text('exercises_ophalen_sentence'), CONTENT.answers('exercises_ophalen_answers'),
        CONTENT.text('exercises_ophalen_hint'),
    ),
    'doorgeven': Exercise(
        CONTENT.text('exercises_doorgeven_name'), 'B1', 'northern_everyday:threshold',
        CONTENT.text('exercises_doorgeven_context'),
        CONTENT.text('exercises_doorgeven_sentence'), CONTENT.answers('exercises_doorgeven_answers'),
        CONTENT.text('exercises_doorgeven_hint'),
    ),
    'ons': Exercise(
        CONTENT.text('exercises_ons_name'), 'A2', 'academy_cover:plan',
        CONTENT.text('exercises_ons_context'),
        CONTENT.text('exercises_ons_sentence'), CONTENT.answers('exercises_ons_answers'),
        CONTENT.text('exercises_ons_hint'),
    ),
    'onze': Exercise(
        CONTENT.text('exercises_onze_name'), 'A2', 'study:booking',
        CONTENT.text('exercises_onze_context'),
        CONTENT.text('exercises_onze_sentence'), CONTENT.answers('exercises_onze_answers'),
        CONTENT.text('exercises_onze_hint'),
    ),
    'uw': Exercise(
        CONTENT.text('exercises_uw_name'), 'A2', 'civic_receipt:status',
        CONTENT.text('exercises_uw_context'),
        CONTENT.text('exercises_uw_sentence'), CONTENT.answers('exercises_uw_answers'),
        CONTENT.text('exercises_uw_hint'),
    ),
    'afspraak': Exercise(
        CONTENT.text('exercises_afspraak_name'), 'B1', 'housing:update',
        CONTENT.text('exercises_afspraak_context'),
        CONTENT.text('exercises_afspraak_sentence'), CONTENT.answers('exercises_afspraak_answers'),
        CONTENT.text('exercises_afspraak_hint'),
    ),
    'bericht': Exercise(
        CONTENT.text('exercises_bericht_name'), 'B1', 'civic_receipt:status',
        CONTENT.text('exercises_bericht_context'),
        CONTENT.text('exercises_bericht_sentence'), CONTENT.answers('exercises_bericht_answers'),
        CONTENT.text('exercises_bericht_hint'),
    ),
    'aanmelden': Exercise(
        CONTENT.text('exercises_aanmelden_name'), 'A2', 'coast_handoff:receipt',
        CONTENT.text('exercises_aanmelden_context'),
        CONTENT.text('exercises_aanmelden_sentence'), CONTENT.answers('exercises_aanmelden_answers'),
        CONTENT.text('exercises_aanmelden_hint'),
    ),
    'elkaar': Exercise(
        CONTENT.text('exercises_elkaar_name'), 'B1', 'academy_cover:plan',
        CONTENT.text('exercises_elkaar_context'),
        CONTENT.text('exercises_elkaar_sentence'), CONTENT.answers('exercises_elkaar_answers'),
        CONTENT.text('exercises_elkaar_hint'),
    ),
    'niemand': Exercise(
        CONTENT.text('exercises_niemand_name'), 'A2', 'witness:missed',
        CONTENT.text('exercises_niemand_context'),
        CONTENT.text('exercises_niemand_sentence'), CONTENT.answers('exercises_niemand_answers'),
        CONTENT.text('exercises_niemand_hint'),
    ),
    'erop': Exercise(
        CONTENT.text('exercises_erop_name'), 'B1', 'medium:detail:question',
        CONTENT.text('exercises_erop_context'),
        CONTENT.text('exercises_erop_sentence'), CONTENT.answers('exercises_erop_answers'),
        CONTENT.text('exercises_erop_hint'),
    ),
    'nemen': Exercise(
        CONTENT.text('exercises_nemen_name'), 'A2', 'rauvin_access:choice',
        CONTENT.text('exercises_nemen_context'),
        CONTENT.text('exercises_nemen_sentence'), CONTENT.answers('exercises_nemen_answers'),
        CONTENT.text('exercises_nemen_hint'),
    ),
    'zeggen': Exercise(
        CONTENT.text('exercises_zeggen_name'), 'B1', 'reopening_residents:announcement',
        CONTENT.text('exercises_zeggen_context'),
        CONTENT.text('exercises_zeggen_sentence'), CONTENT.answers('exercises_zeggen_answers'),
        CONTENT.text('exercises_zeggen_hint'),
    ),
    'worden': Exercise(
        CONTENT.text('exercises_worden_name'), 'B1', 'joiners_passage:notice',
        CONTENT.text('exercises_worden_context'),
        CONTENT.text('exercises_worden_sentence'), CONTENT.answers('exercises_worden_answers'),
        CONTENT.text('exercises_worden_hint'),
    ),
    'vergeten': Exercise(
        CONTENT.text('exercises_vergeten_name'), 'A2', 'rehearsal:update',
        CONTENT.text('exercises_vergeten_context'),
        CONTENT.text('exercises_vergeten_sentence'), CONTENT.answers('exercises_vergeten_answers'),
        CONTENT.text('exercises_vergeten_hint'),
    ),
    'laten': Exercise(
        CONTENT.text('exercises_laten_name'), 'B1', 'harbor_charge:authority',
        CONTENT.text('exercises_laten_context'),
        CONTENT.text('exercises_laten_sentence'), CONTENT.answers('exercises_laten_answers'),
        CONTENT.text('exercises_laten_hint'),
    ),
}


def show_menu(keys):
    print(CONTENT.text('show_menu_print_2'))
    for key in keys:
        exercise = EXERCISES[key]
        print(CONTENT.text('show_menu_print', key=key, name=exercise.name, level=exercise.level))


def run(game, command):
    prefix = CONTENT.text('run_prefix')
    if command != prefix and not command.startswith(prefix + ' '):
        return False
    key = command.removeprefix(prefix).strip()
    if key == 'opdracht':
        current = game.s.get('trackedQuest')
        keys = [key for key, exercise in EXERCISES.items() if exercise.quest == current]
        if keys:
            show_menu(keys)
        else:
            print(CONTENT.text('run_print_5'))
        return True
    if not key:
        show_menu(EXERCISES)
        return True
    exercise = EXERCISES.get(key)
    if exercise is None:
        print(CONTENT.text('run_print_2'))
        return True

    print(CONTENT.text('run_print', name=exercise.name, level=exercise.level))
    print(exercise.context)
    print(exercise.sentence.format(CONTENT.text('run_print_3')))
    answers = {normalize(answer): answer for answer in exercise.answers}
    while True:
        try:
            reply = input(CONTENT.text('run_reply_input')).strip()
        except EOFError:
            return True
        if not reply:
            return True
        if reply == '?':
            print(exercise.hint)
            continue
        answer = normalize(reply)
        if answer == 'voorbeeld':
            model = exercise.sentence.format(exercise.answers[0])
            print(CONTENT.text('run_print_6_message', value=model[0].upper(), value_2=model[1:]))
            print(exercise.hint)
            return True
        if answer in answers:
            completion = exercise.sentence.format(answers[answer])
            print(CONTENT.text('run_print_7_message', value=completion[0].upper(), value_2=completion[1:]))
            print(exercise.hint)
            return True
        print(CONTENT.text('run_print_4'))
