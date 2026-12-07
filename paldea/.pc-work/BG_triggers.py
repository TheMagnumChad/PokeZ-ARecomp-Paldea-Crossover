"""Print the stock trigger conditions adjacent to the Royale event commands."""

from pathlib import Path

from W9_flat import guess


def visits(node, parents=()):
    if isinstance(node, dict):
        for key, value in node.items():
            if key != '_vector_of_strings':
                yield from visits(value, parents + (node,))
    elif isinstance(node, list):
        for child in node:
            yield from visits(child, parents)
    elif node in ('RoyaleStartDemoPlay', 'RoyaleEndDemoPlay', 'RoyaleEndResult'):
        yield node, parents


def main():
    base = Path('D:/Games/Paldea/pc-agent-20261114/private/w9/za/files/ik_event/bin')
    for name in ('trigger/global/trigger_global', 'event_control/event_control'):
        data = (base / (name + '.bin')).read_bytes()
        tree = guess(data, depth=12)
        for i, (event, parents) in enumerate(visits(tree)):
            if i == 15:
                break
            print(name, event)
            for level in parents[-4:]:
                value = str(level)
                print(value if len(value) <= 2100 else value[:700] + ' ...')


if __name__ == '__main__':
    main()
