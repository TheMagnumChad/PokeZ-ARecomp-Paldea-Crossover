"""XP: per clip stem, .tranm FrameCount vs companion .tracm FrameCount and the last .traef event frame (read-only).
Usage: XP_clip_pairs.py <motion dir> [...]"""
import sys, glob, os, re, struct
import W4_ground_blend as G
for d in sys.argv[1:]:
    bad = n = 0
    for f in sorted(glob.glob(d + '/*.tranm')):
        st = f[:-6]; a = G.fb_read(open(f, 'rb').read(), 'tranm')['Info']['FrameCount']
        c = G.fb_read(open(st + '.tracm', 'rb').read(), 'tracm')['Info']['FrameCount'] if os.path.exists(st + '.tracm') else None
        n += 1
        if c is not None and c != a:
            bad += 1; print(' ', os.path.basename(st), 'tranm', a, 'tracm', c, 'traef' if os.path.exists(st + '.traef') else '')
    print(d[-70:], 'clips', n, 'tranm/tracm frame mismatches', bad)
