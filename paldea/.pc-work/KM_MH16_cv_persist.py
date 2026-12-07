"""MH16 CV raid sidecar persistence (mh-17 host, cv-sidecar module): latch a raid, Save, fresh Continue, read it back.

Route: MH_smoke's AV Lumiose pair on lumiose-open-01 (play: Hotel Z exit ... Wild Zone catch, manual Save, stop 14490,
18 captures; continue: fresh Continue, Boxes, cafe travel, stop 9280, 14 captures), stock RomFS, host za-mh-17, with
ONE module switch set through the AV runner's env anchor:
  save      LARECOMP_CV_SIDECAR=clear  the first system-manager flag read from frame 4500 issues the native setter
            0x9d0114(manager, &alias0, 1) on that guest thread, exactly as a CV result command's TRUE write would;
            the setter hook must latch alias 0 (both lanes) and the scripted manual Save must bind a generation.
  continue  LARECOMP_CV_SIDECAR=1      fresh Continue on that Save; the loader hook must restore exactly alias 0.
The clear is setter-routed, not a battle win: no CV raid-win route exists yet (FA CV runs stop at admission). The
aliases and schema identity come from the FG stage stock-violet-f63169dd71-02-tf4-fg01 (cv-sidecar.json, pinned in
MH16_cv_build); its RomFS is not mounted (sidecar state does not depend on it).
Pass (save):     gate "mh-17 merged host, 1 module switches set" + "module switch LARECOMP_CV_SIDECAR=clear";
                 "[cv-sidecar] installed 1 mode=clear hooks=4/4 aliases=62 bytes=16"; "clear alias=0 ... returned=1
                 routed=1"; "staged"; "save bound save=<FNV-1a 64 of the output save_0/main> ... set=1"; no other
                 module install line; save_0/main.cvx parses (MH16_cv_build.parse_cvx), its newest generation is bound
                 to that main and holds this schema's record with only alias 0 latched.
Pass (continue): "installed 1 mode=1"; "load bound save=<FNV of the seed main> ... record=own ... set=1 bits=03 00..".
Run order: MH_mh-17-build-spec.json (compiler) -> MH_mh-smk-play-17 -> MH_mh-smk-cont-17 -> MH16_cvp-01-save ->
MH16_cvp-01-cont. modes: check (static, no game) | save | continue (lead slot).
"""
from argparse import ArgumentParser
import json
from pathlib import Path
import re
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import AV_regression as av  # noqa: E402
import MH16_cv_build as cvs  # noqa: E402
import MH_smoke as smoke  # noqa: E402

BUILD = 'mh-17'
LABELS = {'play': 'k0j', 'continue': 'k0k'}
LEGS = {'save': 'play', 'continue': 'continue'}
MODE = {'play': 'clear', 'continue': '1'}
OTHERS = re.compile(smoke.FORBIDDEN.pattern.replace(r'|cv-sidecar\] installed', '')
                    .replace(r'|mh-gate\] module switch', ''))   # this run sets one switch; the gate checks it below
require_marks = (r'|cv-sidecar\] installed', r'|mh-gate\] module switch')
assert all(m in smoke.FORBIDDEN.pattern for m in require_marks), 'MH_smoke.FORBIDDEN changed'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def cases():
    pin = smoke.host_pin(BUILD)
    c = smoke.cases(pin, BUILD, LABELS)
    return pin, c


def lines(log, kind):
    return [line for line in log.splitlines() if line.startswith(f'[cv-sidecar] {kind}')]


def log_checks(leg):
    out = av.QA / LABELS[leg]
    log = (out / 'game.log').read_text(encoding='utf-8', errors='replace')
    mode = MODE[leg]
    gate = re.findall(rf'\[mh-gate\] {BUILD} merged host, (\d+) module switches set', log)
    require(gate and all(n == '1' for n in gate) and f'[mh-gate] module switch {cvs.ENV}={mode}' in log,
            f'MH boot gate missing or reports other switches: {gate}')
    bad = sorted({m.group(0) for m in OTHERS.finditer(log)})
    require(not bad, f'another merged module ran: {bad}')
    installed = lines(log, 'installed')
    require(installed and all(line == f'[cv-sidecar] installed 1 mode={mode} hooks=4/4 aliases={cvs.ALIASES} '
                                      f'bytes={(cvs.ALIASES + 3) // 4}' for line in installed), f'install: {installed}')
    _, body = cvs.schema()
    keys = [cvs.fnv(a) for a in body['aliases']]
    main = (out / av.MAIN).read_bytes() if leg == 'play' else \
        (av.QA / LABELS['play'] / av.MAIN).read_bytes()
    main_hash = f'{cvs.file_fnv(main):016x}'
    result = {'gate_switches': [cvs.ENV], 'installed': installed[:1]}
    if leg == 'play':
        clear = lines(log, 'clear')
        require(len(clear) == 1 and re.fullmatch(r'\[cv-sidecar\] clear alias=0 frame=\d+ returned=1 routed=1', clear[0]),
                f'setter-routed latch: {clear}')
        require(lines(log, 'latch alias=0 was=0'), 'the setter hook did not latch alias 0')
        require(lines(log, 'staged'), 'the save serializer hook never staged the bitmap')
        bound = lines(log, 'save bound')
        require(bound and re.match(rf'\[cv-sidecar\] save bound save={main_hash} generation=\d+ set=1 ', bound[-1]),
                f'no generation bound to the output save {main_hash}: {bound[-2:]}')
        gens = cvs.parse_cvx((out / 'save/save_0/main.cvx').read_bytes())
        newest = max(gens, key=lambda g: g['seq'])
        own = [r for r in newest['records'] if r['schema'] == cvs.SCHEMA_SHA]
        require(f'{newest["save"]:016x}' == main_hash and len(own) == 1 and own[0]['keys'] == keys and
                own[0]['lanes'] == [3] + [0] * (len(keys) - 1), 'main.cvx newest generation does not hold alias 0')
        result.update({'clear': clear[0], 'save_bound': bound[-1], 'generations': len(gens)})
    else:
        bits = cvs.pack([3] + [0] * (len(keys) - 1)).hex()
        load = lines(log, 'load')
        require(load and any(re.fullmatch(rf'\[cv-sidecar\] load bound save={main_hash} generation=\d+ record=own '
                                          rf'other=0 imported=0 set=1 bits={bits}', line) for line in load),
                f'Continue did not restore alias 0 from the generation bound to {main_hash}: {load[:3]}')
        result.update({'load': load[:2]})
    return result


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=('check', 'save', 'continue'))
    mode = cli.parse_args().mode
    pin, c = cases()
    host_sha, stamp = smoke.stamp_of(c)
    if mode == 'check':
        cvs.check()
        for label in LABELS.values():
            require(not (av.QA / label).exists() and not (av.PRIVATE / 'runs' / label).exists(), f'{label} in use')
        print(json.dumps({'static_check': 'passed', 'host': f'za-{BUILD}' if pin else 'not built yet (stock host used '
                          'for this check only)', 'host_sha256': host_sha, 'stack_stamp': stamp, 'labels': LABELS,
                          'play_stop': c['play']['stop_frame'], 'play_captures': len(c['play']['capture_frames'])}))
        return 0
    require(pin is not None, f'Build {BUILD} (MH_{BUILD}-build-spec.json) before the persistence run')
    leg = LEGS[mode]
    original = av.native_env
    with patch.object(av, 'native_env', lambda config, data: {**original(config, data), cvs.ENV: MODE[leg]}):
        code = av.native_run(c, leg, stamp)
    if code:
        return code
    summary = {'mh16_cv_persist': mode, 'label': LABELS[leg], **log_checks(leg)}
    (av.QA / LABELS[leg] / 'mh16-cv-persist.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
