"""Wie komt er deze keer? — the Neverwinter opening."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from dataclasses import replace

from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice, choice_code
from taalreiziger.story import marches_coast
from taalreiziger.story import marches_inland
from taalreiziger.story import marches_siege
from taalreiziger.story import marches_adbar
from taalreiziger.story import marches_felbarr
from taalreiziger.story import marches_south
from taalreiziger.story import marches_council
from taalreiziger.story import marches_aftercare
from taalreiziger.story import marches_authority
from taalreiziger.story import marches_ride

CITY = CONTENT.text('city')
TITLE = CONTENT.title
TERRACE = 'fd_nw_works_terrace'
RESIDENTS = 'fd_nw_residents_desk'
BENCH = 'fd_nw_joiners_bench'
PATH = 'fd_nw_upper_path'
DOCK = 'fd_nw_ext01'
SHELTER = 'marches:shelter'
LEAD = 'marches:lead'

ARRIVAL = CONTENT.text('arrival')
PORT_PERMISSION = CONTENT.text('port_permission')
PORT_PUBLIC = CONTENT.text('port_public')

class PersonalLead(Stage):
    """Keep Mara's request and the rumour in their proper chapter."""

    def observe(self, game, command):
        if self.KEY not in game.s['acceptedQuests']:
            for source in self.sources:
                if command == source.command and game.s['room'] == (source.room or self.START):
                    print(CONTENT.text('observe_print_2'))
                    return True
        return super().observe(game, command)


class CoastalChapter(PersonalLead):
    def perform(self, game, action):
        if self.KEY == marches_coast.WITNESS:
            task = game.s['foundation'].get(self.KEY, {})
            if action in {'start', 'lees'} and not task.get('complete') and public_scope(game):
                print(CONTENT.text('perform_print_3_message', PUBLIC_QUESTION=marches_coast.PUBLIC_QUESTION))
            if action.startswith('antwoord ') and len(task.get('sources', ())) == len(self.sources):
                witnessed_by = 'havenwerker' if marches_coast.LOTTE.command in task.get('alternative_sources', {}) else 'lotte'
                eligible = tuple(answer for answer in self.answers if answer.startswith(witnessed_by + ' '))
                return Stage.perform(replace(self, answers=eligible), game, action)
        return super().perform(game, action)

    def observe(self, game, command):
        task = game.s['foundation'].get(self.KEY, {})
        if (self.KEY == marches_coast.WITNESS and command == marches_coast.LOTTE.command
                and game.s['room'] == self.START
                and marches_coast.LOTTE.command in task.get('alternative_sources', {})):
            print(CONTENT.text('observe_print'))
            return True
        return super().observe(game, command)


class AdbarHandoff(PersonalLead):
    def perform(self, game, action):
        if not action.startswith('antwoord '):
            return super().perform(game, action)
        if marches_adbar.offer_choice(game.s['foundation']) == 'guide':
            return Stage.perform(replace(self, answers=()), game, action)
        return Stage.perform(replace(self, alternatives=()), game, action)


class CouncilChapter(PersonalLead):
    def available_sources(self, save):
        return (marches_council.delegate_source(save), self.sources[1])

    def observe(self, game, command):
        current = replace(self, sources=self.available_sources(game.s))
        return PersonalLead.observe(current, game, command)

    def perform(self, game, action):
        if (action.startswith(('antwoord liga ', 'antwoord liga voor '))
                and not marches_council.can_renew(game.s)
                and game.s['room'] == self.START
                and not game.s['foundation'].get(self.KEY, {}).get('complete')):
            task = game.s['foundation'].get(self.KEY, {})
            if len(task.get('sources', ())) == len(self.sources):
                print(CONTENT.text('perform_print'))
                return True
        return super().perform(game, action)


def public_scope(game):
    task = game.s['foundation'].get(LEAD, {})
    return task.get('complete') and choice_code(task, LEAD, {'private': PORT_PERMISSION, 'public': PORT_PUBLIC}) == 'public'


def observe(game, command):
    return (marches_coast.public_tip(game, command, public_scope(game))
            or marches_siege.observe(game, command)
            or marches_adbar.observe(game, command)
            or marches_felbarr.observe(game, command)
            or marches_council.observe(game, command)
            or marches_aftercare.observe(game, command)
            or marches_authority.observe(game, command))


STAGES = (
    Stage(
        SHELTER, CONTENT.text('stages_1_title'), 'A2', TERRACE,
        (
            Source('praat mare over de storm',
                   CONTENT.text('stages_sources_1_text'),
                   BENCH, CONTENT.text('stages_sources_1_location'),
                   CONTENT.text('stages_sources_1_english')),
            Source('praat mara veld over de kinderen',
                   CONTENT.text('1_sources_2_text'),
                   PATH, CONTENT.text('1_sources_2_location'),
                   CONTENT.text('1_sources_2_english')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        ARRIVAL,
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'marches:shelter', 'reward'), CONTENT.text('stages_1_location'),
        outcome_fixture='schuilplek bij de werf', profession='koerier',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model'),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
        ),
    ),
    PersonalLead(
        LEAD, CONTENT.text('stages_2_title'), 'A2–B1', PATH,
        (
            Source('praat mara veld over haar broer',
                   CONTENT.text('2_sources_1_text')),
            Source('praat rein over de reiziger',
                   CONTENT.text('stages_sources_2_text'),
                   DOCK, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        PORT_PERMISSION,
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'marches:lead', 'reward'), CONTENT.text('stages_2_location'),
        outcome_fixture='afspraak met mara', profession='koerier',
        choice_codes=('private', 'public'),
        alternatives=((CONTENT.answers('stages_2_alternatives_1_answers'),
                       PORT_PUBLIC),),
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            (CONTENT.text('2_writing_model_1'),
             CONTENT.text('stages_writing_model_2')),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2'))),
        ),
    ),
) + marches_coast.stages(CoastalChapter) + marches_inland.stages(PersonalLead) + marches_siege.stages(PersonalLead) + marches_adbar.stages(PersonalLead, AdbarHandoff) + marches_felbarr.stages(PersonalLead) + marches_council.stages(PersonalLead, CouncilChapter)

CAMPAIGN_KEYS = frozenset(stage.KEY for stage in STAGES)
PRIVATE_CHAPTER = next(stage for stage in STAGES if stage.KEY == marches_felbarr.CLOSURE)
COUNCIL_OPENING = marches_council.TRIAL
FELBARR_OFFER = marches_felbarr.TERMS


def local_scene(game):
    room = game.s['room']
    state = game.s['foundation']
    if room == RESIDENTS:
        if state.get(SHELTER, {}).get('complete'):
            return CONTENT.text('local_scene_return_5')
        return CONTENT.text('local_scene_return')
    if room == TERRACE and state.get(SHELTER, {}).get('complete'):
        return CONTENT.text('local_scene_return_2')
    if room == PATH and not state.get(marches_felbarr.CLOSURE, {}).get('complete') and state.get(LEAD, {}).get('complete'):
        return CONTENT.text('local_scene_return_3')
    if room == marches_coast.QUAY and public_scope(game):
        if marches_coast.WITNESS in game.s['acceptedQuests'] and not state.get(marches_coast.WITNESS, {}).get('complete'):
            return CONTENT.text('local_scene_return_6')
    if room == marches_coast.LUSKAN and state.get(marches_coast.TRACE, {}).get('complete'):
        return CONTENT.text('local_scene_return_4')
    regional = (marches_felbarr.local_scene(room, state) or marches_inland.local_scene(room, state)
                or marches_siege.local_scene(room, state)
                or marches_adbar.local_scene(room, state) or marches_south.local_scene(room, state))
    scenes = (regional, marches_council.local_scene(game), marches_aftercare.local_scene(game),
              marches_authority.local_scene(game), marches_ride.local_scene(game.s))
    return '\n'.join(text for text in scenes if text)
