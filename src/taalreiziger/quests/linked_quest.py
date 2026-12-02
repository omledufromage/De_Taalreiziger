"""Shared lifecycle for source-based linked quests."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from dataclasses import dataclass
from functools import cache
import hashlib
from typing import NamedTuple

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.engine import answer_fields, foundation
from taalreiziger.paths import DATA_DIR
from taalreiziger.records import objects, economy
from taalreiziger.terminal_colors import source_text


class Source(NamedTuple):
    command: str
    text: str
    room: str = ''
    location: str = ''
    english: str = ''

    def display(self, text=None):
        return source_text(self.command, self.text if text is None else text)


# Stage key -> the first Stage built with that key (copies made by dataclasses.replace are not registered).
STAGES_BY_KEY = {}
LEGACY_OUTCOMES = DATA_DIR / 'legacy_outcomes.json'


def outcome_fingerprint(text):
    """Short SHA-256 of an outcome text as it was stored in saves before outcome IDs."""
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]


@cache
def legacy_outcomes():
    """Frozen map stage key -> {fingerprint of an old stored text: outcome ID}."""
    return objects.read_records(LEGACY_OUTCOMES)


def resolve_outcome(task, key, options):
    """Return the outcome ID recorded in a saved task, or None when no choice is recorded.

    ``options`` maps each outcome ID to its current text. New saves carry ``outcome_code``.
    Older saves only carry the Dutch text in ``result``: it is matched against the current
    text first and then against the frozen fingerprints, so rewording a text in the content
    files does not change the outcome of an old save.
    """
    code = task.get('outcome_code')
    if code in options:
        return code
    text = task.get('result')
    if not isinstance(text, str):
        return None
    for code, current in options.items():
        if current == text:
            return code
    code = legacy_outcomes().get(key, {}).get(outcome_fingerprint(text))
    return code if code in options else None


def choice_code(task, key, options):
    """Outcome ID for a task whose outcome IDs and current texts are given as ``{ID: text}``."""
    return resolve_outcome(task, key, options) or ''


def chosen(task, key, default=None):
    """Current text of the outcome recorded in a saved task of the registered stage ``key``.

    Returns ``default`` when no choice is recorded, and the stored text when an old save
    holds a text that no longer maps to an outcome (the behaviour before outcome IDs).
    """
    stage = STAGES_BY_KEY[key]
    code = stage.outcome_id(task)
    if code is not None:
        return stage.outcomes[code]
    return task.get('result', default)


def alternate_source(task, command):
    return (task.get('alternative_sources', {}).get(command)
            or task.get('magic_sources', {}).get(command, {}))


def remember_alternative(game, key, slot, item, text):
    task = game.s['foundation'].setdefault(key, {})
    sources = task.setdefault('sources', [])
    if slot not in sources and not task.get('complete'):
        sources.append(slot)
        task.setdefault('alternative_sources', {})[slot] = {'item': item, 'text': text}
        game.save()
        print(CONTENT.text('remember_alternative_print'))


class RequiredAction(NamedTuple):
    """A physical action that becomes available after the answer is checked."""
    flag: str
    command: str
    room: str
    location: str
    before: str
    done: str
    repeated: str


@dataclass(frozen=True)
class WritingPractice:
    prompt: str
    checklist: str
    model: str | tuple[str, ...]
    vocabulary: tuple[tuple[str, str], ...]

    def draft(self, outcome_index):
        print(self.prompt)
        try:
            draft = input(CONTENT.text('draft_input')).strip()
        except EOFError:
            return
        if not draft:
            return
        model = self.model if isinstance(self.model, str) else self.model[outcome_index]
        print(CONTENT.text('draft_print_2_message', model=model))
        print(CONTENT.text('draft_print_3_message', checklist=self.checklist))
        print(CONTENT.text('draft_print'))


# Answers with amount fields (spec 03, 3.6), by stage key: (templates as in the content file, {field: amount}).
# Kept outside the Stage dataclass so that the stage's fingerprint does not change; used only for the refusals.
ANSWER_SLOTS = {}


def register_answer_fields(key, templates, fields):
    ANSWER_SLOTS[key] = (tuple(templates), dict(fields))


@dataclass(frozen=True)
class Stage:
    KEY: str
    TITLE: str
    LEVEL: str
    START: str
    sources: tuple[Source, ...]
    goal: str
    prompt: str
    answers: tuple[str, ...]
    feedback: str
    result: str
    followup: str
    reward: int
    location: str
    self_check: str = ''
    outcome_fixture: str = 'werkbericht'
    profession: str = 'geleerde'
    alternatives: tuple[tuple[tuple[str, ...], str], ...] = ()


    writing: WritingPractice | None = None
    vocabulary: tuple[tuple[str, str], ...] = ()
    choice_codes: tuple[str, ...] = ()
    required_action: RequiredAction | None = None
    def __post_init__(self):
        STAGES_BY_KEY.setdefault(self.KEY, self)

    @property
    def reward_money(self):
        """The reward as a Money in the coin type of its registry entry (the stage key is the registry key);
        `reward` stays the value in copper. A stage without a matching entry pays copper."""
        return economy.reward_money(self.KEY, self.reward)

    @property
    def outcomes(self):
        """Outcome ID -> current text. The IDs are stored in saves: never reorder alternatives.

        Without ``choice_codes`` the IDs are positional: 'main', then 'alternative' (one
        alternative) or 'alternative_1', 'alternative_2', ... (several).
        """
        texts = (self.result, *(outcome for _, outcome in self.alternatives))
        codes = self.choice_codes or ('main', *(
            ('alternative',) if len(self.alternatives) == 1
            else (f'alternative_{index}' for index in range(1, len(self.alternatives) + 1))))
        return dict(zip(codes, texts))

    def outcome_id(self, task):
        return resolve_outcome(task, self.KEY, self.outcomes)

    def outcome_text(self, task):
        """Current text of the recorded outcome; the main result when none is recorded."""
        code = self.outcome_id(task)
        return self.outcomes[code] if code is not None else task.get('result', self.result)

    def glossary(self):
        return self.vocabulary or (self.writing.vocabulary if self.writing else ())

    def state(self, save):
        return foundation.initialize(save).setdefault(self.KEY, {})

    def progress(self, save):
        task = self.state(save)
        if task.get('checked'):
            return CONTENT.text('progress_return_2')
        return CONTENT.text('progress_return', value=len(task.get('sources', [])), value_2=len(self.sources))

    def pending_action(self, task):
        action = self.required_action
        if action and task.get('checked') and not (task.get(action.flag) or task.get('complete')):
            return action
        return None

    def observe(self, game, command):
        room = game.s['room']
        action = self.required_action
        if action and command == action.command and room == action.room:
            task = game.s['foundation'].get(self.KEY, {})
            if self.pending_action(task):
                task[action.flag] = True
                game.save()
                print(action.done)
            elif task.get(action.flag) or task.get('complete'):
                print(action.repeated)
            else:
                print(action.before)
            return True
        verb, _, target = command.partition(' ')
        inspecting = verb in {'onderzoek', 'bekijk'}
        if room == self.START and inspecting and strip_article(target) == self.outcome_fixture:
            state = self.state(game.s)
            text = self.outcome_text(state) if state.get('complete') else self.goal
            print(text)
            return True
        for source in self.sources:
            if room != (source.room or self.START):
                continue
            source_verb, _, source_target = source.command.partition(' ')
            same_fixture = inspecting and source_verb == 'onderzoek' and (
                strip_article(target) == strip_article(source_target)
            )
            if command != source.command and not same_fixture:
                continue
            print(source.display())
            if self.KEY in game.s.get('acceptedQuests', []):
                seen = self.state(game.s).setdefault('sources', [])
                if source.command not in seen:
                    seen.append(source.command)
                    game.save()
            return True
        return False

    def available_sources(self, save):
        return self.sources

    def has_read_source(self, save, source):
        task = save['foundation'].get(self.KEY, {})
        return source.command in task.get('sources', ())

    def noted_text(self, save, source):
        alternate = alternate_source(self.state(save), source.command)
        return alternate.get('text', source.text)

    def writing_feedback(self):
        if self.writing:
            print(CONTENT.text('writing_feedback_print'))
        elif self.self_check:
            print(self.self_check)

    def draft_model_index(self, task, save):
        code = self.outcome_id(task)
        return list(self.outcomes).index(code) if code is not None else 0

    def perform(self, game, action):
        task = self.state(game.s)
        if action == 'woorden':
            if not self.glossary():
                print(CONTENT.text('perform_print_8'))
                return True
            for term, explanation in self.glossary():
                print(CONTENT.text('perform_print', term=term, explanation=explanation))
            return True
        if self.writing and action == 'schrijf':
            if not (task.get('checked') or task.get('complete')):
                print(CONTENT.text('perform_print_9'))
                return True
            self.writing.draft(self.draft_model_index(task, game.s))
            return True
        if task.get('complete'):
            print(self.outcome_text(task))
            if action == 'lees' and self.writing:
                print(CONTENT.text('perform_print_10'))
            if action == 'lees' and self.glossary():
                print(CONTENT.text('perform_print_11'))
        elif action in {'start', 'lees'}:
            print(self.goal)
            for source in self.sources:
                print(CONTENT.text('perform_print_16_message', command=source.command, value=CONTENT.text('perform_print_3', location=source.location) if source.location else CONTENT.text('perform_print_17')))
            print(CONTENT.text('perform_print_12'))
            print(self.prompt)
            if self.glossary():
                print(CONTENT.text('perform_print_14'))
            if physical := self.pending_action(task):
                print(CONTENT.text('perform_print_2', location=physical.location, command=physical.command))
            print(CONTENT.text('perform_print_13'))
        elif game.s['room'] != self.START:
            print(CONTENT.text('perform_print_15'))
        elif action.startswith('antwoord '):
            if len(task.get('sources', ())) != len(self.sources):
                needed = CONTENT.text('perform_needed') if len(self.sources) == 2 else CONTENT.text('perform_needed_2')
                print(CONTENT.text('perform_print_4', needed=needed))
                return True
            answer = action.removeprefix('antwoord ').rstrip('.!?')
            templates, amounts = ANSWER_SLOTS.get(self.KEY, ((), {}))
            slip = answer_fields.find_slip(answer, templates, **amounts) if templates else None
            if refusal := answer_fields.form_refusal(slip):
                print(refusal)   # a form slip, not a misreading: no attempt counted
                return True
            task['attempts'] = task.get('attempts', 0) + 1
            options = ((self.answers, self.result), *self.alternatives)
            match = next(((index, outcome) for index, (answers, outcome) in enumerate(options)
                          if answer in answers), None)
            if match is not None:
                index, result = match
                task['checked'] = True
                if self.alternatives:
                    # Kept for saves opened by older versions; outcome_code is authoritative.
                    task['result'] = result
                if self.alternatives or self.choice_codes:
                    task['outcome_code'] = list(self.outcomes)[index]
                print(CONTENT.text('perform_print_21_message', result=result))
                if physical := self.pending_action(task):
                    print(CONTENT.text('perform_print_6', location=physical.location, command=physical.command))
                self.writing_feedback()
            else:
                print(self.feedback)
                if pointer := answer_fields.coin_pointer(slip):
                    print(pointer)
            game.save()
        elif action == 'inleveren':
            if not task.get('checked'):
                print(CONTENT.text('perform_print_20'))
                return True
            if physical := self.pending_action(task):
                print(CONTENT.text('perform_print_7', location=physical.location, command=physical.command))
                return True
            task['complete'] = True
            objects.grant_items(game.s, self.KEY)
            result = self.outcome_text(task)
            evidence = {'task': self.KEY, 'attempts': task['attempts'], 'result': result,
                        'assessment_limits': CONTENT.text('perform_evidence_assessment_limits')}
            tools = {source['item'] for source in
                     (*task.get('magic_sources', {}).values(), *task.get('alternative_sources', {}).values())}
            if tools:
                evidence['hulpmiddelen'] = sorted(tools)
            if task.get('source_translation_help'):
                evidence['source_translation_help'] = list(task['source_translation_help'])
            foundation.finish_paid_quest(game.s, self.profession, self.reward_money, evidence)
            game.save()
            print(CONTENT.text('perform_print_5', result=result, reward=self.reward_money, profession=self.profession))
            print(self.followup)
        else:
            print(CONTENT.text('perform_print_18'))
        return True



class ConditionalUpdate(Stage):
    """Use the original agreement to select the current message and accepted replies."""

    def current(self, save):
        prior = chosen(save['foundation'].get(self.predecessor, {}), self.predecessor, self.default_choice)
        return self.updates[prior]

    def noted_text(self, save, source):
        text = super().noted_text(save, source)
        if strip_article(source.command.partition(' ')[2]) == self.update_fixture:
            return text + '\n' + self.current(save)[0]
        return text

    def observe(self, game, command):
        handled = super().observe(game, command)
        verb, _, target = command.partition(' ')
        if (handled and self.KEY in game.s.get('acceptedQuests', []) and game.s['room'] == self.START
                and verb in {'onderzoek', 'bekijk'} and strip_article(target) == self.update_fixture):
            print(self.current(game.s)[0])
        return handled

    def perform(self, game, action):
        state = self.state(game.s)
        if (game.s['room'] == self.START and not state.get('complete')
                and action.startswith('antwoord ') and len(state.get('sources', [])) == len(self.sources)):
            reply = action.removeprefix('antwoord ').rstrip('.!?')
            all_valid = self.answers + tuple(answer for variants, _ in self.alternatives for answer in variants)
            if reply in all_valid and reply not in self.current(game.s)[1]:
                state['attempts'] = state.get('attempts', 0) + 1
                game.save()
                print(self.wrong_branch_feedback)
                return True
        return super().perform(game, action)
