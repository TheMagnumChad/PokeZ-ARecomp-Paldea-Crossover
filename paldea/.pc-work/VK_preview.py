"""VK: previews of w18-vk-881-03 (stage files exactly as packaged) -> D:/Games/Paldea/temp/vk/

  stills   compare_{front,side,threequarter,shell_close}.png : VK -03 | VJ -02 | Z-A Blastoise | Z-A Dewpider
  strip    walk_stop_{side,threequarter}.png : walk -> stop sequence (881 walk01 loop, then defaultwait01) with
           root travel (accelerate, walk 1.6 m/s, stop in 0.2 s, settle), the water_slosh pendulum simulated
           (VK spring stand-in: verlet tip, stiffness to the animated pose, drag, gravity, angle limit = the
           .trssp's 0.2 rad), linear-blend skinning with the stage skeleton, bubble UV scroll and ripple scroll
           at the .tracm rates. Labels show time and the water tilt.
  fixes    fix_{rleg_side_L,rleg_side_R,rleg_back,shell_above_rleg_L,shell_above_rleg_R}.png :
           original | VJ -01 | VK -03 (body textures; coordinator's two defects)
The spring here is a stand-in for Z-A's solver (W24_springsim style); native frames decide.
Run: D:/Games/Paldea/tools/vj-uv/venv/Scripts/python.exe -I VK_preview.py [stills|strip|fixes]...
"""
import json
import sys
from pathlib import Path

TK = r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit'
sys.path.insert(0, TK + r'\source')
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw
import za_trinity as zt
import VJ_preview as VP
import VJ_render as R
import VK_render as KR
import W24_tranm as T

OUT = Path(r'D:\Games\Paldea\temp\vk')
MODS = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12\mods')
STAGE = MODS / 'w18-vk-881-03' / 'romfs/ik_pokemon/data/pm0881/pm0881_00_00'
SRC = MODS / 'w12-sv-pokemon' / 'romfs/ik_pokemon/data/pm0881/pm0881_00_00'
ZA = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12\za-root\ik_pokemon\data')
STEM = 'pm0881_00_00'
GLASS = {'tint': (0.67, 0.77, 0.84), 'a_face': 0.10, 'a_edge': 0.55, 'spec': 0.9, 'refract_px': 12.0}
TILT = 0.20
STIFF, DRAG, GRAV = 0.12, 0.35, 9.8 * 0.35        # W24_springsim stand-in constants
RISE = 0.55 / 60.0                                 # bubble tiles per frame (VK_build.BUBBLE_RISE at 60 fps)


def bntx(p):
    return VP.bntx(p)


def stage_meshes(rare=False):
    parts = zt.read_meshes(str(STAGE / (STEM + '.trmsh')))
    tx = lambda n: bntx(STAGE / ('%s_%s.bntx' % (STEM, n)))  # noqa: E731
    ao = tx('body_a_ao')[..., 0]
    out = []
    for s in parts:
        base = {'P': np.asarray(s.attrs['POSITION'], np.float64), 'N': np.asarray(s.attrs['NORMAL'])[:, :3],
                'UV': s.attrs['TEXCOORD_0'], 'tri': s.indices.reshape(-1, 3), 'T': s.attrs['TANGENT'],
                'J': np.asarray(s.attrs['JOINTS']).astype(int), 'Wt': np.asarray(s.attrs['WEIGHTS']), 'mat': s.material}
        if s.material == 'body_a_00':
            base.update(tex=tx('body_a_rare_alb' if rare else 'body_a_alb'), ao=ao, nrm=tx('body_a_nrm')[..., :2])
        elif s.material == 'tank_glass':
            base.update(tex=np.ones((4, 4, 4), np.float32), glass=dict(GLASS))
        elif s.material == 'tank_water':
            base.update(tex=tx('water_rare_alb' if rare else 'water_alb'), ao=ao, nrm=tx('water_nrm')[..., :2],
                        nrm_so=(8.0, 8.0, 0.0, 0.0), spec=0.6)
        elif s.material == 'tank_bubbles':
            base.update(tex=tx('bubbles_alb'), alpha_test=0.5, so=(1.0, 1.0, 0.0, 0.0), unlit_mul=1.0)
        out.append(base)
    return out


def dewpider():
    """Stock Dewpider: IkCharacter parts as VJ_preview does, FresnelEffect parts (its water bubble) as glass."""
    model = zt.Model(str(ZA / 'pm0751/pm0751_00_00/pm0751_00_00.trmdl'))
    out = []
    for s in model.submeshes:
        mat = model.materials.get(s.material)
        if mat is None:
            continue
        m = {'P': s.attrs['POSITION'], 'N': s.attrs['NORMAL'], 'UV': s.attrs.get('TEXCOORD_0'), 'tri': s.indices.reshape(-1, 3)}
        if mat.shader == 'FresnelEffect':
            m.update(tex=np.ones((4, 4, 4), np.float32), glass=dict(GLASS))
            out.append(m)
            continue
        if mat.shader != 'IkCharacter' or m['UV'] is None:
            continue
        img = zt.baked_base_color(mat)
        if img is None:
            continue
        so = np.array(mat.vec4.get('UVScaleOffset', (1, 1, 0, 0)), np.float32)
        m['UV'] = m['UV'] * so[:2] + so[2:4]
        m['tex'] = np.asarray(img.convert('RGBA'), np.float32) / 255.0
        nm = mat.texture('NormalMap')
        if nm and Path(nm).is_file() and s.attrs.get('TANGENT') is not None and 'white' not in nm and 'black' not in nm:
            m['nrm'] = bntx(nm)[..., :2]
            m['T'] = s.attrs['TANGENT']
        out.append(m)
    return out


def label(img, text):
    im = Image.fromarray(img)
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, im.width, 22], fill=(255, 255, 255))
    dr.text((6, 5), text, fill=(20, 20, 20))
    return np.asarray(im)


def framing(meshes, yaw, pitch, zoom, tgt):
    P = np.concatenate([m['P'] for m in meshes])
    lo, hi = P.min(0), P.max(0)
    target = None if tgt is None else lo + (hi - lo) * np.array(tgt)
    return R.camera_for(P, yaw, pitch, zoom=zoom, target=target, radius=np.linalg.norm(hi - lo) / 2)


VIEWS = {'front': (0, 12, 1.45, None), 'side': (90, 8, 1.4, None), 'threequarter': (40, 22, 1.35, None),
         'shell_close': (125, 35, 2.1, (0.5, 0.75, 0.4))}


def stills():
    sets = [('VK -03 (glass tank, stage)', stage_meshes()), ('VJ -02 (opaque water plates)', VP.mesh881_water()),
            ('Z-A Blastoise pm0009', VP.ref_meshes()), ('Z-A Dewpider pm0751 (glass bubble)', dewpider())]
    for v, (yaw, pitch, zoom, tgt) in VIEWS.items():
        row = []
        for name, ms in sets:
            cam = framing(ms, yaw, pitch, zoom, tgt if 'VK' in name or 'VJ' in name else None)
            row.append(label(KR.render(ms, cam, size=(700, 700)), name))
        Image.fromarray(np.concatenate(row, 1)).save(OUT / ('compare_%s.png' % v))
        print('still', v, flush=True)
    rare = stage_meshes(rare=True)
    img = KR.render(rare, framing(rare, 40, 22, 1.35, None), size=(700, 700))
    Image.fromarray(label(img, 'VK -03 rare')).save(OUT / 'compare_rare_threequarter.png')


# ------------------------------------------------------------------ walk -> stop with the slosh pendulum
def from_to(a, b):
    a = a / np.linalg.norm(a)
    b = b / np.linalg.norm(b)
    c = np.cross(a, b)
    d = float(np.dot(a, b))
    q = np.array([c[0], c[1], c[2], 1.0 + d])
    return q / np.linalg.norm(q)


def qmat(q):
    return zt.trs_matrix((0, 0, 0), tuple(q), (1, 1, 1))[:3, :3]


def sequence():
    """Per frame: local t/q for every node (walk loop -> wait), root travel, frame tags."""
    sk = zt.Skeleton(str(STAGE / (STEM + '.trskl')))
    rig = T.Rig(sk)
    walk = zt.Animation(str(SRC / (STEM + '_00030_walk01_loop.tranm')))
    wait = zt.Animation(str(SRC / (STEM + '_00000_defaultwait01_loop.tranm')))
    nw, nr = int(walk.frames), int(wait.frames)
    lw, qw = T.evaluate(rig, walk, nw)
    lr, qr = T.evaluate(rig, wait, nr)
    pre, walkf, blend, settle = 20, 100, 12, 70
    frames = []
    v, s = 0.0, 0.0
    V = 1.6
    for f in range(pre + walkf + settle):
        if f < pre:
            lt, lq, phase = lr[f % nr], qr[f % nr], 'idle'
            v = 0.0
        elif f < pre + walkf:
            k = f - pre
            lt, lq, phase = lw[k % nw], qw[k % nw], 'walk'
            v = min(V, v + V / 15)                      # accelerate over 0.25 s
        else:
            k = f - pre - walkf
            a = min(1.0, k / blend)
            lt = lw[(walkf + k) % nw] * (1 - a) + lr[k % nr] * a
            q1, q2 = qw[(walkf + k) % nw], qr[k % nr]
            q2 = np.where((q1 * q2).sum(-1, keepdims=True) < 0, -q2, q2)
            lq = q1 * (1 - a) + q2 * a
            lq /= np.linalg.norm(lq, axis=-1, keepdims=True)
            phase = 'stop' if k < blend else 'settle'
            v = max(0.0, v - V / 12)                    # stop in 0.2 s
        s += v / 60.0
        frames.append((lt.copy(), lq.copy(), s, phase))
    return sk, rig, frames


def simulate(sk, rig, frames):
    j0 = sk.index['water_slosh']
    root = sk.index['origin']
    cur = prev = None
    out = []
    for lt, lq, s, phase in frames:
        lt = lt.copy()
        lt[root] = lt[root] + np.array([0.0, 0.0, s])
        wt, wq = rig.world(lt[None], lq[None])
        wt, wq = wt[0], wq[0]
        head = wt[j0]
        tdir = T.qrot(wq[j0][None], np.array([[1.0, 0, 0]]))[0]
        target = head + tdir
        if cur is None:
            cur = prev = target.copy()
        vel = (cur - prev) * (1 - DRAG)
        nxt = cur + vel + (target - cur) * STIFF + np.array([0, -GRAV / 3600.0, 0])     # dt = 1/60
        d = nxt - head
        d /= np.linalg.norm(d)
        ang = np.arccos(np.clip(np.dot(d, tdir), -1, 1))
        if ang > TILT:                                   # the .trssp angle limit
            ax = np.cross(tdir, d)
            ax /= np.linalg.norm(ax) + 1e-12
            d = qmat(np.r_[ax * np.sin(TILT / 2), np.cos(TILT / 2)]) @ tdir
        nxt = head + d
        prev, cur = cur, nxt
        dq = from_to(tdir, d)
        wq2 = wq.copy()
        wq2[j0] = T.qmul(dq[None], wq[j0][None])[0]
        # children of water_slosh (the end joint) follow
        for i in rig.order:
            p = rig.parent[i]
            if p == j0 or (p >= 0 and rig.parent[p] == j0):
                wq2[i] = T.qmul(wq2[p][None], lq[i][None])[0]
                wt[i] = wt[p] + T.qrot(wq2[p][None], lt[i][None])[0]
        tilt = float(np.degrees(np.arccos(np.clip(np.dot(d, tdir), -1, 1))))
        out.append((wt, wq2, s, phase, tilt))
    return out


def skin_pose(sk, meshes, wt, wq, rest_inv):
    Mw = np.zeros((len(sk.bones), 4, 4))
    for i in range(len(sk.bones)):
        Mw[i, :3, :3] = qmat(wq[i])
        Mw[i, :3, 3] = wt[i]
        Mw[i, 3, 3] = 1
    pal = np.stack([Mw[n] @ rest_inv[n] if n >= 0 else np.eye(4) for n in sk.joint_to_node])
    out = []
    for m in meshes:
        M = (pal[m['J']] * m['Wt'][..., None, None]).sum(1)          # (n,4,4)
        P = np.einsum('nij,nj->ni', M[:, :3, :3], m['P']) + M[:, :3, 3]
        N = np.einsum('nij,nj->ni', M[:, :3, :3], np.asarray(m['N'], np.float64))
        mm = dict(m)
        mm['P'], mm['N'] = P, N
        out.append(mm)
    return out


def strip():
    sk, rig, frames = sequence()
    sim = simulate(sk, rig, frames)
    meshes = stage_meshes()
    rest = sk.world_matrices()
    rest_inv = [np.linalg.inv(m) for m in rest]
    tilts = [x[4] for x in sim]
    pick = [10, 32, 60, 95, 118, 122, 126, 132, 140, 152, 170, 185]
    rep = {'tilt_deg_by_frame': [round(t, 2) for t in tilts], 'picked': pick}
    for vname, (yaw, pitch, zoom) in {'side': (90, 14, 1.15), 'threequarter': (35, 30, 1.1)}.items():
        tiles = []
        for f in pick:
            wt, wq, s, phase, tilt = sim[f]
            posed = skin_pose(sk, meshes, wt, wq, rest_inv)
            for m in posed:
                if m['mat'] == 'tank_bubbles':
                    m['so'] = (1.0, 1.0, 0.0, RISE * f)
                if m['mat'] == 'tank_water':
                    m['nrm_so'] = (8.0, 8.0, f * 0.2 / 60, f * 0.4 / 60)
            P = np.concatenate([m['P'] for m in posed])
            c = (P.min(0) + P.max(0)) / 2
            cam = R.camera_for(P, yaw, pitch, zoom=zoom, target=c, radius=2.9)
            img = KR.render(posed, cam, size=(420, 420))
            tiles.append(label(img, 'f%03d %.2fs %s tilt %.1f deg' % (f, f / 60, phase, tilt)))
            print(vname, f, flush=True)
        rows = [np.concatenate(tiles[i:i + 6], 1) for i in range(0, len(tiles), 6)]
        Image.fromarray(np.concatenate(rows, 0)).save(OUT / ('walk_stop_%s.png' % vname))
    # tilt curve
    H, W = 160, 4 * len(tilts)
    im = Image.new('RGB', (W, H), (250, 250, 250))
    dr = ImageDraw.Draw(im)
    pts = [(4 * i, H - 10 - (H - 20) * t / np.degrees(TILT)) for i, t in enumerate(tilts)]
    dr.line(pts, fill=(30, 90, 200), width=2)
    for i, (_, _, _, ph) in enumerate(frames):
        if i and ph != frames[i - 1][3]:
            dr.line([(4 * i, 0), (4 * i, H)], fill=(200, 80, 60))
            dr.text((4 * i + 3, 3), ph, fill=(200, 80, 60))
    dr.text((3, H - 14), 'water tilt (deg, top = %.1f limit)' % np.degrees(TILT), fill=(0, 0, 0))
    im.save(OUT / 'walk_stop_tilt_curve.png')
    (OUT / 'vk-preview-report.json').write_text(json.dumps(rep), encoding='utf-8')
    print('max tilt', max(tilts), flush=True)


def fixes():
    Tg = np.load(r'D:\Games\Paldea\temp\vj\vj-tangents.npy')
    K = 'D:/Games/Paldea/temp/vk/tex/'
    sets = [('original 881', VP.mesh881_old()), ('VJ -01', VP.mesh881_stage()),
            ('VK -03 body textures', VP.mesh881_new(K + 'alb.png', K + 'ao.png', K + 'nrm.png', Tg))]
    P = sets[0][1][0]['P']
    lo, hi = P.min(0), P.max(0)
    V = {'rleg_side_L': (100, 5, 3.0, (0.75, 0.25, 0.2)), 'rleg_side_R': (-100, 5, 3.0, (0.25, 0.25, 0.2)),
         'rleg_back': (180, 20, 2.4, (0.5, 0.35, 0.05)), 'shell_above_rleg_L': (110, 25, 2.6, (0.8, 0.6, 0.3)),
         'shell_above_rleg_R': (-110, 25, 2.6, (0.2, 0.6, 0.3))}
    for name, (yaw, pitch, zoom, tgt) in V.items():
        row = []
        for k, m in sets:
            cam = R.camera_for(P, yaw, pitch, zoom=zoom, target=lo + (hi - lo) * np.array(tgt),
                               radius=np.linalg.norm(hi - lo) / 2)
            row.append(label(R.render(m, cam, size=(560, 560)), k))
        Image.fromarray(np.concatenate(row, 1)).save(OUT / ('fix_%s.png' % name))
        print('fix', name, flush=True)


if __name__ == '__main__':
    todo = sys.argv[1:] or ['fixes', 'stills', 'strip']
    for t in todo:
        {'stills': stills, 'strip': strip, 'fixes': fixes}[t]()
