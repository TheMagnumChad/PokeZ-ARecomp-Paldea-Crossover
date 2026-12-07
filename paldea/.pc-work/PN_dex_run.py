"""W17 entry replay on the existing GO host. 'check' is read-only."""
import json
from pathlib import Path
import shutil
import sys
from unittest.mock import patch

import GO_layer
import GO_run
import PN_dex as pn
import W17_mount
import W17_w12_02


def mount(value, data):
    data = Path(data)
    manifest, _ = pn.verify()
    with pn.selected_overlay(), patch.object(pn.dex, 'MOD_ROOT', pn.ROMFS):
        mounted = W17_w12_02.mount(value, data)
    for row in manifest['portraits']:
        dest = data / row['relative_file']
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(pn.STAGE / row['relative_file'], dest)
    mounted['go_stack'] = GO_layer.add_stack(data)
    return mounted


def focused_mount(value, data):
    mounted = mount(value, data)
    sidecar = Path(data) / W17_mount.VIEWS_FILE
    rows = [tuple(map(int, line.split())) for line in sidecar.read_text().splitlines()]
    chosen = [row for row in rows if row[0] == W17_mount.VIEW_OF['paldea'] and row[2] in pn.QA_SLOTS]
    if tuple(row[2] for row in chosen) != pn.QA_SLOTS:
        raise ValueError(f'PN entry rows missing or out of order: {chosen}')
    sidecar.write_text(''.join('%d %d %d %d\n' % row for row in rows if row[0] != 2 or row in chosen),
                       encoding='ascii')
    return {**mounted, 'pn_focused_paldea_rows': chosen}


def check(path):
    manifest, plan = pn.verify()
    rows = {s['slot']: s['paldea'] for s in plan['species'] if s['slot'] in pn.QA_SLOTS}
    if rows != {906: 1, **pn.CUSTOM_NUMBERS}:
        raise ValueError(f'PN entry plan changed: {rows}')
    GO_run.check(path)
    print(json.dumps({'pn_stage': pn.STAGE.name, 'pn_portraits': len(manifest['portraits']), 'paldea': rows}))


if __name__ == '__main__':
    if sys.argv[2:] == ['check']:
        check(sys.argv[1])
    else:
        path, = sys.argv[1:]
        with patch.object(GO_layer, 'mount', focused_mount):
            raise SystemExit(GO_run.run(path))
