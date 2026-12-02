"""Calendar of Harptos and the campaign's post-Sundering seasons."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from dataclasses import dataclass
from functools import cache


MONTHS = (CONTENT.text('months_1'), CONTENT.text('months_2'), CONTENT.text('months_3'), CONTENT.text('months_4'), CONTENT.text('months_5'), CONTENT.text('months_6'),
          CONTENT.text('months_7'), CONTENT.text('months_8'), CONTENT.text('months_9'), CONTENT.text('months_10'), CONTENT.text('months_11'), CONTENT.text('months_12'))
FESTIVALS = {1: CONTENT.text('festivals_1'), 4: CONTENT.text('festivals_4'), 7: CONTENT.text('festivals_7'),
             9: CONTENT.text('festivals_9'), 11: CONTENT.text('festivals_11')}
START_YEAR = 1490
START_DAY_OF_YEAR = 34  # 4 Alturiak, after 30 days of Hammer and Midwinter.
DAYS_PER_CYCLE = 4 * 365 + 1
DAYLIGHT = {
    'winter': (8 * 60, 17 * 60),
    'lente': (6 * 60 + 30, 19 * 60 + 30),
    'zomer': (5 * 60, 22 * 60),
    'herfst': (7 * 60, 18 * 60 + 30),
}


@dataclass(frozen=True)
class HarptosDate:
    year: int
    month: int
    day: int = 0
    festival: str = ''

    @property
    def label(self):
        name = self.festival or f'{self.day} {MONTHS[self.month - 1]}'
        return CONTENT.text('label_return', name=name, year=self.year)

    @property
    def season(self):
        if self.festival == 'Midwinter' or self.month in (2, 3) or (self.month == 4 and not self.festival):
            return 'winter'
        if self.festival == 'Greengrass' or self.month in (5, 6) or (self.month == 7 and not self.festival):
            return 'lente'
        if self.month in (7, 8, 9, 10):
            return 'zomer'
        return 'herfst'


@cache
def date_on(elapsed_days):
    cycles, remaining = divmod(elapsed_days + START_DAY_OF_YEAR, DAYS_PER_CYCLE)
    year = START_YEAR + cycles * 4
    while remaining >= (year_length := 365 + (year % 4 == 0)):
        remaining -= year_length
        year += 1
    for month in range(1, 13):
        if remaining < 30:
            return HarptosDate(year, month, remaining + 1)
        remaining -= 30
        if month in FESTIVALS:
            if remaining == 0:
                return HarptosDate(year, month, festival=FESTIVALS[month])
            remaining -= 1
        if month == 7 and year % 4 == 0:
            if remaining == 0:
                return HarptosDate(year, month, festival=CONTENT.text('date_on_return_festival'))
            remaining -= 1
    raise ValueError(CONTENT.text('date_on'))
