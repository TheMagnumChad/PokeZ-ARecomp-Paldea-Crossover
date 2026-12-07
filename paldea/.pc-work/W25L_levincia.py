"""Read the three SV street scenes and resolve a cursor pick against projected actor bounds."""
from W25b_positions import SCENES, _objects


def actors(game, view):
    if view not in (1, 2, 3):
        raise ValueError('view must be 1, 2 or 3')
    rows = _objects(game, SCENES[f'denki_{view}'])
    # Boat is scenery. The principal aboard it remains selectable.
    return {name: pose[2] for name, pose, depth, _ in rows
            if depth == 0 and name.startswith(('event_npc_', 'npc_'))}


def pick(placements, regions, x, y):
    """Regions are visible screen rectangles in front-to-back order, right/bottom exclusive."""
    for name, (left, top, right, bottom) in regions:
        if name in placements and left <= x < right and top <= y < bottom:
            return 'correct' if name.endswith('_principal') else 'decoy'
    return 'miss'


def check_view_one():
    from W9_archive import Game
    from sv_source import fixture_or_selected
    with Game('sv', source=fixture_or_selected()) as game:
        rounds = [actors(game, view) for view in (1, 2, 3)]
    for placements in rounds:
        assert sum(n.endswith('_principal') for n in placements) == 1
    placements = rounds[0]
    principal = next(n for n in placements if n.endswith('_principal'))
    decoy = next(n for n in placements if n != principal)
    regions = [(principal, (12, 20, 18, 32)), (decoy, (18, 20, 24, 32))]
    assert pick(placements, regions, 15, 25) == 'correct'
    assert pick(placements, regions, 18, 25) == 'decoy'
    assert pick(placements, regions, 24, 25) == 'miss'
    print('View 1 correct, decoy and miss passed with fixture rectangles.')


if __name__ == '__main__':
    check_view_one()
