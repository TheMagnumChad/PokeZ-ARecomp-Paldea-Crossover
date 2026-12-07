"""Static read: every row of the native English taxi message pair (label, flags, text with tag codes shown), plus one
example row from the same bank that carries a native player-name tag if any. Private output only (D: run log)."""

import json

from add_delibitite_messages import crypt
from za_academy_driver_authored_replies import TAIL, original_taxi_pair
from za_academy_place_label import geometry, record


def show(raw):
    units = [int.from_bytes(raw[i:i + 2], 'little') for i in range(0, len(raw), 2)]
    out, i = [], 0
    while i < len(units):
        u = units[i]
        if u == 0x10 and i + 1 < len(units):          # tag: 0x10, length, codes...
            n = units[i + 1]
            out.append('[TAG ' + ' '.join(f'{v:04x}' for v in units[i + 1:i + 2 + n]) + ']')
            i += 2 + n
            continue
        if u == 0:
            break
        out.append(chr(u) if 0x20 <= u < 0xd800 else f'[{u:04x}]')
        i += 1
    return ''.join(out)


def main():
    dat, tbl = original_taxi_pair()
    rows, entries = geometry(dat, tbl, TAIL)
    result = []
    for ordinal, entry in enumerate(entries):
        flags, raw = record(dat, entry)
        result.append({'ordinal': ordinal, 'label': rows[ordinal][0], 'flags': flags, 'text': show(crypt(raw, ordinal))})
    print(json.dumps({'rows': result, 'count': len(result)}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
