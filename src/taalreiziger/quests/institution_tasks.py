"""Authored, evidence-limited Dutch learning tasks for educational institutions.

Tasks grade explicitly specified facts only; no grammatical fluency claims.
"""
from __future__ import annotations

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount
from taalreiziger.engine import purse

CONTENT = load_content(__name__)

TASKS = {
 'schoolbericht': {
  'id': 'school_notice_absence',
  'title': CONTENT.text('tasks_schoolbericht_title'), 'level': 'B1',
  'start': 'fd_wd_school_notice', 'submit': 'fd_wd_school_desk',
  'reward': economy_amount('quests', 'institution_tasks.schoolbericht.reward', 'reward'),
  'source': (
   CONTENT.text('tasks_schoolbericht_source')),
  'questions': [
   (CONTENT.text('tasks_schoolbericht_questions_1'), set(CONTENT.answers('accepted_choices_1')),
    CONTENT.text('schoolbericht_questions_1_3')),
   (CONTENT.text('schoolbericht_questions_2_1'),
    set(CONTENT.answers('accepted_choices_2')),
    CONTENT.text('schoolbericht_questions_2_3')),
   (CONTENT.text('schoolbericht_questions_3_1'),
    set(CONTENT.answers('accepted_choices_3')), CONTENT.text('tasks_schoolbericht_questions_3')),
  ],
  'choices': (
   (CONTENT.answers('accepted_choices_4'), CONTENT.answers('correct_indices')[0],
    set(CONTENT.answers('accepted_choices_5'))),
   (CONTENT.answers('accepted_choices_6'), CONTENT.answers('correct_indices')[1],
    set(CONTENT.answers('accepted_choices_7'))),
   (CONTENT.answers('accepted_choices_8'), CONTENT.answers('correct_indices')[2], set(CONTENT.answers('accepted_choices_9'))),
  ),
  'writing': {
   'level': 'A2',
   'prompt': (
    CONTENT.text('tasks_schoolbericht_writing_prompt')
   ),
   'model': (
    CONTENT.text('tasks_schoolbericht_writing_model')
   ),
   'checklist': (
    CONTENT.text('tasks_schoolbericht_writing_checklist')
   ),
  },
  'report': CONTENT.text('tasks_schoolbericht_report')
 },
 'catalogus': {
  'id': 'library_catalogue_choice',
  'title': CONTENT.text('tasks_catalogus_title'), 'level': 'A2',
  'start': 'fd_wd_catalogue', 'submit': 'fd_wd_library',
  'reward': economy_amount('quests', 'institution_tasks.catalogus.reward', 'reward'),
  'source': (
   CONTENT.text('tasks_catalogus_source')),
  'questions': [
   (CONTENT.text('tasks_catalogus_questions_1'), set(CONTENT.answers('accepted_choices_10')),
    CONTENT.text('catalogus_questions_1_3')),
   (CONTENT.text('catalogus_questions_2_1'), set(CONTENT.answers('accepted_choices_11')),
    CONTENT.text('catalogus_questions_2_3')),
   (CONTENT.text('catalogus_questions_3_1'),
    set(CONTENT.answers('accepted_choices_12')),
    CONTENT.text('tasks_catalogus_questions_3')),
  ],
  'report': CONTENT.text('tasks_catalogus_report')
 },
}

def initialize(f):
    tasks=f.setdefault('institution_tasks',{})
    if not isinstance(tasks,dict):
        tasks={};f['institution_tasks']=tasks
    return tasks

def ready_for_submission(task, keyword):
    desk = CONTENT.text('ready_for_submission_desk') if keyword == 'schoolbericht' else CONTENT.text('ready_for_submission_desk_2')
    print(CONTENT.text('ready_for_submission_print', desk=desk))
    if 'writing' in task:
        print(CONTENT.text('ready_for_submission_print_2'))


def show_choices(task, stage):
    print(task['questions'][stage - 1][0])
    options, _, _ = task['choices'][stage - 1]
    for number, option in enumerate(options, 1):
        print(CONTENT.text('show_choices_print', number=number, option=option))
    print(CONTENT.text('show_choices_print_2'))


def writing_practice(game, task, state, action):
    if game.s['room'] != task['submit']:
        print(CONTENT.text('writing_practice_print_2'))
        return
    if state['stage'] <= len(task['questions']) and not state['complete']:
        print(CONTENT.text('writing_practice_print_3'))
        return

    writing = task['writing']
    print(CONTENT.text('writing_practice_print', value=writing['level'], value_2=writing['prompt']))
    if action == 'schrijf':
        try:
            draft = input(CONTENT.text('writing_practice_draft_input')).strip()
        except EOFError:
            return
        if not draft:
            return
        state['writing_attempts'] = state.get('writing_attempts', 0) + 1
        game.save()
        print(CONTENT.text('writing_practice_print_4'))

    print(CONTENT.text('writing_practice_print_5_message', value=writing['model']))
    print(CONTENT.text('writing_practice_print_6_message', value=writing['checklist']))


def handle(g,raw):
    words=raw.split(' ',2)
    task=TASKS.get(words[0])
    if not task:return False
    cmd=words[0]; rest=raw[len(cmd):].strip();f=g.s['foundation'];states=initialize(f)
    state=states.setdefault(cmd,{'stage':0,'attempts':0,'complete':False})
    if not isinstance(state,dict):
        states[cmd]={'stage':0,'attempts':0,'complete':False};state=states[cmd]
    at=g.s['room']
    if rest in {'schrijf', 'voorbeeld'} and 'writing' in task:
        writing_practice(g, task, state, rest)
        return True
    if rest in {'','lees','herlees'}:
        if at not in {task['start'],task['submit']}:
            print(CONTENT.text('handle_print_3'));return True
        if state['complete']:
            print(CONTENT.text('handle_print_4'))
            print(task['source'])
            if 'writing' in task:
                print(CONTENT.text('handle_print_13'))
            return True
        print(CONTENT.text('handle_print_26_message', value=task['title'], value_2=task['level'], value_3=task['source']))
        if state['stage'] > len(task['questions']):
            ready_for_submission(task, cmd)
        elif state['stage']:
            question = task['questions'][state['stage'] - 1][0]
            print(CONTENT.text('handle_print_21_message', question=question))
        else:
            print(CONTENT.text('handle_print_15'))
        return True
    if rest=='start':
        if at!=task['start']:
            print(CONTENT.text('handle_print_22_message', value=CONTENT.text('handle_print_27') if cmd == 'schoolbericht' else CONTENT.text('handle_print_28')));return True
        if state['complete']:print(CONTENT.text('handle_print_5'));return True
        if state['stage']==0:state['stage']=1;g.save()
        print(CONTENT.text('handle_print_17_message', value=task['title'], value_2=task['source']))
        if state['stage'] > len(task['questions']):
            ready_for_submission(task, cmd)
        else:
            print(CONTENT.text('handle_print', value=state['stage']) + task['questions'][state['stage']-1][0])
            print(CONTENT.text('handle_print_6'))
            if 'choices' in task:
                print(CONTENT.text('handle_print_18'))
        return True
    if rest == 'keuzes' and 'choices' in task:
        if at != task['start'] or not 1 <= state['stage'] <= len(task['questions']) or state['complete']:
            print(CONTENT.text('handle_print_7'))
            return True
        show_choices(task, state['stage'])
        return True
    if rest.startswith('antwoord '):
        if at!=task['start'] or not 1<=state['stage']<=len(task['questions']) or state['complete']:
            print(CONTENT.text('handle_print_8'));return True
        response=rest[len('antwoord '):].strip().lower().strip(' .!?')
        _, accepted, hint = task['questions'][state['stage'] - 1]
        state['attempts'] += 1
        if response not in accepted:
            if 'choices' in task:
                options, correct, known_wrong = task['choices'][state['stage'] - 1]
                if response != str(correct):
                    g.save()
                    if response in known_wrong or response in {str(i) for i in range(1, len(options) + 1)}:
                        print(CONTENT.text('handle_print_34_message', hint=hint))
                    else:
                        print(CONTENT.text('handle_print_29'))
                        show_choices(task, state['stage'])
                    return True
            else:
                g.save()
                print(CONTENT.text('handle_print_30_message', hint=hint))
                return True
        state['stage']+=1;g.save()
        if state['stage']<=len(task['questions']):
            print(CONTENT.text('handle_print_19_message', value=task['questions'][state['stage'] - 1][0]));return True
        ready_for_submission(task, cmd)
        return True
    if rest=='inleveren':
        if at!=task['submit']:
            print(CONTENT.text('handle_print_24_message', value=CONTENT.text('handle_print_31') if cmd == 'schoolbericht' else CONTENT.text('handle_print_32')));return True
        if state['complete']:
            print(CONTENT.text('handle_print_9'));return True
        if state['stage']<=len(task['questions']):
            print(CONTENT.text('handle_print_10'));return True
        state['complete']=True;purse.receive(f, task['reward']);f['learning_evidence'].append({
            'task':task['id'],'skill':CONTENT.text('handle_skill'),
            'result':CONTENT.feedback('handle_result'),'attempts':state['attempts'],
            'assessment_limits':CONTENT.text('handle_assessment_limits')})
        g.save();print(CONTENT.text('handle_print_25_message', value=task['report'], str=str(task['reward'])))
        if 'writing' in task:
            print(CONTENT.text('handle_print_12'))
        return True
    print(CONTENT.text('handle_print_2'));return True
