"""Curated language-first job content for the Faerûn pilot.

Each distinct job verifies factual reading, not free-text grammar. This is
a release pilot, not a complete grammar proficiency assessment.
"""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

PROFESSIONS = {
    'koerier': {'label':CONTENT.text('professions_koerier_label'),'transfer':CONTENT.text('professions_koerier_transfer')},
    'handelaar': {'label':CONTENT.text('professions_handelaar_label'),'transfer':CONTENT.text('professions_handelaar_transfer')},
    'geleerde': {'label':CONTENT.text('professions_geleerde_label'),'transfer':CONTENT.text('professions_geleerde_transfer')},
}
RACES = {'mens':'mens', 'elf':'elf', 'dwerg':'dwerg', 'halfling':'halfling', 'gnoom':'gnoom'}
SPECIALISATIONS = {'ontdekkingsreiziger':'ontdekkingsreiziger', 'onderzoeker':'onderzoeker', 'onderhandelaar':'onderhandelaar', 'bemiddelaar':'bemiddelaar', 'ambachtsmens':'ambachtsmens'}
# Each authored task has its own reading passage, testable fact, feedback,
# transferable purpose, and a fixed reward (no arbitrary creative writing grading).
JOBS = {
 'koerier':[
  {'id':'k1','cefr':'A1','text':CONTENT.text('jobs_koerier_1_text'), 'answers':list(CONTENT.answers('jobs_koerier_1_answers')), 'hint':CONTENT.text('jobs_koerier_1_hint'), 'skill':CONTENT.text('jobs_koerier_1_skill')},
  {'id':'k2','cefr':'A2','text':CONTENT.text('jobs_koerier_2_text'), 'answers':list(CONTENT.answers('jobs_koerier_2_answers')), 'hint':CONTENT.text('jobs_koerier_2_hint'), 'skill':CONTENT.text('jobs_koerier_2_skill')},
  {'id':'k3','cefr':'A2','text':CONTENT.text('jobs_koerier_3_text'), 'answers':list(CONTENT.answers('jobs_koerier_3_answers')), 'hint':CONTENT.text('jobs_koerier_3_hint'), 'skill':CONTENT.text('jobs_koerier_3_skill')},
 ],
 'handelaar':[
  {'id':'h1','cefr':'A1','text':CONTENT.text('jobs_handelaar_1_text'), 'answers':list(CONTENT.answers('jobs_handelaar_1_answers')), 'hint':CONTENT.text('jobs_handelaar_1_hint'), 'skill':CONTENT.text('jobs_handelaar_1_skill')},
  {'id':'h2','cefr':'A2','text':CONTENT.text('jobs_handelaar_2_text'), 'answers':list(CONTENT.answers('jobs_handelaar_2_answers')), 'hint':CONTENT.text('jobs_handelaar_2_hint'), 'skill':CONTENT.text('jobs_handelaar_2_skill')},
  {'id':'h3','cefr':'B1','text':CONTENT.text('jobs_handelaar_3_text'), 'answers':list(CONTENT.answers('jobs_handelaar_3_answers')), 'hint':CONTENT.text('jobs_handelaar_3_hint'), 'skill':CONTENT.text('jobs_handelaar_3_skill')},
 ],
 'geleerde':[
  {'id':'g1','cefr':'A1','text':CONTENT.text('jobs_geleerde_1_text'), 'answers':list(CONTENT.answers('jobs_geleerde_1_answers')), 'hint':CONTENT.text('jobs_geleerde_1_hint'), 'skill':CONTENT.text('jobs_geleerde_1_skill')},
  {'id':'g2','cefr':'A2','text':CONTENT.text('jobs_geleerde_2_text'), 'answers':list(CONTENT.answers('jobs_geleerde_2_answers')), 'hint':CONTENT.text('jobs_geleerde_2_hint'), 'skill':CONTENT.text('jobs_geleerde_2_skill')},
  {'id':'g3','cefr':'B1','text':CONTENT.text('jobs_geleerde_3_text'), 'answers':list(CONTENT.answers('jobs_geleerde_3_answers')), 'hint':CONTENT.text('jobs_geleerde_3_hint'), 'skill':CONTENT.text('jobs_geleerde_3_skill')},
 ],
}
# The emergency courier pool of `werk nood` (TODO 43). Separate from the regular courier work (k1-k3); ids n1-n10.
NOOD_JOBS = [
  {'id':'n1','cefr':'A1','text':CONTENT.text('jobs_nood_1_text'), 'answers':list(CONTENT.answers('jobs_nood_1_answers')), 'hint':CONTENT.text('jobs_nood_1_hint'), 'skill':CONTENT.text('jobs_nood_1_skill')},
  {'id':'n2','cefr':'A2','text':CONTENT.text('jobs_nood_2_text'), 'answers':list(CONTENT.answers('jobs_nood_2_answers')), 'hint':CONTENT.text('jobs_nood_2_hint'), 'skill':CONTENT.text('jobs_nood_2_skill')},
  {'id':'n3','cefr':'A2','text':CONTENT.text('jobs_nood_3_text'), 'answers':list(CONTENT.answers('jobs_nood_3_answers')), 'hint':CONTENT.text('jobs_nood_3_hint'), 'skill':CONTENT.text('jobs_nood_3_skill')},
  {'id':'n4','cefr':'A2','text':CONTENT.text('jobs_nood_4_text'), 'answers':list(CONTENT.answers('jobs_nood_4_answers')), 'hint':CONTENT.text('jobs_nood_4_hint'), 'skill':CONTENT.text('jobs_nood_4_skill')},
  {'id':'n5','cefr':'A2','text':CONTENT.text('jobs_nood_5_text'), 'answers':list(CONTENT.answers('jobs_nood_5_answers')), 'hint':CONTENT.text('jobs_nood_5_hint'), 'skill':CONTENT.text('jobs_nood_5_skill')},
  {'id':'n6','cefr':'A2','text':CONTENT.text('jobs_nood_6_text'), 'answers':list(CONTENT.answers('jobs_nood_6_answers')), 'hint':CONTENT.text('jobs_nood_6_hint'), 'skill':CONTENT.text('jobs_nood_6_skill')},
  {'id':'n7','cefr':'A2','text':CONTENT.text('jobs_nood_7_text'), 'answers':list(CONTENT.answers('jobs_nood_7_answers')), 'hint':CONTENT.text('jobs_nood_7_hint'), 'skill':CONTENT.text('jobs_nood_7_skill')},
  {'id':'n8','cefr':'B1','text':CONTENT.text('jobs_nood_8_text'), 'answers':list(CONTENT.answers('jobs_nood_8_answers')), 'hint':CONTENT.text('jobs_nood_8_hint'), 'skill':CONTENT.text('jobs_nood_8_skill')},
  {'id':'n9','cefr':'A2','text':CONTENT.text('jobs_nood_9_text'), 'answers':list(CONTENT.answers('jobs_nood_9_answers')), 'hint':CONTENT.text('jobs_nood_9_hint'), 'skill':CONTENT.text('jobs_nood_9_skill')},
  {'id':'n10','cefr':'A2','text':CONTENT.text('jobs_nood_10_text'), 'answers':list(CONTENT.answers('jobs_nood_10_answers')), 'hint':CONTENT.text('jobs_nood_10_hint'), 'skill':CONTENT.text('jobs_nood_10_skill')},
]
# Author records satisfy the seven evidence checks; genuine NLP assessment is not claimed.
for category,jobs in (*JOBS.items(), ('koerier', NOOD_JOBS)):
 for job in jobs:
  job.update(profession=category, story_goal=CONTENT.text('story_goal'),
      language_objectives=[job['skill']], transfer_scenario=PROFESSIONS[category]['transfer'],
      input_evidence=[job['text']], player_language_action=CONTENT.text('player_language_action'),
      validation_contract=CONTENT.text('validation_contract'),
      feedback_and_retry=job['hint'], narrative_consequence=CONTENT.text('narrative_consequence'),
      dependencies_and_routes=['fd_wd_guild','fd_nw_guild'],review_and_tests=CONTENT.text('review_and_tests'),
      educational_checks=[CONTENT.text('educational_checks_1'),CONTENT.text('educational_checks_2'),CONTENT.text('educational_checks_3'),CONTENT.text('educational_checks_4'),CONTENT.text('educational_checks_5'),CONTENT.text('educational_checks_6'),CONTENT.text('educational_checks_7')])

# These workboard orders are separate from the three core shifts in each trade.
GUILD_BOARD = {
    'koerier': [
        {
            'id': 'k4', 'rank': 3, 'cefr': 'A2', 'title': CONTENT.text('guild_board_koerier_1_title'),
            'text': CONTENT.text('guild_board_koerier_1_text'),
            'answers': list(CONTENT.answers('guild_board_koerier_1_answers')),
            'hint': CONTENT.text('guild_board_koerier_1_hint'),
            'skill': CONTENT.text('guild_board_koerier_1_skill'),
            'transfer': CONTENT.text('guild_board_koerier_1_transfer'),
        },
        {
            'id': 'k5', 'rank': 8, 'cefr': 'B1', 'title': CONTENT.text('guild_board_koerier_2_title'),
            'text': CONTENT.text('guild_board_koerier_2_text'),
            'answers': list(CONTENT.answers('guild_board_koerier_2_answers')),
            'hint': CONTENT.text('guild_board_koerier_2_hint'),
            'skill': CONTENT.text('guild_board_koerier_2_skill'),
            'transfer': CONTENT.text('guild_board_koerier_2_transfer'),
        },
    ],
    'handelaar': [
        {
            'id': 'h4', 'rank': 3, 'cefr': 'A2', 'title': CONTENT.text('guild_board_handelaar_1_title'),
            'text': CONTENT.text('guild_board_handelaar_1_text'),
            'answers': list(CONTENT.answers('guild_board_handelaar_1_answers')),
            'hint': CONTENT.text('guild_board_handelaar_1_hint'),
            'skill': CONTENT.text('guild_board_handelaar_1_skill'),
            'transfer': CONTENT.text('guild_board_handelaar_1_transfer'),
        },
        {
            'id': 'h5', 'rank': 8, 'cefr': 'B1', 'title': CONTENT.text('guild_board_handelaar_2_title'),
            'text': CONTENT.text('guild_board_handelaar_2_text'),
            'answers': list(CONTENT.answers('guild_board_handelaar_2_answers')),
            'hint': CONTENT.text('guild_board_handelaar_2_hint'),
            'skill': CONTENT.text('guild_board_handelaar_2_skill'),
            'transfer': CONTENT.text('guild_board_handelaar_2_transfer'),
        },
    ],
    'geleerde': [
        {
            'id': 'g4', 'rank': 3, 'cefr': 'A2', 'title': CONTENT.text('guild_board_geleerde_1_title'),
            'text': CONTENT.text('guild_board_geleerde_1_text'),
            'answers': list(CONTENT.answers('guild_board_geleerde_1_answers')),
            'hint': CONTENT.text('guild_board_geleerde_1_hint'),
            'skill': CONTENT.text('guild_board_geleerde_1_skill'),
            'transfer': CONTENT.text('guild_board_geleerde_1_transfer'),
        },
        {
            'id': 'g5', 'rank': 8, 'cefr': 'B1', 'title': CONTENT.text('guild_board_geleerde_2_title'),
            'text': CONTENT.text('guild_board_geleerde_2_text'),
            'answers': list(CONTENT.answers('guild_board_geleerde_2_answers')),
            'hint': CONTENT.text('guild_board_geleerde_2_hint'),
            'skill': CONTENT.text('guild_board_geleerde_2_skill'),
            'transfer': CONTENT.text('guild_board_geleerde_2_transfer'),
        },
    ],
}

# Each job has an answer echo list in this file's `echoes` group, `echo_<text key prefix>` (spec 02, 10.1 B3). The keys are
# literal so the validator can check them; they are optional until the writer has added them (PENDING_KEYS).
ECHOES = {
    'k1': lambda: CONTENT.variants('echo_jobs_koerier_1'),
    'k2': lambda: CONTENT.variants('echo_jobs_koerier_2'),
    'k3': lambda: CONTENT.variants('echo_jobs_koerier_3'),
    'n1': lambda: CONTENT.variants('echo_jobs_nood_1'),
    'n2': lambda: CONTENT.variants('echo_jobs_nood_2'),
    'n3': lambda: CONTENT.variants('echo_jobs_nood_3'),
    'n4': lambda: CONTENT.variants('echo_jobs_nood_4'),
    'n5': lambda: CONTENT.variants('echo_jobs_nood_5'),
    'n6': lambda: CONTENT.variants('echo_jobs_nood_6'),
    'n7': lambda: CONTENT.variants('echo_jobs_nood_7'),
    'n8': lambda: CONTENT.variants('echo_jobs_nood_8'),
    'n9': lambda: CONTENT.variants('echo_jobs_nood_9'),
    'n10': lambda: CONTENT.variants('echo_jobs_nood_10'),
    'h1': lambda: CONTENT.variants('echo_jobs_handelaar_1'),
    'h2': lambda: CONTENT.variants('echo_jobs_handelaar_2'),
    'h3': lambda: CONTENT.variants('echo_jobs_handelaar_3'),
    'g1': lambda: CONTENT.variants('echo_jobs_geleerde_1'),
    'g2': lambda: CONTENT.variants('echo_jobs_geleerde_2'),
    'g3': lambda: CONTENT.variants('echo_jobs_geleerde_3'),
    'k4': lambda: CONTENT.variants('echo_guild_board_koerier_1'),
    'k5': lambda: CONTENT.variants('echo_guild_board_koerier_2'),
    'h4': lambda: CONTENT.variants('echo_guild_board_handelaar_1'),
    'h5': lambda: CONTENT.variants('echo_guild_board_handelaar_2'),
    'g4': lambda: CONTENT.variants('echo_guild_board_geleerde_1'),
    'g5': lambda: CONTENT.variants('echo_guild_board_geleerde_2'),
}


def echo_variants(job):
    """The answer echo variants of one job, or () while the content has none."""
    try:
        return ECHOES[job['id']]()
    except KeyError:
        return ()
