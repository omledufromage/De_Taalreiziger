"""Career assignments, craftwork and commissions at established guild sites."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from dataclasses import dataclass

from taalreiziger.records import objects

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.engine.careers import BONUS_XP, CHOICE_XP
from taalreiziger.engine.echo import capitalize_first
from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice


@dataclass(frozen=True)
class GuildStage(Stage):
    rank: int = CHOICE_XP
    commission: bool = False
    craft: str = ''
    objective: str = ''
    transfer: str = ''

    def perform(self, game, action):
        if self.craft and not self.state(game.s).get('complete'):
            if action.startswith('antwoord '):
                print(CONTENT.text('perform_print'))
                return True
            if action.startswith('maak '):
                action = 'antwoord ' + action.removeprefix('maak ')
        return super().perform(game, action)


@dataclass(frozen=True)
class GuildTrack:
    CITY: str
    TITLE: str
    STAGES: tuple[GuildStage, ...]


TRACKS = {
    'koerier': GuildTrack(CONTENT.text('tracks_koerier'), CONTENT.text('tracks_koerier_2'), (
        GuildStage(
            'guild_courier:receipt', CONTENT.text('tracks_koerier_1_title'), 'B1', 'fd_wd_guild',
            (Source('onderzoek de bezorgvoorwaarden', CONTENT.text('koerier_sources_1_text')),
             Source('onderzoek de twee koeriersaanbiedingen', CONTENT.text('1_sources_2_text'),
                    'fd_wd_watch_desk', CONTENT.text('1_sources_2_location'))),
            CONTENT.text('tracks_koerier_1_goal'),
            CONTENT.text('tracks_koerier_1_prompt'),
            CONTENT.answers('tracks_koerier_1_answers'),
            CONTENT.feedback('tracks_koerier_1_feedback'),
            CONTENT.feedback('tracks_koerier_1_result'),
            CONTENT.text('tracks_koerier_1_followup'),
            economy_amount('quests', 'guild_courier:receipt', 'reward'), CONTENT.text('tracks_koerier_1_location'), outcome_fixture='bevestigde koeriersafspraak', profession='koerier',
            objective=CONTENT.text('tracks_koerier_1_objective'),
            transfer=CONTENT.text('tracks_koerier_1_transfer'),
            writing=WritingPractice(
                CONTENT.text('koerier_1_writing_prompt'),
                CONTENT.text('koerier_1_writing_checklist'),
                CONTENT.text('koerier_1_writing_model'),
                ((CONTENT.text('koerier_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2'))),
            ),
        ),
        GuildStage(
            'guild_courier:case', CONTENT.text('tracks_koerier_2_title'), 'B1', 'fd_ll_guild',
            (Source('onderzoek de maakbon voor de koker',
                    CONTENT.text('2_sources_1_text')),
             Source('onderzoek de proefstrook van bram',
                    CONTENT.text('koerier_sources_2_text'),
                    'fd_ll_hire_stable', CONTENT.text('koerier_sources_2_location'))),
            CONTENT.text('tracks_koerier_2_goal'),
            CONTENT.text('tracks_koerier_2_prompt'),
            CONTENT.answers('tracks_koerier_2_answers'),
            CONTENT.feedback('tracks_koerier_2_feedback'),
            CONTENT.feedback('tracks_koerier_2_result'),
            CONTENT.text('tracks_koerier_2_followup'),
            economy_amount('quests', 'guild_courier:case', 'reward'), CONTENT.text('tracks_koerier_2_location'), outcome_fixture='droge proefzending', profession='koerier',
            rank=BONUS_XP, craft=objects.item('waxed_tube')['nl'],
            objective=CONTENT.text('tracks_koerier_2_objective'),
            transfer=CONTENT.text('tracks_koerier_2_transfer'),
        ),
        GuildStage(
            'guild_courier:relay', CONTENT.text('tracks_koerier_3_title'), 'B2', 'fd_nw_guild',
            (Source('onderzoek de voorwaarden van fien',
                    CONTENT.text('3_sources_1_text')),
             Source('praat bart over de wissel voor fien',
                    CONTENT.text('3_sources_2_text'),
                    'fd_ll_guild', CONTENT.text('3_sources_2_location'))),
            CONTENT.text('tracks_koerier_3_goal'),
            CONTENT.text('tracks_koerier_3_prompt'),
            CONTENT.answers('tracks_koerier_3_answers'),
            CONTENT.feedback('tracks_koerier_3_feedback'),
            CONTENT.feedback('tracks_koerier_3_result'),
            CONTENT.text('tracks_koerier_3_followup'),
            economy_amount('quests', 'guild_courier:relay', 'reward'), CONTENT.text('tracks_koerier_3_location'), outcome_fixture='estafetteblad', profession='koerier',
            rank=BONUS_XP, commission=True,
            objective=CONTENT.text('tracks_koerier_3_objective'),
            transfer=CONTENT.text('tracks_koerier_3_transfer'),
            writing=WritingPractice(
                CONTENT.text('koerier_3_writing_prompt'),
                CONTENT.text('koerier_3_writing_checklist'),
                CONTENT.text('koerier_3_writing_model'),
                ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('3_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
            ),
        ),
    )),
    'handelaar': GuildTrack(CONTENT.text('tracks_handelaar'), CONTENT.text('tracks_handelaar_2'), (
        GuildStage(
            'guild_merchant:quote', CONTENT.text('tracks_handelaar_1_title'), 'B1', 'fd_wd_market',
            (Source('onderzoek de bestelling voor doek', CONTENT.text('handelaar_sources_1_text')),
             Source('onderzoek de offertes voor doek', CONTENT.text('1_sources_2_text_2'),
                    'fd_wd_guild', CONTENT.text('1_sources_2_location_2'))),
            CONTENT.text('tracks_handelaar_1_goal'),
            CONTENT.text('tracks_handelaar_1_prompt'),
            CONTENT.answers('tracks_handelaar_1_answers'),
            CONTENT.feedback('tracks_handelaar_1_feedback'),
            CONTENT.feedback('tracks_handelaar_1_result'),
            CONTENT.text('tracks_handelaar_1_followup'),
            economy_amount('quests', 'guild_merchant:quote', 'reward'), CONTENT.text('tracks_handelaar_1_location'), outcome_fixture='goedgekeurde doekofferte', profession='handelaar',
            objective=CONTENT.text('tracks_handelaar_1_objective'),
            transfer=CONTENT.text('tracks_handelaar_1_transfer'),
        ),
        GuildStage(
            'guild_merchant:kit', CONTENT.text('tracks_handelaar_2_title'), 'B1', 'fd_bg_r05',
            (Source('onderzoek de pakbon voor reizigers', CONTENT.text('2_sources_1_text_2')),
             Source('onderzoek de magazijnkaart voor proviand', CONTENT.text('handelaar_sources_2_text'),
                    'fd_bg_r04', CONTENT.text('handelaar_sources_2_location'))),
            CONTENT.text('tracks_handelaar_2_goal'),
            CONTENT.text('tracks_handelaar_2_prompt'),
            CONTENT.answers('tracks_handelaar_2_answers'),
            CONTENT.feedback('tracks_handelaar_2_feedback'),
            CONTENT.feedback('tracks_handelaar_2_result'),
            CONTENT.text('tracks_handelaar_2_followup'),
            economy_amount('quests', 'guild_merchant:kit', 'reward'), CONTENT.text('tracks_handelaar_2_location'), outcome_fixture='afgetekende paklijst', profession='handelaar',
            rank=BONUS_XP, craft=objects.item('packing_sample')['nl'],
            objective=CONTENT.text('tracks_handelaar_2_objective'),
            transfer=CONTENT.text('tracks_handelaar_2_transfer'),
        ),
        GuildStage(
            'guild_merchant:caravan', CONTENT.text('tracks_handelaar_3_title'), 'B2', 'fd_ev_r01',
            (Source('onderzoek de voorraadbon van ria', CONTENT.text('3_sources_1_text_2')),
             Source('onderzoek de wagenlijst van sander', CONTENT.text('3_sources_2_text_2'),
                    'fd_ev_r02', CONTENT.text('3_sources_2_location_2'))),
            CONTENT.text('tracks_handelaar_3_goal'),
            CONTENT.text('tracks_handelaar_3_prompt'),
            CONTENT.answers('tracks_handelaar_3_answers'),
            CONTENT.feedback('tracks_handelaar_3_feedback'),
            CONTENT.feedback('tracks_handelaar_3_result'),
            CONTENT.text('tracks_handelaar_3_followup'),
            economy_amount('quests', 'guild_merchant:caravan', 'reward'), CONTENT.text('tracks_handelaar_3_location'), outcome_fixture='wagenblad', profession='handelaar',
            rank=BONUS_XP, commission=True,
            objective=CONTENT.text('tracks_handelaar_3_objective'),
            transfer=CONTENT.text('tracks_handelaar_3_transfer'),
            writing=WritingPractice(
                CONTENT.text('handelaar_3_writing_prompt'),
                CONTENT.text('handelaar_3_writing_checklist'),
                CONTENT.text('handelaar_3_writing_model'),
                ((CONTENT.text('3_writing_vocabulary_1_2'), CONTENT.text('writing_vocabulary_1_2_3')), (CONTENT.text('writing_vocabulary_2_1_3'), CONTENT.text('3_writing_vocabulary_2_2')), (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2'))),
            ),
        ),
    )),
    'geleerde': GuildTrack(CONTENT.text('tracks_geleerde'), CONTENT.text('tracks_geleerde_2'), (
        GuildStage(
            'guild_scholar:request', CONTENT.text('tracks_geleerde_1_title'), 'B1', 'fd_sm_r12',
            (Source('onderzoek de vraag van de schoolgroep', CONTENT.text('geleerde_sources_1_text')),
             Source('onderzoek het bronnenoverzicht voor de school', CONTENT.text('1_sources_2_text_3'),
                    'fd_sm_r05', CONTENT.text('1_sources_2_location_3'))),
            CONTENT.text('tracks_geleerde_1_goal'),
            CONTENT.text('tracks_geleerde_1_prompt'),
            CONTENT.answers('tracks_geleerde_1_answers'),
            CONTENT.feedback('tracks_geleerde_1_feedback'),
            CONTENT.feedback('tracks_geleerde_1_result'),
            CONTENT.text('tracks_geleerde_1_followup'),
            economy_amount('quests', 'guild_scholar:request', 'reward'), CONTENT.text('tracks_geleerde_1_location'), outcome_fixture='bronkeuze voor de school', profession='geleerde',
            objective=CONTENT.text('tracks_geleerde_1_objective'),
            transfer=CONTENT.text('tracks_geleerde_1_transfer'),
        ),
        GuildStage(
            'guild_scholar:copy', CONTENT.text('tracks_geleerde_2_title'), 'B2', 'fd_fe_workbench',
            (Source('onderzoek de beschadigde afdruk',
                    CONTENT.text('2_sources_1_text_3')),
             Source('onderzoek het kopieerprotocol van rim',
                    CONTENT.text('geleerde_sources_2_text'),
                    'fd_fe_notice', CONTENT.text('geleerde_sources_2_location'))),
            CONTENT.text('tracks_geleerde_2_goal'),
            CONTENT.text('tracks_geleerde_2_prompt'),
            CONTENT.answers('tracks_geleerde_2_answers'),
            CONTENT.feedback('tracks_geleerde_2_feedback'),
            CONTENT.feedback('tracks_geleerde_2_result'),
            CONTENT.text('tracks_geleerde_2_followup'),
            economy_amount('quests', 'guild_scholar:copy', 'reward'), CONTENT.text('tracks_geleerde_2_location'), outcome_fixture='kopie met open plek', profession='geleerde',
            rank=BONUS_XP, craft=objects.item('annotated_rubbing')['nl'],
            objective=CONTENT.text('tracks_geleerde_2_objective'),
            transfer=CONTENT.text('tracks_geleerde_2_transfer'),
        ),
        GuildStage(
            'guild_scholar:exhibit', CONTENT.text('tracks_geleerde_3_title'), 'B2', 'fd_fe_archive',
            (Source('onderzoek de instructie voor de vitrine', CONTENT.text('3_sources_1_text_3')),
             Source('onderzoek de bezoekersvragen voor de vitrine', CONTENT.text('3_sources_2_text_3'),
                    'fd_fe_workbench', CONTENT.text('3_sources_2_location_3'))),
            CONTENT.text('tracks_geleerde_3_goal'),
            CONTENT.text('tracks_geleerde_3_prompt'),
            CONTENT.answers('tracks_geleerde_3_answers'),
            CONTENT.feedback('tracks_geleerde_3_feedback'),
            CONTENT.feedback('tracks_geleerde_3_result'),
            CONTENT.text('tracks_geleerde_3_followup'),
            economy_amount('quests', 'guild_scholar:exhibit', 'reward'), CONTENT.text('tracks_geleerde_3_location'), outcome_fixture='bijschrift bij de vitrine', profession='geleerde',
            rank=BONUS_XP, commission=True,
            objective=CONTENT.text('tracks_geleerde_3_objective'),
            transfer=CONTENT.text('tracks_geleerde_3_transfer'),
            writing=WritingPractice(
                CONTENT.text('geleerde_3_writing_prompt'),
                CONTENT.text('geleerde_3_writing_checklist'),
                CONTENT.text('geleerde_3_writing_model'),
                ((CONTENT.text('3_writing_vocabulary_1_3'), CONTENT.text('writing_vocabulary_1_2_4')), (CONTENT.text('writing_vocabulary_2_1_4'), CONTENT.text('3_writing_vocabulary_2_3')), (CONTENT.text('writing_vocabulary_3_1_3'), CONTENT.text('writing_vocabulary_3_2_3'))),
            ),
        ),
    )),
}

ARCS = tuple(TRACKS.values())
TASKS = {stage.KEY: stage for track in ARCS for stage in track.STAGES}


def restriction(save, key):
    stage = TASKS.get(key)
    if stage is None or save['foundation'].get(key, {}).get('complete'):
        return ''
    foundation = save['foundation']
    role = stage.profession
    if foundation.get('profession') != role or role not in foundation['career']['qualified']:
        return CONTENT.text('restriction_return', role=role)
    points = foundation['profession_xp'].get(role, 0)
    if points < stage.rank:
        title = 'vakkracht' if stage.rank == BONUS_XP else 'medewerker'
        return CONTENT.text('restriction_return_2', title=title, points=points, rank=stage.rank)
    if stage.commission:
        from taalreiziger.engine.journey_progress import recognized
        if not recognized(save, role):
            return CONTENT.text('restriction_return_3')
    return ''


def make(game, ingredients, lookup):
    from taalreiziger.quests import quest_system

    save = game.s
    projects = [stage for stage in TASKS.values()
                if stage.craft and stage.START == save['room']
                and stage.KEY in save['acceptedQuests']
                and not quest_system.done(save, stage.KEY)]
    if not projects:
        print(CONTENT.text('make_print'))
        return True
    stage = next((project for project in projects if project.KEY == save.get('trackedQuest')), None)
    if stage is None:
        if len(projects) > 1:
            print(CONTENT.text('make_print_2'))
            for project in projects:
                print(CONTENT.text('make_print_3_message', TITLE=project.TITLE))
            return True
        stage = projects[0]
    action = 'maak ' + ingredients if ingredients else 'lees'
    return quest_system.dispatch(game, stage.KEY, action, lookup)


def crafts(save):
    return [stage.craft for stage in TASKS.values()
            if stage.craft and save['foundation'].get(stage.KEY, {}).get('complete')]


def inspect(game, command):
    verb, _, subject = command.partition(' ')
    if verb in {'onderzoek', 'bekijk'} and strip_article(subject) in {
        strip_article(craft) for craft in crafts(game.s)
    }:
        stage = next(stage for stage in TASKS.values() if stage.craft and strip_article(stage.craft) == strip_article(subject))
        print(CONTENT.text('inspect_print_2_message', craft=capitalize_first(stage.craft), result=stage.result))
        print(CONTENT.text('inspect_print'))
        return True
    return False


def show(game, action, lookup):
    from taalreiziger.quests import quest_system

    role = game.s['foundation']['profession']
    track = TRACKS[role]
    if action == 'vakwerk route':
        quest_system.show_quest_route(game, lookup, track.TITLE)
        return True
    points = game.s['foundation']['profession_xp'].get(role, 0)
    print(CONTENT.text('show_print', TITLE=track.TITLE, points=points, role=role))
    for stage in track.STAGES:
        reason = restriction(game.s, stage.KEY)
        predecessor = quest_system.missing_prerequisite(game.s, stage.KEY)
        if quest_system.done(game.s, stage.KEY):
            status = 'afgerond'
        elif reason:
            status = reason
        elif predecessor:
            status = CONTENT.text('prerequisite_prefix') + quest_system.title(predecessor, lookup) + ' af.'
        else:
            status = 'beschikbaar'
        print(CONTENT.text('show_print_2', TITLE=stage.TITLE, status=status))
    print(CONTENT.text('show_print_3'))
    return True
