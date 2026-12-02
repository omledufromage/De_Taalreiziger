"""Evidence-based Dutch quests integrated through ``quest`` commands and natural observation.

No separate ``zaak`` gameplay namespace. Verifies discrete facts, not free Dutch writing.
"""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

import json
from taalreiziger.engine import purse
from taalreiziger.terminal_colors import dialogue, italic
from taalreiziger.paths import DATA_DIR
from taalreiziger.records.economy import resolve
from taalreiziger.language import person_names
from taalreiziger.language.answer_quality import normalize, strip_article
from taalreiziger.quests.discovery import name_forms

CASES = json.loads((DATA_DIR / 'narrative_cases.json').read_text(encoding='utf8'))
for case in CASES.values():
    case['reward'] = resolve(case['reward'], 'quests', 'reward')


def states(f):
    state=f.setdefault('narrative_cases',{})
    if not isinstance(state,dict):
        state={};f['narrative_cases']=state
    return state

def get_state(g,key):
    return states(g.s['foundation']).setdefault(key,{'started':False,'evidence':[],
        'interviews':[],'step':0,'attempts':0,'complete':False,'conclusion':False})

def name(key):return 'case:'+key

def here(g):
    return next((key for key,t in CASES.items() if t['start']==g.s['room']),None)

def info(g,key):
    t=CASES[key];st=get_state(g,key)
    print(CONTENT.text('info_print_16_message', value=t['title'], value_2=t['level'], value_3=t['goal']))
    print(CONTENT.text('info_print_2_message', value=CONTENT.text('info_print_10').join(t['objectives'])))
    print(CONTENT.text('info_print_3_message', value=CONTENT.text('info_print_11').join((c['name'] for c in t['clues']))))
    print(CONTENT.text('info_print', value=len(st['evidence']), value_2=len(st['interviews']), value_3=st['step'])+(CONTENT.text('info_print_7') if st.get('conclusion') else CONTENT.text('info_print_8')))
    if st['complete']:
        print(CONTENT.text('info_print_4'));return
    if not st['started']:
        print(CONTENT.text('info_print_12_message', value=person_names.mid_sentence(t['npc'])));return
    if len(st['evidence'])<2 or len(st['interviews'])<2:
        print(CONTENT.text('info_print_5'))
        for c in t['clues']:
            print(CONTENT.text('info_print_25_message', value=c['name'], value_2=c['feature'], value_3=person_names.mid_sentence(c['npc']), value_4=c['topic']))
    elif st['step']<3:
        print(CONTENT.text('info_print_22_message', str=str(st['step'] + 1), value=t['questions'][st['step']][0]))
    elif not st.get('conclusion'):
        print(CONTENT.text('info_print_14'))
        print(CONTENT.text('info_print_15'))
    elif key=='kruid' and not st.get('sample'):
        print(CONTENT.text('info_print_18'))
    else:
        if t.get('followup'):
            print(t['followup']['prompt'])
        print(CONTENT.text('info_print_23_message', value=person_names.mid_sentence(t['npc'])))

def observe(g,raw):
    """Only a real local examination of the named document records a clue."""
    if not raw.startswith(('onderzoek ','bekijk ')):return False
    term=normalize(raw.split(' ',1)[1]);loc=g.s['room']
    current = here(g)
    if current:
        task = CASES[current]
        followup = task.get('followup')
        if followup and strip_article(term) == followup['fixture']:
            state = get_state(g, current)
            result = followup['options'].get(state.get('followup'), task['outcome'])
            print(result if state['complete'] else CONTENT.text('observe_print_5'))
            return True
    matches=[(key,c) for key,t in CASES.items() for c in t['clues'] if c['id']==loc and
             term in {normalize(c['feature']),normalize(c['feature'].split(' ',1)[-1]),'bewijs','document'}]
    if not matches:return False
    key,c=matches[0];st=get_state(g,key)
    print(c['text'])
    if not st['started']:
        print(CONTENT.text('observe_print'));return True
    if loc not in st['evidence']:
        st['evidence'].append(loc);g.save();print(CONTENT.text('observe_print_6_message', str=str(len(st['evidence']))))
    else:print(CONTENT.text('observe_print_2'))
    if len(st['evidence'])==2:print(CONTENT.text('observe_print_3'))
    return True

def interview(g,raw):
    """The player must address a witness and choose a relevant subject in Dutch."""
    if not raw.startswith(('praat ','spreek ')) or ' over ' not in raw:return False
    target,topic=raw.split(' over ',1)
    if ' ' not in target:return False  # `praat over <topic>`: no person named (TODO 11)
    target=normalize(target.split(' ',1)[1]);topic=normalize(topic)
    loc=g.s['room'];matches=[(key,c) for key,t in CASES.items() for c in t['clues'] if c['id']==loc]
    if not matches:return False
    key,c=matches[0];st=get_state(g,key)
    if target not in name_forms({'npc':c['npc']}):
        print(CONTENT.text('interview_print_3_message', value=person_names.mid_sentence(c['npc'])));return True
    if not st['started']:
        print(dialogue(c['npc'], CONTENT.text('interview_print_dialogue_2')));return True
    if topic!=normalize(c['topic']):
        print(dialogue(c['npc'], CONTENT.text('interview_print_dialogue', value=c['topic'])))
        return True
    print(italic(c['testimony']))
    if loc not in st['interviews']:
        st['interviews'].append(loc);g.save();print(CONTENT.text('interview_print_4_message', str=str(len(st['interviews']))))
    return True

def take_sample(g,raw):
    if raw not in {'neem stek','neem de stek','vraag stek','vraag een stek'}:return False
    key='kruid';t=CASES[key];st=get_state(g,key)
    if g.s['room']!=t['clues'][1]['id'] or not st['started'] or st['step']!=3 or not st.get('conclusion') or st['complete']:
        print(CONTENT.text('take_sample_print_2'));return True
    if st.get('sample'):
        print(CONTENT.text('take_sample_print_3'));return True
    st['sample']=True;g.save()
    print(CONTENT.text('take_sample_print'));return True

def perform(g,key,action):
    """Perform a step of the tracked quest. All commands enter through ``quest``."""
    t=CASES[key];st=get_state(g,key);loc=g.s['room']
    if action in {'','lees','herlees'}:info(g,key);return True
    if action in {'start','neem','aanvaard'}:
        if loc!=t['start']:
            print(CONTENT.text('perform_print_33_message', value=person_names.mid_sentence(t['npc']), value_2=t['start_name']));return True
        if st['complete']:print(CONTENT.text('perform_print_2'));return True
        st['started']=True;g.save();info(g,key);return True
    if not st['started']:
        print(CONTENT.text('perform_print_17_message', value=person_names.mid_sentence(t['npc'])));return True
    if action=='bewijs':
        return observe(g,'onderzoek '+next((c['feature'] for c in t['clues'] if c['id']==loc),'bewijs'))
    if action.startswith('antwoord '):
        if st['complete']:print(CONTENT.text('perform_print_4'));return True
        if len(st['evidence'])!=2 or len(st['interviews'])!=2:
            print(CONTENT.text('perform_print_5'));return True
        if st['step']>=len(t['questions']):print(CONTENT.text('perform_print_6'));return True
        answer=normalize(action[8:]).strip(' .,!?');q,accepted,hint=t['questions'][st['step']];st['attempts']+=1
        if answer not in {normalize(a).strip(' .,!?') for a in accepted}:
            g.save();print(CONTENT.text('perform_print_24_message', hint=hint));return True
        st['step']+=1;g.save()
        if st['step']<3:print(CONTENT.text('perform_print_19_message', value=t['questions'][st['step']][0]))
        else:print(CONTENT.text('perform_print_7'))
        return True
    if action.startswith('conclusie '):
        if st['complete']:print(CONTENT.text('perform_print_8'));return True
        if st['step']<3 or len(st['interviews'])!=2:
            print(CONTENT.text('perform_print_9'));return True
        answer=normalize(action[10:]);c=t['conclusion']
        # Fixed evidence classification: do not claim unrestricted natural-language evaluation.
        if answer!=normalize(c['choice']+' '+c['source']):
            st['attempts']+=1;g.save()
            print(CONTENT.text('perform_print_10'));return True
        st['conclusion']=True;st['attempts']+=1;g.save()
        print(CONTENT.text('perform_print_11_message', value=c['explanation']))
        if key=='kruid':print(CONTENT.text('perform_print_12'))
        else:
            if t.get('followup'):
                print(t['followup']['prompt'])
            print(CONTENT.text('perform_print_25_message', value=person_names.mid_sentence(t['npc'])))
        return True
    followup = t.get('followup')
    if followup and action.startswith('vervolg '):
        if st['complete']:
            print(CONTENT.text('perform_print_13'))
        elif not st['conclusion']:
            print(CONTENT.text('perform_print_21'))
        elif loc != t['start']:
            print(CONTENT.text('perform_print_34_message', value=person_names.mid_sentence(t['npc'])))
        else:
            choice = normalize(action.removeprefix('vervolg '))
            if choice in followup['options']:
                st['followup'] = choice
                g.save()
                print(CONTENT.text('perform_print_35_message', value=followup['options'][choice]))
                print(CONTENT.text('perform_print_31'))
            else:
                print(followup['prompt'])
        return True
    if action in {'inleveren','meld'}:
        if loc!=t['start']:
            print(CONTENT.text('perform_print_36_message', value=person_names.mid_sentence(t['npc']), value_2=t['start_name']));return True
        if st['complete']:print(CONTENT.text('perform_print_14'));return True
        if len(st['evidence'])!=2 or len(st['interviews'])!=2 or st['step']!=3 or not st['conclusion'] or (key=='kruid' and not st.get('sample')):
            print(CONTENT.text('perform_print_23_message', value=CONTENT.text('perform_print_26') if key == 'kruid' else CONTENT.text('perform_print_27')));return True
        st['complete']=True
        if key=='kruid':st['sample']=False;st['sample_delivered']=True
        options = followup['options'] if followup else {}
        choice = st.get('followup')
        outcome = options.get(choice, t['outcome'])
        f=g.s['foundation'];purse.receive(f, t['reward']);evidence={
            'task':'case_'+key,'skill':'; '.join(t['objectives']),
            'result':CONTENT.feedback('perform_evidence_result'),
            'attempts':st['attempts'], 'assessment_limits':CONTENT.text('perform_evidence_assessment_limits')}
        if choice in options:
            evidence['uitkomst'] = choice
        f['learning_evidence'].append(evidence)
        g.save();print(CONTENT.text('perform_print_28_message', outcome=outcome, str=str(t['reward'])));return True
    print(CONTENT.text('perform_print'));return True

def handle(g,raw):
    # Explicitly retire rather than leave a second quest command namespace active.
    if raw=='zaken' or raw=='zaak' or raw.startswith('zaak '):
        print(CONTENT.text('handle_print'));return True
    return False
