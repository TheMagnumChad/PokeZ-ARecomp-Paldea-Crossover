"""VQ79: one-line score per QA run (offline): what the lead checked by eye.

  arrived    'no' when every [vk] interval after the travel (f3700+) is a loading/tip screen (<= 4 passes and < 60
             draws a frame: the stuck-load signature of 73s3 / 90f / 90g2); else yes (+ VY v1's last-capture rule)
  planes     VY_planes_detect2 plane frames
  farapart   '... too far apart to move' lines (skinning sessions beyond the 128 MB transform-feedback mirror)
  gmemout    'outside the gmem window' lines (compute uniform buffers read as zero)
  xfb        mh-75 LOG_XFB_READS: frames with outside / unwritten sessions, [xfbread] lines ('-' when not logged)
  drawn      battle Pokemon drawn: 'no' when skinning sessions were outside the mirror in battle (> 100 frames in a
             10 s mirror summary after f12000) AND the guest import exceeds 4,095 MB (app memory - 64 > 4095): the
             heap fallback cannot reach past 4 GB before mh-75 (XP); mirror off (90m1) sends every session there. On mh-75 hosts with LOG_XFB_READS the [xfbsess]
             outside/unwritten counts decide instead. An image check (Sprigatito green mass in the centre band) was
             tried and dropped: Leafage particles and the post-battle field make it fire on invisible runs.
  won        VQ_save_result (save flags + prize)
  fps        min / median of the [vk] intervals in f12100-16000 (battle)
Validated on: drawn 84a, 84b, 90g, 90gs, 75a, 62c; invisible 89q, 90r, 86xu1, 82f, 36e, 83a, 90m1 (by eye, lead + VQ);
stuck on the travel load: 73s3, 90f, 90g2.
usage: VQ_run_score.py [--delta N] [--any-class] LABEL [LABEL ...]   (VQ96: class=FULL|PARTIAL from unique 04_01/05_01
collision chunks; fps is withheld for PARTIAL unless --any-class)
         (VQ93: --delta = WF site-start shift, e.g. -6600: battle
window and mirror check move by N, the arrival check starts at the site ready frame 2700)
"""
import re
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import VY_planes_detect2 as P2  # noqa: E402

QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')
VK = re.compile(r'^\[vk\] t=([\d.]+) frame (\d+) ([\d.]+) fps max \d+ms level \S+ \((\d+) draws, \d+ skipped, (\d+) passes')
MIRROR = re.compile(r'^\[vk\] transform feedback mirror: (\d+) frames in the last')
XS = re.compile(r'^\[xfbsess\] frame \d+: mirror \d+ heap \d+ outside (\d+) unwritten (\d+)')


def score(label, delta=0, any_class=False):
    arrive_at = 3700 + delta if 3700 + delta > 0 else 2700
    d = QA / label
    log = (d / 'game.log').read_text(encoding='utf-8', errors='replace').splitlines()
    iv, prev, frame, mirror_battle = [], None, 0, 0
    far = gmem = xs_out = xs_unw = xreads = 0
    xs_seen = False
    for ln in log:
        m = VK.match(ln)
        if m:
            t, frame = float(m[1]), int(m[2])
            if prev:
                n = max(float(m[3]) * (t - prev), 1.0)
                iv.append((frame, float(m[3]), int(m[4]) / n, int(m[5]) / n))
            prev = t
            continue
        if 'too far apart to move' in ln:
            far += 1
        elif 'outside the gmem window' in ln:
            gmem += 1
        elif ln.startswith('[xfbread]'):
            xreads += 1
        elif ln.startswith('[xfbsess]'):
            xs_seen = True
            mm = XS.match(ln)
            if mm:
                xs_out += int(mm[1]) > 0
                xs_unw += int(mm[2]) > 0
        else:
            mm = MIRROR.match(ln)
            if mm and frame >= 12000 + delta:
                mirror_battle = max(mirror_battle, int(mm[1]))
    app = re.search(r'reported application memory: 0x([0-9a-f]+)', '\n'.join(log[:4000]))
    app_mb = int(app[1], 16) >> 20 if app else 0
    gl = next((ln for ln in log if ln.startswith('[gamelib] ')), '')       # VQ86: the library the game really loaded
    glm = re.search(r'private/([^/]+)/data', gl.replace(chr(92), '/'))
    lib = {'unified-za-host-01': 'stock'}.get(glm[1], glm[1]) if glm else '?'
    devlost = sum(1 for ln in log if 'device lost' in ln)               # VQ90: XP's GFAST watch item (no log line exists for flicker)
    reads = d / 'romfs-reads.log'                                         # VQ86: court tile 04_01 (~895 = whole tile)
    tiles = reads.read_text(encoding='utf-8', errors='replace').count('p1c0401_terrain') if reads.is_file() else -1
    import VQ_load_class as LC                                            # VQ96: class from unique chunks per tile
    cls, got = LC.tile_class(reads.read_text(encoding='utf-8', errors='replace')) if reads.is_file() else ('?', {})
    after = [x for x in iv if x[0] >= arrive_at]
    arrived = bool(after) and any(not (p <= 4 and dr < 60) for _, _, dr, p in after) and P2.V1.arrived(d)
    stuck = bool(after) and all(p <= 4 and dr < 60 for _, _, dr, p in after)     # VQ91: hung on the travel load
    verdict, hits = P2.run(d) if arrived else ('NOT-ARRIVED', [])
    if xs_seen:
        drawn = 'no' if xs_out + xs_unw > 0 else 'yes'
    else:
        # (mirror never placed: LARECOMP_VK_XFB_MIRROR=0 logs nothing when set by env; AMD logs 'mirror off')
        mirror_off = not any(ln.startswith('[vk] transform feedback mirror at') for ln in log)
        drawn = 'no' if (mirror_battle > 100 or mirror_off) and app_mb - 64 > 4095 else 'yes'
    if not arrived:
        drawn = '-'
    try:
        import VQ_save_result
        won = VQ_save_result.report(d)['won']
    except Exception as e:                      # (no save / not a VH run)
        won = f'? {type(e).__name__}'
    bat = [f for fr, f, _, _ in iv if 12100 + delta <= fr < 16000 + delta]
    fps = f'{min(bat):.0f}/{st.median(bat):.0f}' if bat else '-'
    if cls != 'FULL' and bat and not any_class:          # VQ96: a frame rate is only comparable within one class
        fps = 'withheld (not FULL; --any-class prints it)'
    return (f'{label}: class={cls}(0401 {got.get("0401", "?")}/895, 0501 {got.get("0501", "?")}/222) lib={lib} court0401={tiles} devlost={devlost} arrived={"yes" if arrived else "no"} load={"STUCK" if stuck else "ok"} planes={len(hits)} farapart={far} gmemout={gmem} '
            f'xfb={f"out{xs_out}/unw{xs_unw}/reads{xreads}" if xs_seen else "-"} drawn={drawn} '
            f'(mirror-out {mirror_battle} f/10s, app {app_mb} MB) won={won} fps={fps}')


if __name__ == '__main__':
    args = sys.argv[1:]
    d = int(args[args.index('--delta') + 1]) if '--delta' in args else 0
    anyc = '--any-class' in args
    args = [a for i, a in enumerate(args) if a not in ('--delta', '--any-class') and (i == 0 or args[i - 1] != '--delta')]
    for lab in args:
        try:
            print(score(lab, d, anyc), flush=True)
        except Exception as e:
            print(f'{lab}: ERROR {type(e).__name__} {e}', flush=True)
