#!/usr/bin/env python3
"""Print the registered money sources and sinks as Markdown."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))

from taalreiziger.records.economy import records
from tools.validate_content import AMOUNT_FIELDS


def report(economy):
    print('| ID | Amount | Flow | Repeatable | Where used | Quest stage | Notes |')
    print('| --- | ---: | --- | --- | --- | --- | --- |')
    for section, fields in AMOUNT_FIELDS.items():
        for key, entry in sorted(economy[section].items()):
            for field in fields:
                if field in entry:
                    repeatable = 'Yes' if entry['repeatable'] else 'No'
                    flow = ('sink' if field == 'price' else 'source' if field == 'buyback' else entry['flow'])
                    value = str(entry[field]) + ('%' if entry.get('unit') == 'percent' else ' ' + {'zilver': 'zs', 'goud': 'gs'}.get(entry.get('coin'), 'kp'))
                    print(f'| `{key}` ({field}) | {value} | {flow} | {repeatable} | '
                          f'{entry["used_in"]} | {entry.get("quest_stage", "—")} | {entry.get("note", "")} |')


if __name__ == '__main__':
    report(records())
