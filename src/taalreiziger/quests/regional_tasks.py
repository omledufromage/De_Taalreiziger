"""Small authored regional quests: deterministic factual comprehension with narrative handoff.

Never grade free-form Dutch grammar; wrong choices retain the source and support retry.
"""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount
from taalreiziger.engine import purse

CONTENT = load_content(__name__)

TASKS = {
    'afhaalbericht': {
        'id':'daggerford_changed_collection','title':CONTENT.text('tasks_afhaalbericht_title'),'level':'A2',
        'start':'fd_df_notice','submit':'fd_df_guild','reward':economy_amount('quests', 'regional_tasks.afhaalbericht.reward', 'reward'),
        'source':(CONTENT.text('tasks_afhaalbericht_source')),
        'questions':[
            (CONTENT.text('tasks_afhaalbericht_questions_1'),set(CONTENT.answers('accepted_choices_1')),CONTENT.text('afhaalbericht_questions_1_3')),
            (CONTENT.text('afhaalbericht_questions_2_1'),set(CONTENT.answers('accepted_choices_2')),CONTENT.text('afhaalbericht_questions_2_3')),
            (CONTENT.text('afhaalbericht_questions_3_1'),set(CONTENT.answers('accepted_choices_3')),CONTENT.text('tasks_afhaalbericht_questions_3')),
            (CONTENT.text('afhaalbericht_questions_4_1'),set(CONTENT.answers('accepted_choices_4')),CONTENT.text('afhaalbericht_questions_4_3')),
        ],
        'result':CONTENT.feedback('tasks_afhaalbericht_result'),
        'destination_npc':CONTENT.text('tasks_afhaalbericht_destination_npc'),
    },
    'vrachtbrief': {
        'id':'luskan_freight_comparison','title':CONTENT.text('tasks_vrachtbrief_title'),'level':'B1',
        'start':'fd_ls_manifest','submit':'fd_ls_guild','reward':economy_amount('quests', 'regional_tasks.vrachtbrief.reward', 'reward'),
        'source':(CONTENT.text('tasks_vrachtbrief_source')),
        'questions':[
            (CONTENT.text('tasks_vrachtbrief_questions_1'),set(CONTENT.answers('accepted_choices_5')),CONTENT.text('vrachtbrief_questions_1_3')),
            (CONTENT.text('vrachtbrief_questions_2_1'),set(CONTENT.answers('accepted_choices_6')),CONTENT.text('vrachtbrief_questions_2_3')),
            (CONTENT.text('vrachtbrief_questions_3_1'),set(CONTENT.answers('accepted_choices_7')),CONTENT.text('tasks_vrachtbrief_questions_3')),
            (CONTENT.text('vrachtbrief_questions_4_1'),set(CONTENT.answers('accepted_choices_8')),CONTENT.text('vrachtbrief_questions_4_3')),
        ],
        'result':CONTENT.feedback('tasks_vrachtbrief_result'),
        'destination_npc':CONTENT.text('tasks_vrachtbrief_destination_npc'),
    }
}

def initialize(f):
    states=f.setdefault('regional_tasks',{})
    if not isinstance(states,dict): states={};f['regional_tasks']=states
    return states

def handle(g,raw):
    command=raw.split(' ',1)[0];task=TASKS.get(command)
    if not task:return False
    f=g.s['foundation'];states=initialize(f)
    state=states.setdefault(command,{'stage':0,'attempts':0,'complete':False})
    at=g.s['room'];rest=raw[len(command):].strip()
    if rest in {'','lees','herlees'}:
        if at not in {task['start'],task['submit']}:
            print(CONTENT.text('handle_print_3'));return True
        print(CONTENT.text('handle_print_25_message', value=task['title'], value_2=task['level'], value_3=task['source']))
        if state['complete']:print(CONTENT.text('handle_print_4'));return True
        if state['stage']:print(CONTENT.text('handle_print_14_message', value=task['questions'][min(len(task['questions']) - 1, state['stage'] - 1)][0]))
        else:print(CONTENT.text('handle_print_5'))
        return True
    if rest=='start':
        if at!=task['start']:print(CONTENT.text('handle_print_6'));return True
        if state['complete']:print(CONTENT.text('handle_print_7'));return True
        if not state['stage']:state['stage']=1;g.save()
        print(CONTENT.text('handle_print_26_message', value=task['title'], value_2=task['level'], value_3=task['source']))
        print(CONTENT.text('handle_print_21_message', str=str(state['stage']), value=task['questions'][state['stage'] - 1][0]));print(CONTENT.text('handle_print_2'))
        return True
    if rest.startswith('antwoord '):
        if at!=task['start'] or state['complete'] or not 1<=state['stage']<=len(task['questions']):
            print(CONTENT.text('handle_print_8'));return True
        answer=rest[8:].strip().lower().strip('.,!? ')
        question,accepted,hint=task['questions'][state['stage']-1]
        state['attempts']+=1
        if answer not in accepted:
            g.save();print(CONTENT.text('handle_print_22_message', hint=hint));return True
        state['stage']+=1;g.save()
        if state['stage']<=len(task['questions']):
            print(CONTENT.text('handle_print_18_message', value=task['questions'][state['stage'] - 1][0]));return True
        print(CONTENT.text('handle_print_19_message', value=task['destination_npc']));return True
    if rest=='inleveren':
        if at!=task['submit']:
            print(CONTENT.text('handle_print_23_message', value=task['destination_npc']));return True
        if state['complete']:
            print(CONTENT.text('handle_print_10'));return True
        if state['stage']<=len(task['questions']):
            print(CONTENT.text('handle_print_11'));return True
        state['complete']=True;purse.receive(f, task['reward'])
        f['learning_evidence'].append({'task':task['id'],'skill':CONTENT.text('handle_skill'),
            'result':CONTENT.feedback('handle_result'),'attempts':state['attempts'],
            'assessment_limits':CONTENT.text('handle_assessment_limits')})
        g.save();print(CONTENT.text('handle_print_24_message', value=task['result'], str=str(task['reward'])));return True
    print(CONTENT.text('handle_print'));return True
