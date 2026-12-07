"""Compose one canonical private English place-name pair for Academy and Poco."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from struct import pack

from za_academy_place_label import ACADEMY_SUBAREA, ACADEMY_TEXT, append_academy, append_place_label, crypt, geometry, record
import za_poco_private_destination_label as single


LABELS = ((ACADEMY_SUBAREA, ACADEMY_TEXT), (single.BUILDING_KEY, single.TEXT))
STOCK_ROW_SHA = '7cfd2b617885dff8771e33f917adc006ac0c6cb27e3403e8e92d8486cc27e4b3'
RESULT = (
    ('1dbd575c2d380bb790f6127e66fbf2a5c61ac98be6aa8f17200034fa05e9d0ff', 10800),
    ('5131ae94823cf96fa620140e3db3356fa663e9a915211702159d72fab64059ac', 9079),
)


def stock_row_digest(dat, rows, entries):
    result = sha256()
    for (_, label), entry in zip(rows[:single.STOCK_ROWS], entries[:single.STOCK_ROWS], strict=True):
        flags, cipher = record(dat, entry)
        result.update(pack('<IHI', len(label), flags, len(cipher)))
        result.update(label)
        result.update(cipher)
    return result.hexdigest()


def payloads():
    """Return one canonical pair in memory and a metadata-only composition witness."""
    academy = single.retained_pair()
    stock = single.recover_stock(*academy)
    count = single.STOCK_ROWS
    stock_rows, stock_entries = geometry(*stock, single.SENTINEL)
    dat, tbl, append = append_place_label(*academy, single.SENTINEL, single.BUILDING_KEY, single.TEXT)
    rows, entries = geometry(dat, tbl, single.SENTINEL)
    observed = tuple((sha256(body).hexdigest(), len(body)) for body in (dat, tbl))
    old_digest = stock_row_digest(stock[0], stock_rows, stock_entries)
    if (observed != RESULT or len(stock_entries) != count or len(entries) != count + len(LABELS)
            or append['new_message_ordinal'] != count + 1 or rows[len(entries):] != stock_rows[count:]
            or stock_row_digest(dat, rows, entries) != old_digest or old_digest != STOCK_ROW_SHA):
        raise ValueError('The combined pair changed stock rows, the original sentinel, or its sealed fingerprints.')
    hotel_flags, _ = record(stock[0], stock_entries[219])
    for ordinal, (key, text) in enumerate(LABELS, count):
        flags, cipher = record(dat, entries[ordinal])
        if rows[ordinal][0] != key or flags != hotel_flags or crypt(cipher, ordinal) != (text + '\0').encode('utf-16-le'):
            raise ValueError('A new place-name key, text, or native record flag failed readback.')
    files = dict(zip(single.EXPECTED, (dat, tbl), strict=True))
    return files, {
        'kind': 'za_private_combined_paldea_english_place_labels',
        'source_academy_native_receipt_sha256': single.NATIVE_SHA,
        'stock_rows_preserved': count, 'stock_rows_and_flags_sha256': old_digest,
        'terminal_sentinel_preserved': True,
        'label_ordinals': {key: ordinal for ordinal, (key, _) in enumerate(LABELS, count)},
        'files': {path: {'sha256': digest, 'bytes': size}
                  for path, (digest, size) in zip(files, observed, strict=True)},
    }


def self_test():
    retained = single.retained_pair()
    stock = single.recover_stock(*retained)
    assert append_academy(*stock, single.SENTINEL)[:2] == retained
    single.prepare(*stock)  # Checks the independently certified Poco-only bytes.
    files, result = payloads()
    for label, text in LABELS:
        try:
            append_place_label(*files.values(), single.SENTINEL, label, text)
        except ValueError as error:
            assert str(error) == 'academy_place_stock_hotel_or_unused_new_label_not_verified'
        else:
            raise AssertionError('The combined pair accepted an existing name a second time.')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--self-test', action='store_true', required=True)
    cli.parse_args()
    self_test()
