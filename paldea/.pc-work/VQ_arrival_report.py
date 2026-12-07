"""VQ25 arrival readout of a FINISHED run dir (offline): arrived or stuck on the loading screen, player height at
arrival and at the end, and whether tile 0401/0501 ground + colliders were read before the fade ended.

Fade end = first [vk] line with > 20000 draws after the first < 5000-draw line that follows the p1_wrlv scene load (loading screen: 30-2000 draws, the beach:
26000-68000; vhn-25a2 f3943). The read log's clock (ms since its first read) is tied to [vk] t= by the
[qa-map-scene] p1_wrlv line and the first read of p1_wrlv_0.trscn (+-1 s: the gap between its two [vk] neighbours).
Reads are 'done' at the last read of each distinct file in the group (up to 180 s after the scene load).

usage: VQ_arrival_report.py RUN_DIR   (writes RUN_DIR/vq-arrival.json, prints one line)
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from VQ_terrain_report import COURT, positions, tile_ids, void_frames  # noqa: E402

VK = re.compile(r'^\[vk\] t=([\d.]+) frame (\d+) .*?\((\d+) draws')
SCENE = 'world/ik_scene/field/area/p1_wrlv_/p1_wrlv_0.trscn'


def groups(path):
    g = []
    for t in ('0401', '0501'):
        if path.startswith('field_graphic/p1/m') and 'a_sch_studio01' in path and path.split('/')[2] in tile_ids(t):
            g.append('ground')
        if path.startswith((f'field_graphic/paldea_scene/p1_{t}_terrain/', f'field_graphic/paldea_scene/p1c{t}_terrain/')):
            g.append('colliders')
        if re.search(rf'unity_output/p1_cwr{t}_', path):
            g.append('cwr_scene')
    return g


def report(run):
    run = Path(run)
    lines = run.joinpath('game.log').read_text('utf-8', errors='replace').splitlines()
    i = next((n for n, s in enumerate(lines) if s.startswith('[qa-map-scene]') and 'p1_wrlv_' in s), None)
    out = {'run': run.name}
    if i is None:
        out.update(arrived=False, why='p1_wrlv scene never loaded')
        return out
    vk = [(n, float(m[1]), int(m[2]), int(m[3])) for n, s in enumerate(lines) if (m := VK.match(s))]
    before = [v for v in vk if v[0] < i]
    after = [v for v in vk if v[0] > i]
    t_lo = before[-1][1] if before else (after[0][1] - 2 if after else 0)
    t_hi = after[0][1] if after else t_lo
    low = next((k for k, v in enumerate(after) if v[3] < 5000), None)   # the loading screen (skips the last Lumiose frame)
    fade = next((v for v in after[low:] if v[3] > 20000), None) if low is not None else None
    out['arrived'] = fade is not None
    out['fade_end'] = {'t': fade[1], 'frame': fade[2]} if fade else None
    out['loading_s'] = round(fade[1] - (t_lo + t_hi) / 2, 1) if fade else None   # p1_wrlv scene load -> fade end
    out['last_vk'] = {'t': vk[-1][1], 'frame': vk[-1][2], 'draws': vk[-1][3]} if vk else None
    rows = []
    for s in run.joinpath('romfs-reads.log').read_text('utf-8', errors='replace').splitlines():
        r = s.split()
        if len(r) >= 4 and r[3].isdigit():
            rows.append((r[0], int(r[3])))
    ms0 = next((t for p, t in rows if p == SCENE), None)
    if ms0 is not None:
        off = (t_lo + t_hi) / 2 - ms0 / 1000       # read-log seconds -> [vk] t seconds
        out['clock_error_s'] = round((t_hi - t_lo) / 2, 1)
        last = {}
        for p, t in rows:
            if t <= ms0 + 180000:
                for g in groups(p):
                    last.setdefault(g, {})[p] = t
        for g in ('ground', 'colliders', 'cwr_scene'):
            files = last.get(g, {})
            done = max(files.values()) / 1000 + off if files else None
            out[g] = {'files': len(files), 'done_t': round(done, 1) if done else None,
                      'before_fade': bool(fade and done is not None and done <= fade[1]),
                      'margin_s': round(fade[1] - done, 1) if fade and done is not None else None}
    pos = [p for p in positions(run) if p['area'] == 'PLACENAME_p1_wrlv' and p['xyz'][1] is not None]
    ys = [p['xyz'][1] for p in pos]
    out['y_arrival'], out['y_end'] = (ys[0], ys[-1]) if ys else (None, None)
    out['fell'] = (min(ys) < COURT[1] - 7) if ys else None
    out['void_frames'] = void_frames(run)        # fallback: host prepo_log keeps 400 bytes/buffer, so a seed-party
                                                 # [position] report is cut before x/y/z_coordinate
    run.joinpath('vq-arrival.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    return out


def line(o):
    if not o.get('arrived'):
        lv = o.get('last_vk') or {}
        return f"{o['run']}: STUCK on the loading screen ({o.get('why') or 'no world frame after the scene load'}; " \
               f"last f{lv.get('frame')} {lv.get('draws')} draws)"
    def g(k):
        x = o.get(k) or {}
        if not x.get('files'):
            return f'{k} none read'
        return f"{k} {'yes' if x['before_fade'] else 'NO'} ({x['margin_s']:+} s, {x['files']} files)"
    vf = o.get('void_frames') or {}
    fall = {True: 'FELL', False: 'no fall', None: 'height not logged (prepo 400-byte cut)'}[o['fell']] + (
        f"; void frames {sorted(vf)}" if vf else '; no void frames')
    return (f"{o['run']}: ARRIVED f{o['fade_end']['frame']} after {o['loading_s']} s loading | y arrival {o['y_arrival']} end {o['y_end']} ({fall}) | "
            f"read before fade (+-{o.get('clock_error_s')} s): {g('ground')}, {g('colliders')}, {g('cwr_scene')}")


if __name__ == '__main__':
    print(line(report(sys.argv[1])))
