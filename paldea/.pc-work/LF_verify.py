"""LF: verify a final stage's trainer-name layer: every aliased trainer asset has its label in each language bank."""
import sys
from pathlib import Path
from W17_msg import Msg
from W6C_build import L, Schema, _za


def verify(root):
    rom = Path(chr(92) * 2 + '?' + chr(92) + str(Path(root).resolve())) / 'romfs'
    assets = Schema(_za(L['asset'] + '.bfbs')).decode((rom / (L['asset'] + '.bin')).read_bytes())
    place = Schema(_za(L['placement'] + '.bfbs')).decode((rom / (L['placement'] + '.bin')).read_bytes())
    named = {r['assetId']: r['npcInfoList'][0]['name'] for r in assets['root'] if str(r['assetId']).startswith('pld_tr_')}
    named = {k: v for k, v in named.items()}
    used = {p['assetId'] for g in place['values'] for p in g['root'] if p['assetId'] in named}
    labels = {named[a] for a in used}
    out = {}
    for bank in sorted((rom / 'ik_message/dat').glob('*/common/trname.dat')):
        msg = Msg(bank.read_bytes(), bank.with_suffix('.tbl').read_bytes())
        out[bank.parent.parent.name] = len(labels - set(msg.labels))
    return dict(aliases=len(named), used=len(used), missing_by_lang=out)


if __name__ == '__main__':
    for r in sys.argv[1:]:
        print(r.split('private/')[-1], verify(r))
