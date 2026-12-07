"""XU: general W24 throw post-step (the Nemona fix, XU_nemona_throw.py, for every converted SV trainer). NOT mounted.

Per pack with a v3-retimed ballthrow01 (pack-manifest v3.throw without 'kept'):
  * toss: SV throws that toss the ball first (hand-height peak before the wind-up, then a trough) restart the retime at
    that trough, so Z-A's 81-frame clip begins with the big wind-up; release stays on the host release frame.
    Packs without a toss keep W24's start (release - 2 x host release).
  * face file: a pack .tracm whose frame count differs from the 81-frame body clip is retimed with the same time map.
SV source: every clip the converter could have used (body controller, the class's own cc_base sets, the SV fallback
personality sets; cc_base clips re-baked onto the character rig with the converter's own cached baked()) is retimed the
W24 way; the one that reproduces the shipped ballthrow01 byte for byte is the source. None reproduces -> reported, untouched.

    XU_throw_poststep.py dry [CHARS_DIR] --release N          -> report D:/Games/Paldea/temp/xu/throw-poststep-report.json
    XU_throw_poststep.py write CHARS_DIR OUT_DIR --release N  -> the rollout layer: OUT_DIR/romfs + OUT_DIR/<name>.json
N = clip frame the game lets go of the ball (vhn-86xu1 measured ~55; confirm with vhn-88xu3). Per pack: throw re-timed
with XU_throw_map (release pose on N, wind-up after any toss, 1x), its face file on the same map, every event file =
host state events clamped + SV sound timing where the SV clip has a .traef (else clamped).
"""
import hashlib, json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W24_secondary as S  # noqa: E402
import RP_svface as R  # noqa: E402
import XU_nemona_throw as X  # noqa: E402

CHARS = X.PRIV / 'w24/chars3g-full-02'
SV_ROOT = X.PRIV / 'w24/sv-root/chara'
REPORT = Path('D:/Games/Paldea/temp/xu/throw-poststep-report.json')
TOSS_MIN = 0.15          # m: toss peak above the trough after it (real tosses 0.23-0.40; tr1001's 0.085 bump is not one; XU_toss_plot.py)


def _cands(man):
    """(label, clip path, baked?) for every SV ballthrow01 the converter could have used: the pack's SV body
    controller, the class's own motion_cc_base sets (JY merge), then every SV fallback personality set (OS)."""
    import W24_convert2 as C2
    acts = C2.sv_action('01020_ballthrow01')
    ctrls = [('body', (man.get('motion') or {}).get('sv_body'))]
    try:
        v = C2.keys()[man['key']]['variant']
        ctrls += [('own_set', m) for m in v['body_motion'] if m.endswith('.tracn') and '/motion_cc_base/' in m]
    except KeyError:
        pass
    ctrls += [(f'fallback {d}', f'chara/motion_cc_base/{d}/{d}.tracn') for d in sorted(set(C2.SV_FALLBACK_SET.values()))]
    seen = set()
    for label, c in ctrls:
        if not c:
            continue
        clips = C2.controller_clips('sv', c)
        hit = next((clips[a]['tranm'] for a in acts if a in clips and 'tranm' in clips[a]), None)
        if hit and hit not in seen:
            seen.add(hit)
            yield label, hit, '/motion_cc_base/' in c


def sv_source(man, pack, th):
    """(label, clip path, pre-retime bytes on the character rig) proven by re-running W24's retime on it and getting
    the shipped ballthrow01 byte for byte; None when no candidate reproduces it."""
    import W24_convert2 as C2
    rr = pack / 'romfs'
    skl = next(rr.glob('ik_chara/model_uq/*/*.trskl')).read_bytes()
    shipped = next(rr.glob('ik_chara/motion_uq/*/*_ballthrow01.tranm')).read_bytes()
    rig, crig = S.rig_of(skl), C2.rig_from_bytes(skl)
    cc = None
    for label, clip, bake in _cands(man):
        if bake:
            cc = cc or C2.rig_from_model('sv', 'chara/model_cc_base/model/cc_base.trmdl')
            raw = C2.baked(cc, crig, clip, 'sv', 'svcc')
        else:
            raw = (SV_ROOT.parent / clip).read_bytes()
        S.MAX_SPEEDUP = 2.0
        if S.retime(rig, raw, th['target_frames'], th['target_release'])[0] == shipped:
            return label, clip, raw
    return None


def toss_start(rig, raw, rel):
    """Trough frame after a toss, or None when the clip has no toss before the wind-up."""
    if rel < 30:
        return None
    y = X.hand_y(rig, raw)
    start, toss = X.post_toss_start(rig, raw, rel)
    return start if y[toss] - y[start] >= TOSS_MIN and start > toss else None


def svc_actions(slot):
    import W24_convert2 as C2
    return C2.sv_action(slot)


def sv_event_clips(man):
    """{SV action: {ext: path}} in the converter's precedence: the class's own cc_base sets over the body
    controller (JY merge), the SV fallback personality set only for actions neither has (OS)."""
    import W24_convert2 as C2
    body = (man.get('motion') or {}).get('sv_body')
    clips = {a: dict(v) for a, v in C2.controller_clips('sv', body).items()} if body else {}
    try:
        v = C2.keys()[man['key']]['variant']
        for m in v['body_motion']:
            if m.endswith('.tracn') and '/motion_cc_base/' in m and m != body:
                for a, x in C2.controller_clips('sv', m).items():
                    clips.setdefault(a, {}).update(x)
    except KeyError:
        pass
    if (man.get('clips') or {}).get('sv_fallback'):
        sex = (man.get('sex') or 'f')[0]
        d = C2.SV_FALLBACK_SET.get(f'adl_{sex}')
        for a, x in C2.controller_clips('sv', f'chara/motion_cc_base/{d}/{d}.tracn').items():
            clips.setdefault(a, x)
    return clips


def fix_pack(pack, release):
    man = json.loads((pack / 'pack-manifest.json').read_text())
    th = (man.get('v3') or {}).get('throw')
    if not th or th.get('kept'):
        return None
    rr = pack / 'romfs'
    tm = next(rr.glob('ik_chara/motion_uq/*/*_ballthrow01.tranm'))
    tc = tm.with_suffix('.tracm')
    row = {'pack': pack.name, 'tranm': tm.relative_to(rr).as_posix()}
    src = sv_source(man, pack, th)
    if src is None:
        return {**row, 'status': 'no SV source reproduces the shipped throw'}
    row['source'], row['sv_clip'] = src[0], src[1]
    rig = S.rig_of(next(rr.glob('ik_chara/model_uq/*/*.trskl')).read_bytes())
    sv = src[2]
    n, _, _, rel, _ = S.release_frame(rig, sv)
    import XU_throw_map as TM
    import XU_nemona_events as EV
    import XU_nemona_slots as NS
    import XU_slot_audit as SA
    out, files = {}, {}
    # throw body: release pose on the clip frame the game lets go (XU_throw_map), wind-up after any toss
    ov = TM.OVERRIDES.get(pack.name, {})
    p = TM.plan(rig, sv, release, toss_start(rig, sv, rel), hand=ov.get('hand', 'right_hand'), mode=ov.get('mode', 'map'))
    files[row['tranm']] = TM.resample(rig, sv, p)
    clip_k, sv_k = TM.knots(p)
    out.update(throw={k: p[k] for k in ('start', 'rel_pose', 'n_out')}, toss_skipped=p['start'] > th['start'])
    # face file of the throw: same map
    if tc.exists():
        try:
            frames = R.tracm_load(tc.read_bytes()).f[0].f[1]
        except Exception as e:                      # face file the codec can't read: report, leave it alone
            frames = f'unreadable ({type(e).__name__})'
        out['tracm_frames'] = frames
        if isinstance(frames, int):
            files[tc.relative_to(rr).as_posix()] = X.retime_tracm(tc.read_bytes(), clip_k, sv_k, p['n_out'])
    # event files: host state events clamped + SV sound timing where the SV clip has a .traef, else clamped
    svc = sv_event_clips(man)
    sv_timed, clamped = [], []
    for te in sorted(tm.parent.glob('*.traef')):
        clip = te.with_suffix('.tranm')
        if not clip.exists():
            continue
        slot = te.stem.split('_', 2)[-1]
        is_throw = slot.endswith('_ballthrow01')
        n_clip = p['n_out'] if is_throw else int(S._anim(clip.read_bytes()).frames)
        raw = te.read_bytes()
        hit = next((svc[x] for x in svc_actions(slot) if x in svc), {})
        sv_t, sv_m = hit.get('traef'), hit.get('tranm')
        same_clip = is_throw or (sv_m and (SV_ROOT.parent / sv_m).exists() and
                                 int(S._anim((SV_ROOT.parent / sv_m).read_bytes()).frames) == n_clip)
        if sv_t and same_clip and (SV_ROOT.parent / sv_t).exists():   # host-filled slots (e.g. Mega) keep host events
            files[te.relative_to(rr).as_posix()], _ = EV.build_one(
                raw, (SV_ROOT.parent / sv_t).read_bytes(), n_clip, (sv_k, clip_k) if is_throw else None)
            sv_timed.append(slot)
        elif SA.traef_end(raw) > n_clip:
            files[te.relative_to(rr).as_posix()] = NS.clamp(raw, n_clip)
            clamped.append(slot)
    out['traef_sv_timed'], out['traef_clamped'] = sv_timed, clamped
    return {**row, **out, 'status': 'fix' if files else 'ok', 'files': files}


def run(chars, release):
    rows = []
    for pack in sorted(p.parent for p in chars.glob('*/pack-manifest.json')):
        try:
            r = fix_pack(pack, release)
        except Exception as e:
            r = {'pack': pack.name, 'status': f'error {type(e).__name__}: {e}'[:200]}
        if r:
            rows.append(r)
    return rows


if __name__ == '__main__':
    argv = sys.argv[1:]
    release = None
    if '--release' in argv:
        i = argv.index('--release')
        release = int(argv[i + 1])
        del argv[i:i + 2]
    mode, *args = argv or ['']
    if mode not in ('dry', 'write') or release is None:
        raise SystemExit(__doc__ + '\n--release N is required (the clip frame the game lets go of the ball; vhn-88xu3)')
    chars = Path(args[0]) if args else CHARS
    rows = run(chars, release)
    summ = {s: sum(1 for r in rows if r['status'].split()[0] == s.split()[0]) for s in ('fix', 'ok', 'no', 'error')}
    from collections import Counter
    summ['release_frame'] = release
    summ['by_source'] = dict(Counter(r.get('source', '-').split()[0] for r in rows))
    summ['toss_skipped'] = sum(1 for r in rows if r.get('toss_skipped'))
    summ['tracm_retimed'] = sum(1 for r in rows if any(k.endswith('.tracm') for k in r.get('files', {})))
    summ['traef_sv_timed_files'] = sum(len(r.get('traef_sv_timed', [])) for r in rows)
    summ['traef_clamped_files'] = sum(len(r.get('traef_clamped', [])) for r in rows)
    summ['files'] = sum(len(r.get('files', {})) for r in rows)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps({'chars': chars.as_posix(), 'summary': summ,
                                  'rows': [{k: v for k, v in r.items() if k != 'files'} |
                                           {'files': sorted(r.get('files', {}))} for r in rows]}, indent=1))
    print(json.dumps(summ), REPORT.as_posix())
    if mode == 'write':
        out = Path(args[1])
        if out.exists():
            raise SystemExit(f'{out} exists; refusing')
        files = {}
        for r in rows:
            for rel, data in r.get('files', {}).items():
                (out / 'romfs' / rel).parent.mkdir(parents=True, exist_ok=True)
                (out / 'romfs' / rel).write_bytes(data)
                files[rel] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
        (out / f'{out.name}.json').write_text(json.dumps({'source': f'XU_throw_poststep.py --release {release} on {chars.name}',
                                                          'files': files}, indent=1))
        print(out.as_posix(), len(files))
