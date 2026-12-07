"""Filter exact wide-key load shapes and inspect only their adjacent syntax."""

from collections import Counter
from struct import iter_unpack

from za_native_hotel_blua_marker_uses import (CLOSURE, EXTRAARG, GETFIELD, GETTABUP, GETUPVAL, LOADK, LOADKX,
                                              MOVE, SETTABLE, decode)
from za_native_instance_owner_inventory import pinned
from za_native_trace_packs import PRIVATE


METADATA_SHA = '9d6a82899024aad5f905a176e7ca0897f1de71188bfa4c2dfb6167a3ea0ed2f2'
OP_MASK, OP_AND_BX_MASK = (1 << 7) - 1, (0x1FFFF << 15) | ((1 << 7) - 1)
GETTABLE = 12
MAX_HITS, RADIUS = 4, 5


def fixed_hits(vector, slot):
    short = LOADK | (slot << 15)
    extended = EXTRAARG | (slot << 7)
    previous = 0
    hits = []
    for ordinal, (word,) in enumerate(iter_unpack('<I', vector)):
        if word & OP_AND_BX_MASK == short:
            hits.append((ordinal, 'ordinary_load'))
        elif word == extended and previous & OP_MASK == LOADKX:
            if previous & OP_AND_BX_MASK != LOADKX:
                return 'unsupported_exact_extended_load_layout', ordinal + 1, hits
            hits.append((ordinal - 1, 'extended_load'))
        if len(hits) > MAX_HITS:
            return 'exact_load_hit_bound_exceeded', ordinal + 1, hits
        previous = word
    return 'completed_fixed_width_filter', len(vector) // 4, hits


def adjacent_assignment(words, anchor, roles, root_upvalues, stack, children):
    """Recognize a local syntax witness without asserting whole-function reachability."""
    registers = {}
    index = 0
    while index < len(words):
        at = index
        op, a, k, b, c, bx = decode(words[index])
        index += 1
        if op == LOADKX and bx == 0 and index < len(words) and words[index] & OP_MASK == EXTRAARG:
            op, bx = LOADK, words[index] >> 7
            index += 1
        if op == LOADK and a < stack:
            role = roles.get(bx)
            registers[a] = ('anchored_key' if role == 'second_key' and at == anchor else
                            'root_table_key' if role == 'first_key' else None)
        elif op == MOVE and not k and c == 0 and max(a, b) < stack:
            registers[a] = registers.get(b)
        elif op == GETUPVAL and not k and c == 0 and a < stack:
            registers[a] = 'environment' if b in root_upvalues else None
        elif op in (GETTABUP, GETFIELD, GETTABLE):
            rooted = b in root_upvalues if op == GETTABUP else registers.get(b) == 'environment'
            exact = registers.get(c) == 'root_table_key' if op == GETTABLE else roles.get(c) == 'first_key'
            registers.clear()
            if not k and a < stack and rooted and exact:
                registers[a] = 'root_table'
        elif op == CLOSURE and a < stack and bx < children:
            registers[a] = ('own_child_closure', bx)
        elif op == SETTABLE:
            closure = registers.get(c)
            if (not k and max(a, b, c) < stack and registers.get(a) == 'root_table'
                    and registers.get(b) == 'anchored_key' and isinstance(closure, tuple)):
                return closure[1]
            registers.clear()
        else:
            registers.clear()
    return None


def inspect_vector(vector, roles, root_upvalues, stack, children, *, keep_child=None):
    targets = [slot for slot, role in roles.items() if role == 'second_key']
    if (len(vector) % 4 or not vector or len(targets) != 1 or not 255 < targets[0] < (1 << 17)
            or root_upvalues != {0} or not children or stack < 2):
        raise ValueError('The sealed wide-key operand or rooted prototype layout changed')
    whole = len(vector) // 4
    status, compared, hits = fixed_hits(vector, targets[0])
    windows = decoded = witnessed = 0
    if status == 'completed_fixed_width_filter':
        for ordinal, _ in hits:
            start, end = max(0, ordinal - RADIUS), min(whole, ordinal + RADIUS + 1)
            words = tuple(word for word, in iter_unpack('<I', vector[start * 4:end * 4]))
            windows += 1
            decoded += len(words)
            selected_child = adjacent_assignment(words, ordinal - start, roles, root_upvalues, stack, children)
            if selected_child is not None:
                witnessed += 1
                if keep_child is not None:
                    keep_child(selected_child)
    return {'status': status, 'own_vector_word_bound': whole, 'fixed_width_words_compared': compared,
            'exact_load_shape_category_counts': dict(Counter(category for _, category in hits)),
            'exact_load_shape_counts_complete': status == 'completed_fixed_width_filter',
            'adjacent_window_word_limit': 2 * RADIUS + 1, 'adjacent_windows_decoded': windows,
            'adjacent_words_decoded': decoded, 'rooted_closure_store_syntax_witnesses': witnessed}


def sealed_probe(*, keep_child=None):
    path = PRIVATE / 'runs/paldea-unified-za-supplied-hotel-blua-companion-binding-metadata-01/child.log'
    proof = pinned(path, METADATA_SHA)

    def check(metadata, vector, roles, root_upvalues, stack, children):
        if (metadata != proof or metadata['prototype_depth'] != 1 or metadata['own_instruction_words'] != 11_744
                or metadata['own_constant_slots'] != 2028 or len(vector) != 4 * 11_744
                or any(not 0 <= slot < 2028 for slot in roles)):
            raise ValueError('The exact preloaded root vector metadata changed')
        return inspect_vector(vector, roles, root_upvalues, stack, children, keep_child=keep_child)

    return check
