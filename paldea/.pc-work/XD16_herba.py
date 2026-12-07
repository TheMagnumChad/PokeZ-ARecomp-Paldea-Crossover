"""XD16: xd-klawf-h02 = xd-klawf-h01 re-pointed at za-mh-83 (the host the packaging plan gives the Herba grants).
Chain (seeds): a03 -> WF_site_save xd-klawf-site -> b05 -> WF_site_save xd-klawf-won -> h02. See XD16_notes.md.
usage: XD16_herba.py spec | dry | check <plan> | run <plan>"""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import XD15_titans as X15  # noqa: E402  (XD chain + herba overlay key)

XD = X15.XD
LABEL, HOST = 'xd-klawf-h02', 'za-mh-83'


def plan():
    return dict(X15.plans()[X15.H01], label=LABEL)


def main():
    cmd = sys.argv[1]
    if cmd == 'spec':
        p = plan()
        (HERE / f'XD16_{LABEL}.json').write_text(json.dumps(p, indent=1), encoding='utf-8')
        d = json.loads((HERE / f'XD15_{X15.H01}-spec.json').read_text(encoding='utf-8'))
        d['label'] = LABEL
        d['command'][2:] = [Path(__file__).as_posix(), 'run', (HERE / f'XD16_{LABEL}.json').as_posix()]
        d['env'] = dict(d['env'], VP_TEST_HOST=HOST)
        d['purpose'] = (d['purpose'].replace(X15.H01, LABEL).replace(X15.HOST82, HOST)
                        .replace('placeholder za-mh-82: re-point to the real label', 'za-mh-83, the Herba grant host'))
        (HERE / f'XD16_{LABEL}-spec.json').write_text(json.dumps(d, indent=1), encoding='utf-8')
        print(HERE / f'XD16_{LABEL}-spec.json')
    elif cmd == 'dry':
        import XD8_titan_scale3 as T3
        d = Path('D:/Games/Paldea/temp/xd/xd16-dry') / LABEL
        shutil.rmtree(d, ignore_errors=True)
        ov = d / 'data' / 'mods' / 'test-overlay' / 'romfs'
        ov.mkdir(parents=True)
        pin = json.loads(Path('D:/Games/Paldea/shared-build/current.json').read_text(encoding='utf-8'))
        (d / 'vp-shared.json').write_text(json.dumps({'pin': pin, 'candidates': {'entry': str(T3.xd_group())}}))
        try:
            st = XD.overlay(plan()[XD.KEY], str(ov))
            print(LABEL, {k: st.get(k) for k in ('titan_scale', 'titan_files', 'herba')})
        finally:
            shutil.rmtree(d, ignore_errors=True)
    elif cmd == 'check':
        print(json.dumps(XD.static(json.loads(Path(sys.argv[2]).read_text(encoding='utf-8-sig')))))
    else:
        status = XD.run(sys.argv[2])
        if status:
            raise SystemExit(status)
        log = (XD.QA / LABEL / 'game.log').read_text(encoding='utf-8', errors='replace')
        XD.require('[tf-open] resolved gift 2709' in log, 'no "[tf-open] resolved gift 2709": cmd 25 did not resolve')
        print('herba: [tf-open] resolved gift 2709')


if __name__ == '__main__':
    main()
