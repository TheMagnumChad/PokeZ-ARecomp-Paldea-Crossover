"""XR: animation track encodings per clip (rotation/translate/scale channel types) for ported vs stock folders.
Read-only; run with W12_env.PYTHON. Usage: XR_tracktypes.py DATA_DIR folder [clipfilter]"""
import json, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
zm, pm = W12_env.toolkit()


def types(p):
    d = json.loads(zm.to_json(str(p), pm.TRANM))
    c = Counter()
    for t in d['SkeletalAnimation_']['Tracks']:
        for k in ('RotationChannel_type', 'TranslateChannel_type', 'ScaleChannel_type'):
            c[k[:1] + ':' + str(t.get(k))] += 1
    return d['Info'], c


if __name__ == '__main__':
    d = Path(sys.argv[1]) / sys.argv[2][:6] / sys.argv[2]
    filt = sys.argv[3] if len(sys.argv) > 3 else ''
    for p in sorted(d.glob(sys.argv[2] + '_*.tranm')):
        if filt and not any(f in p.name for f in filt.split(',')):
            continue
        info, c = types(p)
        print(p.name.replace(sys.argv[2] + '_', '')[:24].ljust(24), info, dict(sorted(c.items())))
