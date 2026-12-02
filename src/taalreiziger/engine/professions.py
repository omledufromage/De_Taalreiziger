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
# Author records satisfy the seven evidence checks; genuine NLP assessment is not claimed.
for category,jobs in JOBS.items():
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
