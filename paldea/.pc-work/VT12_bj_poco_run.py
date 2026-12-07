"""VT12: bj-poco-r06 twin on the Compass Poco witness stage (VT12_bj_poco_compass.py output). DC_bj_poco_run is not
edited: its STAGE and LABEL are rebound in this process (the QA runner imports the same module object).

The stage's manifest hash exists only once the data job has landed, so the control template carries
"manifest_sha256": "@stage"; this wrapper pins the CURRENT stage hash into a filled copy
(D:/Games/Paldea/temp/vt/<label>-control.json, printed) and passes that copy on. A changed stage after --check is
caught because --run re-reads and re-pins it, and DC's preflight then verifies every file against that manifest.

  VT12_bj_poco_run.py --check VT12_bj-poco-c01.json     static preflight (stage seal, witness, W4 patches, travel)
  VT12_bj_poco_run.py --run   VT12_bj-poco-c01.json     lead slot only (hidden, muted, private save copy)
"""
import json
import sys
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import DC_bj_poco_run as D  # noqa: E402

STAGE = D.PRIVATE / 'w13/fixed-gifts-03-allver-cpoco'
LABEL = 'vt12-bj-poco-c01'


def main():
    mode, control = sys.argv[1], Path(sys.argv[2])
    if not (STAGE / 'manifest.json').is_file():
        raise SystemExit(f'REFUSED: {STAGE} not built yet (spec vt12-bj-poco-compass-01 first)')
    plan = json.loads(control.read_text(encoding='utf-8'))
    man = (STAGE / 'manifest.json').read_bytes()
    witness = json.loads(man)['smoke']
    assert witness and witness['key'] != 'area01_10', 'stage carries the stock witness, not a Compass one'
    plan['bj_poco_ingredient']['manifest_sha256'] = sha256(man).hexdigest()
    filled = Path('D:/Games/Paldea/temp/vt') / f'{LABEL}-control.json'
    filled.write_text(json.dumps(plan, indent=2), encoding='utf-8')
    print(json.dumps({'pinned': plan['bj_poco_ingredient']['manifest_sha256'], 'witness': witness,
                      'control': str(filled)}))
    D.STAGE, D.LABEL = STAGE, LABEL
    sys.argv = [sys.argv[0], mode, str(filled)]
    return D.main()


if __name__ == '__main__':
    raise SystemExit(main())
