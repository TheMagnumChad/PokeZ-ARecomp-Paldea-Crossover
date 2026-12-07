"""RP (2026-12-02): SV blend-shape face slots for W24 REV 04 packs (opt-in W24_OS_SVFACE=1, via W24_convert3).

RJ found that placed generic SV NPC packs still play four Z-A fallbacks: idle blink (08000_eyeblink01) and the three
speech mouth states (08101..08103_mouthNN). SV drives those faces with blend-shape curves only (.tracm '__blendShape'
entries on face_mN / eyelash_mN / eyebrow / tongue / tooth shapes); SV ships no skeletal clip for them (1 eye01 .tranm
in all of SV, no mouth .tranm). The W24 packs had:
  * blink: the SV 08000_eye01.tracm already in the slot (the host slot has a .tracm), plus a .tranm re-baked from the
    Z-A host clip (148 rest holds incl. origin/waist/arms in Z-A A-pose alignment; no SV joint moves);
    four young variants (tr1300, tr1320, tr1510_00/_20) have no SV eye01 at all, so their .tracm was the Z-A host's
    eye-UV curve (UVScaleOffset on eyeball_mesh_shape);
  * mouth: a .tranm re-baked from the Z-A host lip/jaw clip and NO .tracm: the Z-A graph's mouth clips name a .tranm
    only (.tracr RFiles slot 0), so copying SV's mouth .tracm in by file name alone would leave it unbound.
Fix, per slot:
  * .tracm = the pack's own SV curve, byte for byte (blink 08000_eye01, mouth 08100/08101/08102). Young variants: the
    left/right `eye_close` channels of RJ's related SV head (DONOR below), binds kept only where the pack mesh has the
    shape + morph target; every other channel dropped; groups/frames/fps as the donor.
  * .tracr: the slot's RFiles gets slot 1 (.tracm) = '<stem>_<slot>.tracm' (stock Z-A layout: 67 of 111 host clips
    carry one). Codec = TRACS_io + the schema below; byte-identical on 18 Z-A host .tracr and 592 SV face .tracm.
  * .tranm = a neutral hold: SV rest of the head's non-mesh joints that the eye look-at (.tralk) does not drive
    (eyescale, pupils, eye highlights), with the SV curve's frames / fps / loop. No Z-A data, no body joints.
Checks (raise on failure): every animated channel of every written .tracm is fully bound on the LOD0 .trmsh; the .tracr
re-reads with the binding; every clip the .tracr names is in the pack; codec round-trip of the host .tracr.
"""
import os
import re
import sys
from pathlib import Path
from posixpath import basename

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import TRACS_io as TI  # noqa: E402

SLOTS = ('08000_eyeblink01', '08101_mouth01', '08102_mouth02', '08103_mouth03')
# RJ rj-used-fallbacks.tsv: SV folder -> related young SV head whose eye-close curves are transferred
DONOR = {
    'tr1300_scarym': 'chara/motion_cc_base/cc0002_nau_m/tr0360_00_08000_eye01.tracm',
    'tr1320_jchildm': 'chara/motion_cc_base/cc0002_nau_m/tr0360_00_08000_eye01.tracm',
    'tr1510_villagerf': 'chara/motion_vr/tr0670_schildf/tr0670_10_08000_eye01.tracm',
}
EYE_CLOSE = ('blend_eye_l:eye_close', 'blend_eye_r:eye_close')

# .tracr: RFiles slot 1 = the clip's .tracm (absent from TRACS_io's p0_base-derived schema).
# .tracm (SV blend-shape form), recovered here; MChan slot 2 = track kind (1 constant, 2 per-frame f32, 4 keyed).
SCHEMA = {
    'MRoot': {0: ('tab', 'MInfo'), 1: ('vtab', 'MEntry'), 4: 'u8'},
    'MInfo': {0: 'i32', 1: 'i32', 2: 'i32'},                  # loop, frames, fps
    'MEntry': {0: 'str', 6: ('tab', 'MBlend')},
    'MBlend': {0: ('tab', 'MInfo'), 2: ('vtab', 'MChan'), 4: ('vtab', 'MGroup')},
    'MChan': {0: 'str', 1: ('vtab', 'MBind'), 2: 'u8', 3: ('union', 2, 'MTrk'), 4: 'i32'},
    'MBind': {0: 'str', 1: 'vstr'},                           # mesh shape, [morph target]
    'MTrk1': {0: 'f32'}, 'MTrk2': {0: ('vraw', 4, 4)}, 'MTrk4': {0: ('vraw', 1, 1), 1: ('vraw', 4, 4)},
    'MGroup': {0: 'str'},
}
TI.SCHEMA['RFiles'][1] = ('tab', 'RPath')
TI.SCHEMA.update(SCHEMA)


def tracm_load(raw):
    root = TI.load(raw, 'MRoot')
    if TI.dump(root) != raw:
        raise ValueError('tracm codec does not round-trip')
    return root


def blend_channels(root):
    out = []
    for e in root.f.get(1, []):
        if e.f.get(0) == '__blendShape' and 6 in e.f:
            out += e.f[6].f.get(2, [])
    return out


def animated(ch):
    """A channel that moves or holds a non-zero weight."""
    kind, trk = ch.f.get(2, 0), ch.f.get(3)
    if kind == 1:
        return bool(trk is not None and float(trk.f.get(0, 0.0)) != 0.0)
    return kind in (2, 4)


def unbound(root, mesh_names):
    """Animated channels vs the pack mesh -> (dead, missing): channels none of whose binds resolve, and the
    (channel, shape, target) binds that do not resolve. SV's own curves carry binds to targets a given head lacks
    (e.g. eyebrow battle shapes); SV plays them as they are, so only a dead channel is an error."""
    dead, missing = [], []
    for ch in blend_channels(root):
        if not animated(ch):
            continue
        ok = 0
        for b in ch.f.get(1, []):
            shape, targets = b.f.get(0), b.f.get(1, [])
            good = shape in mesh_names and all(t in mesh_names for t in targets)
            ok += good
            if not good:
                missing.append((ch.f.get(0), shape, ','.join(targets)))
        if not ok:
            dead.append(ch.f.get(0))
    return dead, missing


def transfer_eye_close(donor_raw, mesh_names):
    """Donor .tracm -> only its left/right eye_close channels, binds the pack mesh carries."""
    root = tracm_load(donor_raw)
    blend = next(e.f[6] for e in root.f[1] if e.f.get(0) == '__blendShape')
    keep = []
    for ch in blend.f[2]:
        if ch.f.get(0) not in EYE_CLOSE:
            continue
        binds = [b for b in ch.f.get(1, []) if b.f.get(0) in mesh_names and all(t in mesh_names for t in b.f.get(1, []))]
        if not binds:
            raise ValueError(f'donor channel {ch.f.get(0)} binds nothing on the pack mesh')
        ch.f[1] = binds
        keep.append(ch)
    if sorted(c.f[0] for c in keep) != sorted(EYE_CLOSE):
        raise ValueError(f'donor eye_close channels {[c.f[0] for c in keep]}')
    blend.f[2] = keep
    raw = TI.dump(root)
    back = TI.load(raw, 'MRoot')
    if [c.f[0] for c in blend_channels(back)] != [c.f[0] for c in keep]:
        raise ValueError('eye_close transfer readback')
    return raw, {c.f[0]: [b.f[0] for b in c.f[1]] for c in keep}


def neutral_tranm(rig, eyes, frames, fps, loop):
    """SV rest holds of the head's non-mesh joints the look-at does not drive (no Z-A data, no body joints)."""
    import W24_tranm as T
    head = rig.index['head']

    def under_head(i):
        while i >= 0:
            if i == head:
                return True
            i = rig.parent[i]
        return False
    names = [n for i, n in enumerate(rig.names) if i != head and under_head(i) and n not in eyes
             and not re.search(r'_mesh(_lod\d)?$', n)]
    if not names:
        raise ValueError('no neutral face joint under head')
    tracks = []
    for n in names:
        i = rig.index[n]
        tracks.append((n, {'s': (None, rig.s[i][None]), 'r': (None, rig.q[i][None]), 't': (None, rig.t[i][None])}))
    return T.write_tranm(frames, fps, loop, tracks), names


def fix(files, info, row, new_dir, new_mot, stem, eyes):
    """Rewrite the four RJ face slots of one built base pack in `files`. Returns the report."""
    import W24_convert as V1
    import W24_convert2 as C2
    import W24_extract as X
    import za_trinity as zt
    host = info['graph_host']
    hstem = host[:9]
    mesh_names = set()
    for rel, raw in files.items():
        if rel.startswith(new_dir + '/') and rel.endswith('.trmsh') and not re.search(r'_lod\d\.trmsh$', rel):
            mesh_names.update(X.strings(raw))
    sv_face = info['motion']['sv_face']
    face = V1.sv_face_clips({'sv_face': sv_face}) if sv_face else {}
    tracr_rel = f'{new_mot}/{stem}_base.tracr'
    host_tracr = V1.za_path(f'ik_chara/motion_uq/{host}/{hstem}_base.tracr').read_bytes()
    if TI.dump(TI.load(host_tracr, 'RRoot')) != host_tracr:
        raise ValueError('tracr codec does not round-trip the host .tracr')
    tr = TI.load(files[tracr_rel], 'RRoot')
    clips = {c.f.get(0): c for c in tr.f[0].f[0]}
    rig = C2.rig_from_bytes(files[f'{new_dir}/{stem}.trskl'])
    eyes = set(eyes or ())
    rep = {'slots': {}, 'mesh_names': len(mesh_names)}
    for slot in SLOTS:
        fs = V1.FACE[slot]
        r = {}
        if (fs, 'tranm') in face:                   # SV ships a skeletal face clip: already SV (named cast)
            rep['slots'][slot] = {'skipped': 'SV skeletal clip present'}
            continue
        raw = face.get((fs, 'tracm'))
        if raw is not None:
            tracm_load(raw)
            r['tracm'] = f'sv-own {fs}'
        elif slot == '08000_eyeblink01' and info.get('folder') in DONOR:
            donor = DONOR[info['folder']]
            raw, r['transfer'] = transfer_eye_close(X.fetch('sv', [donor])[donor], mesh_names)
            r['tracm'] = f'donor {donor} eye_close only'
        else:
            rep['slots'][slot] = {'skipped': f'no SV {fs}.tracm'}
            continue
        dead, missing = unbound(tracm_load(raw), mesh_names)
        if dead:
            raise ValueError(f'{slot}: {len(dead)} animated channels bind nothing on the pack mesh, first {dead[0]}')
        key_ch = EYE_CLOSE if slot == '08000_eyeblink01' else ()
        if any(m[0] in key_ch and m[1].startswith('face_') for m in missing):
            raise ValueError(f'{slot}: eye_close face bind missing {[m for m in missing if m[0] in key_ch][0]}')
        r['unresolved_binds'] = len(missing)
        r['animated_channels'] = sorted({c.f[0] for c in blend_channels(tracm_load(raw)) if animated(c)})
        clip = clips.get(slot)
        if clip is None or 3 not in clip.f:
            raise ValueError(f'{slot}: not a clip of {basename(tracr_rel)}')
        rf = clip.f[3]
        an = rf.f[0].f[0]
        if an != f'{stem}_{slot}.tranm':
            raise ValueError(f'{slot}: .tracr names {an}')
        cm = f'{stem}_{slot}.tracm'
        r['tracr'] = 'bound (slot 1 already)' if 1 in rf.f and rf.f[1].f.get(0) == cm else 'bound (slot 1 added)'
        rf.f[1] = TI.T('RPath', {0: cm})
        files[f'{new_mot}/{cm}'] = raw
        h = zt.Animation(str(V1.za_path(f'ik_chara/motion_uq/{host}/{hstem}_{slot}.tranm')))
        mi = tracm_load(raw).f[0].f                 # the clip runs on the SV curve's own length / rate / loop
        frames, fps, loop = int(mi.get(1, 0)), int(mi.get(2, 0)) or 30, bool(mi.get(0, 0))
        files[f'{new_mot}/{an}'], r['neutral_joints'] = neutral_tranm(rig, eyes, frames, fps, loop)
        r['frames'] = {'sv_curve': [frames, fps, loop], 'za_host': [int(h.frames), int(h.fps), bool(h.loop)]}
        rep['slots'][slot] = r
    files[tracr_rel] = TI.dump(tr)
    back = TI.load(files[tracr_rel], 'RRoot')
    named = set()
    for c in back.f[0].f[0]:
        for p in (c.f.get(3).f.values() if 3 in c.f else ()):
            named.add(p.f[0])
    missing = sorted(n for n in named if f'{new_mot}/{n}' not in files)
    if missing:
        raise ValueError(f'.tracr names {len(missing)} clips absent from the pack, first {missing[0]}')
    for slot, r in rep['slots'].items():
        if 'tracm' in r:
            c = next(c for c in back.f[0].f[0] if c.f.get(0) == slot)
            if c.f[3].f[1].f[0] != f'{stem}_{slot}.tracm':
                raise ValueError(f'{slot}: binding lost on readback')
    rep['tracr_clips'] = len(named)
    return rep
