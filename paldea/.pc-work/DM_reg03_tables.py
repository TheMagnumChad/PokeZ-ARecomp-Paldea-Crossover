"""Stage the two W5SV v4 placement fixtures for the sealed zone-05 carrier layer."""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json

import W5R_native as native

REG = 'reg-03'
DEST = native.PRIVATE / 'w5' / 'dm-reg03-01'


def stage():
    from W5SV_mh07_run import v4_bound, require

    require(not DEST.exists(), f'{DEST} already exists')
    manifest, _, _ = native.preflight(REG)
    with v4_bound() as v4, TemporaryDirectory(dir=DEST.parent) as temp, ExitStack() as patches:
        tmp = Path(temp) / DEST.name
        points = tmp / 'W5SV_points.json'
        patches.enter_context(patch.object(v4.V1, 'carrier_manifest', return_value=(manifest, native.REGS[REG][1])))
        patches.enter_context(patch.object(v4.V2, 'STAGE', tmp))
        patches.enter_context(patch.object(v4.V2, 'POINTS', points))
        v4.V2.stage()
        original = json.loads(v4.TABLES['paldea-0501-stock.bin'][0].read_bytes())
        updated = json.loads(points.read_bytes())
        require(all(original[key] == updated[key] for key in ('points', 'pools', 'pool_phase_masks', 'rules')),
                'The regenerated point set or stock rules differ')
        rows = {}
        for name, kind in [('paldea-0501-stock.bin', 'asis'), ('paldea-0501-compass-rules.bin', 'compass')]:
            body, row = v4.runtime_table(points, kind)
            v4.decode_table(body)
            row['source_table'] = str(DEST / points.name)
            rows[name] = row
            (tmp / name).write_bytes(body)
        receipt = {'kind': 'w5sv_v4_runtime_tables', 'format': v4.MAGIC.decode(), 'tables': rows}
        (tmp / v4.RECEIPT.name).write_text(json.dumps(receipt, indent=1) + '\n', encoding='utf-8')
        tmp.rename(DEST)


if __name__ == '__main__':
    stage()
