"""WF location saves: private save fixtures parked at a test site, so a test Continues straight into its scene (no
boot travel, no dawn wait). Library entries are QA dirs `site-<name>` (save/ + receipt.json), which the runner already
accepts as `qa_save_seed`.

  WF_site_save.py --list [--runs N]                       library (+ the N newest QA runs' saved area/clock)
  WF_site_save.py --capture-from <label> --name <name> [--hour H] [--ready F] [--plan <plan.json>]
        copy <label>'s end-of-run save (the game's own autosave, e.g. right after a travel) into site-<name>;
        --hour re-times the field clock (re-signed, read back); --ready = first frame the site accepts field input
        after Continue (default 2700: unverified until a site run's captures confirm it); --plan records the
        capture plan's staging fingerprint so --use refuses a plan with different staging.
  WF_site_save.py --use <plan.json> --name <name> --cut F --keep-below K --out <new.json> --label <label>
        convert a plan by OFFSET: inputs/captures < K stay (title + Continue), K <= f < F are dropped (travel, dawn
        wait), f >= F move by (ready - F); stop/profile frames move the same; the seed becomes qa_save_seed site-<name>.
  WF_site_save.py --check                                 static self-test (no save writes)
"""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path
from struct import pack, unpack_from

QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')
TIMELINE = ('label', 'input', 'capture_frames', 'stop_frame', 'function_profile_var', 'function_profile',
            'supplied_save_seed', 'qa_save_seed', 'early_exit', 'speed', 'fail_fast_boot_s', 'stall_s')
DEFAULT_READY = 2700   # Lumiose Continue takes field input by ~1850 (vh plans open the map there); Paldea worlds load more


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def staging_fingerprint(plan):
    """sha256 of every plan key that is not timeline/seed: the staged scene a site save belongs to."""
    rest = {k: v for k, v in plan.items() if k not in TIMELINE}
    return sha(json.dumps(rest, sort_keys=True).encode())


def save_state(raw):
    import DQ_capture as dq   # (signature check, field clock, area: lead's DQ reader)
    return dq.save_state(raw)


def retime(raw, hour):
    """DQ_capture.timed_copy without its pinned-seed check: field clock -> hour:00, re-signed, read back."""
    import DQ_capture as dq
    at, seconds, play, area = dq.save_state(raw)
    body = bytearray(raw[:-32])
    for i, (old, new) in enumerate(zip(pack('<f', seconds), pack('<f', hour * 3600))):
        body[at + i] ^= old ^ new
    result = bytes(body) + dq.signature(body)
    require(dq.save_state(result) == (at, hour * 3600, play, area), 'WF: re-timed save failed readback')
    return result


def run_ok(receipt):
    """The runner's own qa_save_seed checks (run_unified_za_qa.py), so a library entry is accepted later."""
    return (receipt.get('exit_code') == 0 and receipt.get('known_host_and_game_library')
            and receipt.get('game_render_series_complete') and receipt.get('source_romfs_unchanged'))


def capture(label, name, hour=None, ready=DEFAULT_READY, plan=None):
    src, dst = QA / label, QA / f'site-{name}'
    require(len(dst.name) <= 32 and all(c.isalnum() or c == '-' for c in name) and name == name.lower(),
            f'WF: bad site name {name!r}')
    require(not dst.exists(), f'WF: {dst} exists (library entries are write-once; pick a new name)')
    receipt = json.loads((src / 'receipt.json').read_text(encoding='utf-8'))
    require(run_ok(receipt), f'WF: {label} receipt is not a clean run')
    raw = (src / 'save/save_0/main').read_bytes()
    at, clock, play, area = save_state(raw)
    out = retime(raw, hour) if hour is not None else raw
    site = {'source_label': label, 'source_main_sha256': sha(raw), 'main_sha256': sha(out), 'area': area,
            'clock_s_source': clock, 'clock_s': save_state(out)[1], 'play_s': play, 'ready_frame': ready,
            'ready_verified': False,
            'plan_staging_sha256': staging_fingerprint(json.loads(Path(plan).read_text(encoding='utf-8'))) if plan else None}
    tmp = QA / f'_wf-tmp-{name}'
    shutil.rmtree(tmp, ignore_errors=True)
    (tmp / 'save/save_0').mkdir(parents=True)
    for part in ('main', 'backup'):   # backup = main: the game falls back to it, so both hold the same site
        (tmp / 'save/save_0' / part).write_bytes(out)
    (tmp / 'receipt.json').write_text(json.dumps(dict(receipt, site_save=site), indent=2) + '\n', encoding='utf-8')
    tmp.rename(dst)
    return site


def shift_inputs(text, keep_below, cut, delta):
    out = []
    for event in text.split(','):
        frame, rest = event.split(':', 1)
        f = int(frame)
        if f < keep_below:
            out.append(event)
        elif f >= cut:
            out.append(f'{f + delta}:{rest}')
    frames = [int(e.split(':', 1)[0]) for e in out]
    require(frames == sorted(frames), 'WF: converted inputs out of order (ready frame inside the kept title inputs?)')
    return ','.join(out)


def convert(plan, name, cut, keep_below, label, site=None):
    site = site or json.loads((QA / f'site-{name}/receipt.json').read_text(encoding='utf-8'))['site_save']
    want = site.get('plan_staging_sha256')
    require(want is None or want == staging_fingerprint(plan),
            'WF: plan staging differs from the site capture (different overlay/scene); capture a new site save')
    delta = site['ready_frame'] - cut
    require(site['ready_frame'] > keep_below, 'WF: ready frame must follow the kept title inputs')
    unknown = [k for k in plan if 'frame' in k and k not in TIMELINE]
    require(not unknown, f'WF: plan has frame keys this converter does not shift: {unknown}')
    new = dict(plan, label=label)
    new['input'] = shift_inputs(plan['input'], keep_below, cut, delta)
    new['capture_frames'] = [f if f < keep_below else f + delta for f in plan['capture_frames']
                             if f < keep_below or f >= cut]
    new['stop_frame'] = plan['stop_frame'] + delta
    if 'function_profile_var' in plan:
        a, b, entry = plan['function_profile_var']
        require(a >= cut, 'WF: profile window starts before the cut')
        new['function_profile_var'] = [a + delta, b + delta, entry]
    if 'function_profile' in plan:
        a, b = plan['function_profile']['frames']
        require(a >= cut, 'WF: profile window starts before the cut')
        new['function_profile'] = dict(plan['function_profile'], frames=[a + delta, b + delta])
    new.pop('supplied_save_seed', None)
    new['qa_save_seed'] = f'site-{name}'
    new['wf_site'] = {'from_label': plan['label'], 'cut': cut, 'keep_below': keep_below, 'delta': delta}
    return new


def listing(runs):
    rows = []
    for d in sorted(QA.glob('site-*')):
        s = json.loads((d / 'receipt.json').read_text(encoding='utf-8')).get('site_save', {})
        rows.append(f"{d.name}: {s.get('area')} clock {s.get('clock_s', 0) / 3600:.2f}h ready {s.get('ready_frame')}"
                    f"{'' if s.get('ready_verified') else ' (unverified)'} from {s.get('source_label')}")
    if runs:
        recent = sorted((d for d in QA.iterdir() if (d / 'save/save_0/main').is_file() and (d / 'receipt.json').is_file()
                         and not d.name.startswith(('site-', '_'))), key=lambda d: d.stat().st_mtime, reverse=True)[:runs]
        for d in recent:
            try:
                ok = run_ok(json.loads((d / 'receipt.json').read_text(encoding='utf-8')))
                _, clock, _, area = save_state((d / 'save/save_0/main').read_bytes())
                rows.append(f'  run {d.name}: {area} clock {clock / 3600:.2f}h {"clean" if ok else "NOT clean"}')
            except (ValueError, OSError, KeyError) as e:
                rows.append(f'  run {d.name}: unreadable ({e})')
    print('\n'.join(rows) or 'no site saves yet')


def self_test():
    site = {'ready_frame': 2700, 'plan_staging_sha256': None}
    plan = {'label': 'vhn-x', 'stop_frame': 17200, 'capture_frames': [8900, 11200, 16900],
            'input': '900:A:10,1850:PLUS:10,3010:A:10,9300:STICK_LEFT:6,9324:A:8,15580:STICK_LEFT:25',
            'function_profile_var': [14000, 15400, '70009d0114'], 'supplied_save_seed': 'lumiose-open-01',
            'w6c_ingredient': {'x': 1}}
    new = convert(plan, 'beach', 9300, 1850, 'vhs-x', site)
    assert new['input'] == '900:A:10,2700:STICK_LEFT:6,2724:A:8,8980:STICK_LEFT:25', new['input']
    assert new['capture_frames'] == [4600, 10300] and new['stop_frame'] == 10600
    assert new['function_profile_var'] == [7400, 8800, '70009d0114']
    assert new['qa_save_seed'] == 'site-beach' and 'supplied_save_seed' not in new
    site['plan_staging_sha256'] = staging_fingerprint(dict(plan, w6c_ingredient={'x': 2}))
    try:
        convert(plan, 'beach', 9300, 1850, 'vhs-x', site)
        raise AssertionError('staging mismatch accepted')
    except ValueError:
        pass
    assert staging_fingerprint(plan) == staging_fingerprint(dict(plan, input='1:A:1', label='z'))
    print(json.dumps({'wf_site_save_self_test': 'passed'}))


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--runs', type=int, default=0)
    ap.add_argument('--capture-from')
    ap.add_argument('--name')
    ap.add_argument('--hour', type=int)
    ap.add_argument('--ready', type=int, default=DEFAULT_READY)
    ap.add_argument('--plan')
    ap.add_argument('--use')
    ap.add_argument('--cut', type=int)
    ap.add_argument('--keep-below', type=int)
    ap.add_argument('--out')
    ap.add_argument('--label')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args(argv)
    if a.check:
        return self_test()
    if a.list:
        return listing(a.runs)
    if a.capture_from:
        require(a.name and (a.hour is None or 0 <= a.hour <= 23), 'WF: --name (and 0..23 --hour)')
        print(json.dumps(capture(a.capture_from, a.name, a.hour, a.ready, a.plan)))
        return
    if a.use:
        require(a.name and a.cut and a.keep_below and a.out and a.label, 'WF: --use needs --name --cut --keep-below --out --label')
        out = Path(a.out)
        require(not out.exists(), f'WF: {out} exists')
        new = convert(json.loads(Path(a.use).read_text(encoding='utf-8')), a.name, a.cut, a.keep_below, a.label)
        out.write_text(json.dumps(new, indent=1) + '\n', encoding='utf-8')
        print(json.dumps({'written': str(out), 'stop_frame': new['stop_frame'], 'delta': new['wf_site']['delta']}))
        return
    ap.print_help()


if __name__ == '__main__':
    main(sys.argv[1:])
