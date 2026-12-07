"""Test p0 local triplet hypotheses against independently bound inverse-rest matrices."""

from itertools import permutations
from math import cos, isfinite, radians, sin


IDENTITY = tuple(tuple(float(i == j) for j in range(4)) for i in range(4))
MAX_JOINTS = 96


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a * b for a, b in zip(row, column)) for column in columns) for row in left)


def axis_rotation(axis, angle):
    c, s = cos(angle), sin(angle)
    other, third = (axis + 1) % 3, (axis + 2) % 3
    rotation = [list(row) for row in IDENTITY]
    rotation[other][other] = rotation[third][third] = c
    rotation[other][third], rotation[third][other] = -s, s
    return tuple(tuple(row) for row in rotation)


def local_matrix(triplets, slots, axis_order, degrees):
    scale, rotation, translation = (triplets[index] for index in slots)
    matrix = IDENTITY
    for axis in axis_order:
        matrix = multiply(matrix, axis_rotation(axis, radians(rotation[axis]) if degrees else rotation[axis]))
    return tuple(tuple(matrix[i][j] * scale[j] for j in range(3)) + (translation[i],)
                 for i in range(3)) + (IDENTITY[3],)


def ordered_parents(parents):
    remaining = dict(parents)
    if not 2 <= len(remaining) <= MAX_JOINTS or remaining.get('chara_root', False) is not None or sum(
            parent is None for parent in remaining.values()) != 1:
        raise ValueError('Expected one bounded p0 hierarchy rooted at chara_root')
    order = []
    available = {None}
    while remaining:
        ready = [name for name, owner in remaining.items() if owner in available]
        if not ready:
            raise ValueError('p0 hierarchy has a cycle or missing parent')
        for name in ready:
            order.append((name, remaining.pop(name)))
        available.update(ready)
    return order


def hypotheses(triplets, parents, inverse_bind, *, tolerance=1e-4):
    """Apply column-vector T*R*S hypotheses to trusted numeric bindings and report every survivor.

    Each source joint supplies three unlabeled float triples. An independently established
    inverse bind matrix must already have a proved joint owner and canonical row-major layout.
    The function neither finds those matrices in game assets nor certifies their provenance.
    """
    order = ordered_parents(parents)
    if (set(triplets) != set(parents) or not {'chara_root'} <= inverse_bind.keys() <= parents.keys()
            or not 2 <= len(inverse_bind) <= len(parents) or not isfinite(tolerance) or not 0 < tolerance <= .01):
        raise ValueError('Expected complete local candidates and at least two owned inverse bind matrices')
    if any(len(groups) != 3 or any(len(values) != 3 or any(not isfinite(x) for x in values)
                                   for values in groups) for groups in triplets.values()):
        raise ValueError('Expected three finite candidate triples per p0 joint')
    if any(len(matrix) != 4 or any(len(row) != 4 or any(not isfinite(x) for x in row) for row in matrix)
           or any(abs(x - y) > tolerance for x, y in zip(matrix[3], IDENTITY[3])) for matrix in inverse_bind.values()):
        raise ValueError('Expected finite affine inverse bind matrices in canonical layout')

    survivors = []
    for slots in permutations(range(3)):
        if any(any(abs(x) <= 1e-8 for x in groups[slots[0]]) for groups in triplets.values()):
            continue
        for axes in permutations(range(3)):
            for degrees in (False, True):
                worlds = {None: IDENTITY}
                errors = {}
                for name, parent in order:
                    world = multiply(worlds[parent], local_matrix(triplets[name], slots, axes, degrees))
                    if not all(isfinite(value) for row in world for value in row):
                        break
                    worlds[name] = world
                    if name in inverse_bind:
                        residual = multiply(world, inverse_bind[name])
                        differences = [abs(residual[i][j] - IDENTITY[i][j]) for i in range(4) for j in range(4)]
                        if not all(value <= tolerance for value in differences):
                            break
                        errors[name] = max(differences)
                else:
                    survivors.append({'scale_triplet': slots[0], 'rotation_triplet': slots[1],
                                      'translation_triplet': slots[2], 'matrix_axis_product': ''.join('XYZ'[i] for i in axes),
                                      'angle_unit': 'degrees' if degrees else 'radians',
                                      'max_identity_residual': max(errors.values())})
    return survivors
