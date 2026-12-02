"""A spoiler-free next action for the Silver Marches campaign."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.story import silver_marches


def required_chapters():
    return tuple(stage for stage in silver_marches.STAGES if stage != silver_marches.PRIVATE_CHAPTER)


def show_character_progress(save):
    stages = required_chapters()
    records = save['foundation']
    accepted = save['acceptedQuests']
    completed = sum(bool(records.get(stage.KEY, {}).get('complete')) for stage in stages)
    bar = '#' * completed + '-' * (len(stages) - completed)
    print(CONTENT.text('show_character_progress_print', bar=bar, completed=completed, value=len(stages)))
    current = next((stage for stage in stages
                    if stage.KEY in accepted and not records.get(stage.KEY, {}).get('complete')), None)
    latest = next((stage for stage in reversed(stages)
                   if records.get(stage.KEY, {}).get('complete')), None)
    if current:
        print(CONTENT.text('show_character_progress_print_3_message', TITLE=current.TITLE))
    elif latest:
        print(CONTENT.text('show_character_progress_print_6_message', TITLE=latest.TITLE))
    else:
        print(CONTENT.text('show_character_progress_print_4'))
    private = records.get(silver_marches.PRIVATE_CHAPTER.KEY, {})
    if private.get('complete'):
        print(CONTENT.text('show_character_progress_print_2'))
    elif records.get(silver_marches.FELBARR_OFFER, {}).get('complete'):
        print(CONTENT.text('show_character_progress_print_5'))


def show(game, route=False, private=False):
    save = game.s
    progress = save['foundation']
    stages = silver_marches.STAGES
    private_stage = silver_marches.PRIVATE_CHAPTER
    private_ready = progress.get(silver_marches.FELBARR_OFFER, {}).get('complete')
    private_done = progress.get(private_stage.KEY, {}).get('complete')
    if private:
        if not private_ready:
            print(CONTENT.text('show_print_5'))
            return
        if private_done:
            print(CONTENT.text('show_print_6'))
            return
        stage = private_stage
    else:
        stage = next((item for item in required_chapters()
                      if not progress.get(item.KEY, {}).get('complete')), None)
        if stage is None:
            print(CONTENT.text('show_print', TITLE=silver_marches.TITLE))
            print(CONTENT.text('show_print_7'))
            if route:
                print(CONTENT.text('show_print_9'))
            if private_ready and not private_done:
                print(CONTENT.text('show_print_10'))
            return

    index = stages.index(stage) + 1
    step = progress.get(stage.KEY, {})
    optional = CONTENT.text('show_optional') if private else ''
    heading = CONTENT.text('show_heading', TITLE=silver_marches.TITLE, index=index, value=len(stages), TITLE_4=stage.TITLE, LEVEL=stage.LEVEL, optional=optional)
    print(heading)
    location = stage.location
    destination = stage.START
    if stage.KEY not in save['acceptedQuests']:
        command = 'quest neem ' + stage.TITLE
        detail = CONTENT.text('show_detail')
    elif save.get('trackedQuest') != stage.KEY:
        command = 'quest volg ' + stage.TITLE
        detail = CONTENT.text('show_detail_2')
        print(detail)
        print(CONTENT.text('show_print_12_message', command=command))
        return
    elif physical := stage.pending_action(step):
        command = physical.command
        location = physical.location
        destination = physical.room
        detail = CONTENT.text('show_detail_3')
    elif step.get('checked'):
        command = 'quest inleveren'
        detail = CONTENT.text('show_detail_4')
    elif source := next((source for source in stage.available_sources(save) if not stage.has_read_source(save, source)), None):
        command = source.command
        location = source.location or location
        destination = source.room or destination
        detail = CONTENT.text('show_detail_5')
    else:
        command = 'quest lees'
        detail = CONTENT.text('show_detail_6')

    print(detail)
    print(CONTENT.text('show_print_8_message', location=location, command=command))
    if private_ready and not private_done and not private:
        print(CONTENT.text('show_print_3'))

    if game.s['room'] == destination:
        print(CONTENT.text('show_print_4'))
    elif route:
        game.plan_route(destination)
    else:
        command = 'quest spoor mara route' if private else 'quest spoor route'
        print(CONTENT.text('show_print_2', command=command))
