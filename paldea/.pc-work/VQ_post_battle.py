"""VQ95: the teaser's after-battle fix (opt-in VH_POST_BATTLE=1; hook: VQ_patches/VH_post_battle.patch, next seal).

Cause (91fy f16000-16900):
  1. "Over here!" again: Nemona's npc_talk_data row (UJ3_opening.set_idle) has ONE entry, force_condition -> the idle
     bubble msg_pld_ek_uj3_nemona_idle (SV common_0090_rival_00 "Over here!"). Nothing ties it to the result flag, so the
     proximity bubble comes back the moment the battle ends.
  2. Player clipped into her: our kind-12 win row only sets flags. Every stock story win row (trigger_trainer_battle_global:
     221 rows use it) ends with command 16 ['1'] + command 61 [x, y, z, heading] = fade + same-map hop to a stand point;
     ours has no hop, so the player stays at the battle-start point about 1 u from her.
Fix:
  bubble(): Nemona's row gets a FIRST entry [flag_condition on PLD_EK_S1_NEMONA_RESULT] -> new bubble label
     msg_pld_ek_vq_nemona_after = SV common_0090_rival_22 ("I'll show you the ropes before I take you to the academy.
     Come with me!"), plain text like UJ3's idle line; the old force entry stays second (first match wins, as in stock
     rows such as npc_main_rival_m). Op 1 = flag on, the same vocabulary as EK5 on()/off().
  hop(): each Nemona win row (EK5 ALL_BTL, kind 12) gets command 16 ['1'] + command 61 to STAND_U units in front of her
     (COURT_STAND for the teaser; stand_point() derives it from a spawner transform for EK5's own placements), so both
     face each other at conversation distance instead of overlapping.
  COURT_STAND: the teaser Nemona stands where SV's 0090 notification is, (2519.6, 27.4, -729.3); the proven arrival point
     (2521.1, 27.505, -729.3) is 1.5 u east of her (talk_close: 'arrival is 1.5 u'), so the stand point is 3 u east,
     heading -90 (EK5's proven talk geometry: player east of the NPC, yaw -90, faces her).
SV at that moment (Violet common_0090): rival_07a/07b (win line), rival_08 (one more battle), Clavell stops her, the
Pokedex app, Clavell leaves, then rival_19-22 and she leads the player off ("Come with me!"). No "Over here!" afterwards.
Not checked natively: that flag_condition accepts our W7 flag in npc_talk_data (it does in trigger tables), the hop
floor height (her spawner Y, the flat court), and the exact SV stand distance (3 u is an estimate from the frames).
"""
import json
import math
import struct
from pathlib import Path

AFTER_LABEL = 'msg_pld_ek_vq_nemona_after'
SV_LINE = 'common_0090_rival_22'
STAND_U = 3.0
COURT_STAND = ['2522.600', '27.505', '-729.300', '-90.00']


def bubble(files, event, require):
    from QQ_idle import plain_line
    from W17_dex import ZA_LANGS
    from W17_msg import Msg, write_dat, write_tbl
    import W6C_flat as flat
    from W9_flat import Buf

    ek = files[event.MOD]
    talk = ek[event.w.NPC_TALK]
    buf = Buf(talk)
    (index, at), = [(i, a) for i, a in enumerate(flat._rows(talk)) if buf.string(buf.table(a).field_at(0)) == event.NEMONA]
    row = flat._wtable(buf, at, 12)
    entry, = row['s1']['_vt']
    require(entry['s0']['_vt'][0]['s0']['_vt'][0]['s0'] == 'force_condition', 'VQ95: Nemona idle row is not force-only')
    after = json.loads(json.dumps(entry))
    after['s0'] = {'_vt': [{'s0': {'_vt': [{'s0': 'flag_condition', 's1': {'_s': 'I', 'v': 1},
                                             's2': {'_vs': [event.RESULT]}}]}}]}
    after['s2']['_vt'][0].update(s0=AFTER_LABEL, s1=event.BANK)
    row['s1']['_vt'] = [after, entry]
    revised = flat.append(talk, [], replace_rows={index: row})
    require(flat.row_tree(revised, index) == row, 'VQ95: Nemona talk row failed readback')
    ek[event.w.NPC_TALK] = revised
    source = f'msg_{event.BANK}_{SV_LINE}'
    for lang in ZA_LANGS:
        stem = f'ik_message/dat/{lang}/script/{event.BANK}'
        old = Msg(ek[stem + '.dat'], ek[stem + '.tbl'])
        require(AFTER_LABEL not in old.labels, f'VQ95: {lang} bank already has {AFTER_LABEL}')
        units, flags = old.get(source)
        line = plain_line(units, lang) + (0,)
        ek[stem + '.dat'] = write_dat([*old.lines, (line, flags)])
        ek[stem + '.tbl'] = write_tbl([*old.labels, AFTER_LABEL, old.max_label])
        check = Msg(ek[stem + '.dat'], ek[stem + '.tbl'])
        require(check.get(AFTER_LABEL) == (line, flags) and check.lines[:-1] == old.lines, f'VQ95: {lang} bank readback')
    return {'label': AFTER_LABEL, 'source': source, 'row': index}


def stand_point(transform_bin, event):
    import W6C_build as w
    value = w.Schema(w._za(w.L['transform'] + '.bfbs')).decode(transform_bin)
    spawner = next(n[1] for n in event.NPCS if n[0] == event.NEMONA)
    hits = {(r['Position']['X'], r['Position']['Y'], r['Position']['Z'], r['Rotation']['Y'])
            for g in value['values'] for r in g['root'] if r['Name'] == spawner}
    (x, y, z, yaw), = hits
    f32 = lambda v: struct.unpack('<f', struct.pack('<f', v))[0]   # noqa: E731
    a = math.radians(yaw)
    heading = (yaw + 180.0 + 180.0) % 360.0 - 180.0
    return [f'{f32(x + STAND_U * math.sin(a)):.3f}', f'{f32(y):.3f}', f'{f32(z + STAND_U * math.cos(a)):.3f}', f'{heading:.2f}']


def hop(result_bin, land, event, require):
    import W6C_build as w  # noqa: F401  (EK5's trigger codec is event.T)
    T = event.T
    rows = T.rows(result_bin)
    hit = 0
    for r in rows:
        if r['kind'] == 12 and r['params'] and r['params'][0] in event.ALL_BTL:
            for b in r['branches']:
                for g in b['cmds']:
                    require(not any(c['code'] == 61 for c in g), 'VQ95: Nemona win row already hops')
                    g += [event.cmd(16, '1'), event.cmd(61, *land)]
            hit += 1
    require(hit == len(event.ALL_BTL), f'VQ95: Nemona win rows found {hit}, want {len(event.ALL_BTL)}')
    stock = T.rows(event.w._za(event.w.L['result']))
    n = len(stock)
    require(rows[:n] == stock, 'VQ95: stock result rows differ')
    out = T.append(event.w._za(event.w.L['result']), rows[n:])
    require(T.rows(out) == rows, 'VQ95: result table readback')
    return out, {'stand': land, 'rows': hit}


def vh_merge(overlay_romfs, event, require, ek5_romfs):
    """VH overlay() hook (VH_POST_BATTLE=1): patch this run's copies; the frozen base and the shared build stay as they are.
    ek5_romfs = the run's own mounted EK5 mod (data/mods/ek5/romfs: the pinned shared-build store, which differs from
    the ek5-tf21 stage dir), where the trainer-battle result table comes from when the base overlay has none."""
    root = Path(overlay_romfs)
    names = [event.w.NPC_TALK] + [f'ik_message/dat/{lang}/script/{event.BANK}{ext}'
                                  for lang in _langs() for ext in ('.dat', '.tbl')]
    ek = {n: (root / n).read_bytes() for n in names}
    info = {'bubble': bubble({event.MOD: ek}, event, require)}
    rk = event.w.L['result']
    src = root / rk if (root / rk).is_file() else Path(ek5_romfs) / rk
    require(src.is_file(), f'VQ95: no result table at {src}')
    out, info['hop'] = hop(src.read_bytes(), COURT_STAND, event, require)
    info['result_source'] = str(src)
    ek[rk] = out
    for n, body in ek.items():
        t = root / n
        t.parent.mkdir(parents=True, exist_ok=True)
        if t.exists():
            t.unlink()                     # members are copies (VQ_fresh.install), never links into the store
        with open(t, 'xb') as f:
            f.write(body)
        require(t.read_bytes() == body, f'VQ95: {n} readback')
    info['members'] = sorted(ek)
    return info


def _langs():
    from W17_dex import ZA_LANGS
    return ZA_LANGS
