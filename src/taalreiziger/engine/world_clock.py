# In-game time: action-driven (never advances while reading).
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.engine.harptos import DAYLIGHT, date_on

WEATHER = {
 'winter': ['helder','bewolkt','regenachtig','mistig','sneeuwachtig'],
 'lente': ['zonnig','bewolkt','regenachtig','winderig','mistig'],
 'zomer': ['zonnig',CONTENT.text('weather_zomer_2'),'bewolkt','regenachtig','winderig'],
 'herfst': ['bewolkt','regenachtig','winderig','mistig','zonnig']}
WEATHER_TEXT = {'helder':CONTENT.text('weather_text_helder'), 'bewolkt':CONTENT.text('weather_text_bewolkt'), 'regenachtig':CONTENT.text('weather_text_regenachtig'), 'mistig':CONTENT.text('weather_text_mistig'), 'sneeuwachtig':CONTENT.text('weather_text_sneeuwachtig'), 'zonnig':CONTENT.text('weather_text_zonnig'), 'warm en zonnig':CONTENT.text('weather_text_warm_en_zonnig'), 'winderig':CONTENT.text('weather_text_winderig')}

def clean_clock(value):
    if not isinstance(value,dict):value={}
    try: day=max(0,min(100000,int(value.get('day',0))))
    except (ValueError,TypeError):day=0
    try:minute=max(0,min(1439,int(value.get('minute',480))))
    except (ValueError,TypeError):minute=480
    return {'day':day,'minute':minute}
def clock_minutes(value):
    clock = clean_clock(value)
    return clock['day'] * 1440 + clock['minute']


def advance_clock(state,minutes):
    c=clean_clock(state.get('worldClock')); total=c['minute']+max(0,int(minutes))
    c['day']=min(100000,c['day']+total//1440);c['minute']=total%1440
    state['worldClock']=c

def is_night(value):
    clock = clean_clock(value)
    sunrise, sunset = DAYLIGHT[date_on(clock['day']).season]
    return not sunrise <= clock['minute'] < sunset


def daylight_text(value):
    current = date_on(clean_clock(value)['day'])
    sunrise, sunset = DAYLIGHT[current.season]
    morning = f'{sunrise // 60:02d}:{sunrise % 60:02d}'
    evening = f'{sunset // 60:02d}:{sunset % 60:02d}'
    return CONTENT.text('daylight_text_return', morning=morning, evening=evening)


def weather_info(state,area):
    c = clean_clock(state.get('worldClock'))
    current = date_on(c['day'])
    season, hour = current.season, c['minute'] // 60
    period='nacht' if is_night(c) else 'ochtend' if hour<12 else 'middag' if hour<18 else 'avond'
    # Hash-like arithmetic, no global RNG, identical on both clients.
    block=c['minute']//360
    kind=WEATHER[season][((c['day']*17 + block*31 + int(area)*13 + 7) % 101) % 5]
    if period == 'nacht' and kind in {'zonnig', 'warm en zonnig'}:
        kind = 'helder'
    # No terrestrial weather inside the space-opera region.
    if int(area)==25:kind='binnenklimaat'
    summary=CONTENT.text('weather_info_summary', label=current.label, hour=f'{hour:02d}', value=f"{c['minute'] % 60:02d}", season=season, period=period, kind=kind)
    narrative=CONTENT.text('weather_info_narrative') if kind=='binnenklimaat' else WEATHER_TEXT[kind]
    return summary,narrative
