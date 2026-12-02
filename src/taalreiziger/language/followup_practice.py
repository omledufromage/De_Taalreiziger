"""Optional new-context comprehension exercises, scored separately from quests."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from dataclasses import dataclass

from taalreiziger.engine.world_clock import clean_clock


@dataclass(frozen=True)
class Exercise:
    prompt: str
    choices: tuple[str, str, str]
    correct: int
    feedback: str


@dataclass(frozen=True)
class Topic:
    name: str
    quest: str
    level: str
    exercises: tuple[Exercise, Exercise]


TOPICS = {
    'levering': Topic(
        CONTENT.text('topics_levering'), 'market_allocation:receipt', 'A2', (
            Exercise(
                CONTENT.text('topics_levering_1_prompt'),
                CONTENT.answers('topics_levering_1_choices'), CONTENT.answers('correct_indices')[0],
                CONTENT.feedback('topics_levering_1_feedback'),
            ),
            Exercise(
                CONTENT.text('topics_levering_2_prompt'),
                CONTENT.answers('topics_levering_2_choices'), CONTENT.answers('correct_indices')[1],
                CONTENT.feedback('topics_levering_2_feedback'),
            ),
        ),
    ),
    'afhalen': Topic(
        CONTENT.text('topics_afhalen'), 'adbar_kitchen:message', 'B1', (
            Exercise(
                CONTENT.text('topics_afhalen_1_prompt'),
                CONTENT.answers('topics_afhalen_1_choices'), CONTENT.answers('correct_indices')[2],
                CONTENT.feedback('topics_afhalen_1_feedback'),
            ),
            Exercise(
                CONTENT.text('topics_afhalen_2_prompt'),
                CONTENT.answers('topics_afhalen_2_choices'), CONTENT.answers('correct_indices')[3],
                CONTENT.feedback('topics_afhalen_2_feedback'),
            ),
        ),
    ),
    'melding': Topic(
        CONTENT.text('topics_melding'), 'repair_record:status', 'A2', (
            Exercise(
                CONTENT.text('topics_melding_1_prompt'),
                CONTENT.answers('topics_melding_1_choices'), CONTENT.answers('correct_indices')[4],
                CONTENT.feedback('topics_melding_1_feedback'),
            ),
            Exercise(
                CONTENT.text('topics_melding_2_prompt'),
                CONTENT.answers('topics_melding_2_choices'), CONTENT.answers('correct_indices')[5],
                CONTENT.feedback('topics_melding_2_feedback'),
            ),
        ),
    ),
    'bericht': Topic(
        CONTENT.text('topics_bericht'), 'routebook:publish', 'B2', (
            Exercise(
                CONTENT.text('topics_bericht_1_prompt'),
                CONTENT.answers('topics_bericht_1_choices'), CONTENT.answers('correct_indices')[6],
                CONTENT.feedback('topics_bericht_1_feedback'),
            ),
            Exercise(
                CONTENT.text('topics_bericht_2_prompt'),
                CONTENT.answers('topics_bericht_2_choices'), CONTENT.answers('correct_indices')[7],
                CONTENT.feedback('topics_bericht_2_feedback'),
            ),
        ),
    ),
    'enquete': Topic(
        CONTENT.text('topics_enquete'), 'listening_survey:publish', 'C1', (
            Exercise(
                CONTENT.text('topics_enquete_1_prompt'),
                CONTENT.answers('topics_enquete_1_choices'), CONTENT.answers('correct_indices')[8],
                CONTENT.feedback('topics_enquete_1_feedback'),
            ),
            Exercise(
                CONTENT.text('topics_enquete_2_prompt'),
                CONTENT.answers('topics_enquete_2_choices'), CONTENT.answers('correct_indices')[9],
                CONTENT.feedback('topics_enquete_2_feedback'),
            ),
        ),
    ),
    'wachttijd': Topic(
        CONTENT.text('topics_wachttijd'), 'waiting_time_study:publish', 'B2', (
            Exercise(
                CONTENT.text('topics_wachttijd_1_prompt'),
                CONTENT.answers('topics_wachttijd_1_choices'),
                CONTENT.answers('correct_indices')[10], CONTENT.feedback('topics_wachttijd_1_feedback'),
            ),
            Exercise(
                CONTENT.text('topics_wachttijd_2_prompt'),
                CONTENT.answers('topics_wachttijd_2_choices'),
                CONTENT.answers('correct_indices')[11], CONTENT.feedback('topics_wachttijd_2_feedback'),
            ),
        ),
    ),

    'omweg': Topic(
        CONTENT.text('topics_omweg'), 'marches:shelter', 'A2', (
            Exercise(
                CONTENT.text('topics_omweg_1_prompt'),
                CONTENT.answers('topics_omweg_1_choices'), CONTENT.answers('correct_indices')[12],
                CONTENT.feedback('topics_omweg_1_feedback'),
            ),
            Exercise(
                CONTENT.text('topics_omweg_2_prompt'),
                CONTENT.answers('topics_omweg_2_choices'), CONTENT.answers('correct_indices')[13],
                CONTENT.feedback('topics_omweg_2_feedback'),
            ),
        ),
    ),
    'tijdlijn': Topic(
        CONTENT.text('topics_tijdlijn'), 'marches:sundabar', 'B1', (
            Exercise(
                CONTENT.text('topics_tijdlijn_1_prompt'),
                CONTENT.answers('topics_tijdlijn_1_choices'), CONTENT.answers('correct_indices')[14],
                CONTENT.feedback('topics_tijdlijn_1_feedback'),
            ),
            Exercise(
                CONTENT.text('topics_tijdlijn_2_prompt'),
                CONTENT.answers('topics_tijdlijn_2_choices'), CONTENT.answers('correct_indices')[15],
                CONTENT.feedback('topics_tijdlijn_2_feedback'),
            ),
        ),
    ),
    'optreden': Topic(
        CONTENT.text('topics_optreden'), 'local_lives:perform', 'B1', (
            Exercise(
                CONTENT.text('topics_optreden_1_prompt'),
                CONTENT.answers('topics_optreden_1_choices'), CONTENT.answers('correct_indices')[16],
                CONTENT.feedback('topics_optreden_1_feedback'),
            ),
            Exercise(
                CONTENT.text('topics_optreden_2_prompt'),
                CONTENT.answers('topics_optreden_2_choices'), CONTENT.answers('correct_indices')[17],
                CONTENT.feedback('topics_optreden_2_feedback'),
            ),
        ),
    ),
    'waarneming': Topic(
        CONTENT.text('topics_waarneming'), 'luskan_apprentice:repair', 'B1–B2', (
            Exercise(
                CONTENT.text('topics_waarneming_1_prompt'),
                CONTENT.answers('topics_waarneming_1_choices'), CONTENT.answers('correct_indices')[18],
                CONTENT.feedback('topics_waarneming_1_feedback'),
            ),
            Exercise(
                CONTENT.text('topics_waarneming_2_prompt'),
                CONTENT.answers('topics_waarneming_2_choices'), CONTENT.answers('correct_indices')[19],
                CONTENT.feedback('topics_waarneming_2_feedback'),
            ),
        ),
    ),

}


def show_menu(topics, state, day):
    print(CONTENT.text('show_menu_print_2'))
    if not topics:
        print(CONTENT.text('show_menu_print_3'))
        return
    for key, topic in topics.items():
        _, _, _, status = progress(state.get(key, {}), day)
        print(CONTENT.text('show_menu_print', key=key, name=topic.name, level=topic.level, status=status))


def progress(state, day):
    first = state.get('0', {})
    second = state.get('1', {})
    first_day = first.get('done_day')
    if first_day is None:
        return 0, first, True, CONTENT.text('progress_return_4_2')
    if 'done_day' in second:
        return 1, second, False, CONTENT.text('progress_return_4_3')
    if day < min(100000, first_day + 1):
        return 1, second, False, CONTENT.text('progress_return_4_4')
    return 1, second, True, CONTENT.text('progress_return_4')


def run(game, command):
    """Handle the opt-in review command with no effects on quest records."""
    prefix = CONTENT.text('run_prefix')
    if command != prefix and not command.startswith(prefix + ' '):
        return False
    foundation = game.s.get('foundation', {})
    eligible = {key: topic for key, topic in TOPICS.items()
                if foundation.get(topic.quest, {}).get('complete')}
    day = clean_clock(game.s.get('worldClock'))['day']
    saved = game.s.get('followup_practice', {})
    key = command.removeprefix(prefix).strip()
    if not key:
        show_menu(eligible, saved, day)
        return True
    topic = eligible.get(key)
    if topic is None:
        print(CONTENT.text('run_print_4'))
        return True
    index, record, available, status = progress(saved.get(key, {}), day)
    if not available:
        print(CONTENT.text('run_print_2', name=topic.name, status=status))
        return True
    exercise = topic.exercises[index]
    print(CONTENT.text('run_print', name=topic.name, value=index + 1, level=topic.level))
    print(exercise.prompt)
    for number, choice in enumerate(exercise.choices, 1):
        print(CONTENT.text('run_print_3', number=number, choice=choice))
    try:
        choice = input(CONTENT.text('run_choice_input')).strip()
    except EOFError:
        return True
    if not choice:
        return True
    if choice not in {'1', '2', '3'}:
        print(CONTENT.text('run_print_5'))
        return True
    attempt = game.s.setdefault('followup_practice', {}).setdefault(key, {}).setdefault(str(index), {})
    attempt['attempts'] = record.get('attempts', 0) + 1
    if int(choice) == exercise.correct:
        attempt['done_day'] = day
        print(CONTENT.text('run_print_7_message', feedback=exercise.feedback))
        if index == 0:
            print(CONTENT.text('run_print_8'))
    else:
        print(CONTENT.text('run_print_9_message', feedback=exercise.feedback))
        print(CONTENT.text('run_print_6'))
    game.save()
    return True
