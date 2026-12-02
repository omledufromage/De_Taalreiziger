"""Shared loading and indexing of transport definitions."""

import json

from taalreiziger.paths import DATA_DIR


def read_definition(filename, data_dir=DATA_DIR):
    path = data_dir / 'transport' / filename
    try:
        definition = json.loads(path.read_text(encoding='utf-8'))
        rows, field = {
            'caravans.json': ('legs', 'price'),
            'horses.json': ('legs', 'fare'),
            'coastal_services.json': ('lines', 'fare'),
        }.get(filename, ('', ''))
        if rows and isinstance(definition, dict):
            from taalreiziger.records.economy import resolve

            for leg in definition.get(rows, ()):
                if isinstance(leg, dict) and field in leg:
                    leg[field] = resolve(leg[field], 'transport', 'fare', data_dir=data_dir)
        return definition
    except (OSError, ValueError) as error:
        raise ValueError(f'{path.name}: {error}') from error


def link_index(stops, legs, terms):
    """Index a two-way service from both endpoints of its one source record."""
    links = {stop: {} for stop in stops}
    for leg in legs:
        first, second = leg['endpoints']
        links[first][second] = terms(leg)
        links[second][first] = terms(leg)
    return links
