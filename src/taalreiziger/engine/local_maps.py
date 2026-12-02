"""Draw a sign's selected landmarks using the current world exits."""


from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

def draw(fixture, rooms, current, *, gap=9):
    rows = fixture['map_rows']
    nicknames = fixture.get('map_labels', {})
    labels = {
        key: nicknames.get(key, rooms[key]['name'].partition(' — ')[0])
        + (' [hier]' if key == current else '')
        for row in rows for key in row if key
    }
    def joins(first, second, forward, reverse):
        return (rooms[first]['exits'].get(forward) == second
                and rooms[second]['exits'].get(reverse) == first)

    diagram = grid(rows, labels, joins, gap=gap)
    return CONTENT.text('draw_return_2') + diagram + CONTENT.text('draw_return')


def grid(rows, labels, joins, *, gap=4):
    """Draw adjacent grid nodes linked by the supplied graph predicate."""
    columns = len(rows[0])
    widths = [max((len(labels.get(row[i], '')) for row in rows), default=0)
              for i in range(columns)]
    positions = [0]
    for width in widths[:-1]:
        positions.append(positions[-1] + width + gap)
    centers = [start + width // 2 for start, width in zip(positions, widths)]
    line_width = positions[-1] + widths[-1]

    def rendered_line(line):
        return ''.join(line).rstrip()

    lines = []
    for index, row in enumerate(rows):
        line = [' '] * line_width
        ends = []
        for column, key in enumerate(row):
            label = labels.get(key, '')
            start = centers[column] - len(label) // 2
            end = start + len(label)
            line[start:end] = label
            ends.append((start, end))
            if column and key and row[column - 1] and joins(row[column - 1], key, 'oost', 'west'):
                link_start = ends[column - 1][1] + 1
                link_end = start - 1
                line[link_start:link_end] = '-' * (link_end - link_start)
        lines.append(rendered_line(line))
        if index + 1 < len(rows):
            below = rows[index + 1]
            links = [' '] * line_width
            for center, first, second in zip(centers, row, below):
                if first and second and joins(first, second, 'zuid', 'noord'):
                    links[center] = '|'
            lines.append(rendered_line(links))
    return '\n'.join(lines)
