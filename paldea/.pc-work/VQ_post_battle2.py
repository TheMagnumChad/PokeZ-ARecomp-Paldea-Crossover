"""VQ99: the teaser's after-battle, done the stock way (opt-in VH_POST_BATTLE=2; replaces VQ95's VQ_post_battle, which
the user rejected: a 72-character SV line squeezed into the overhead bark bubble, the player hopped onto Nemona).

What stock does (measured, D:/Games/Paldea/temp/vq/talk_scan99.py + bubble_len99.py on stock Z-A data):
  * post-battle story talk runs from the battle-result row itself (trigger_trainer_battle_global, kind 12): 221 stock
    rows play the scene and move the player in the same row; most common shapes (61 hop, 22 event, 16 '1', ...) x67 and
    (22, 16, 107, 61, 46) x24. Our talk is EK5's own talk command 3 (normal dialogue window + name plate, the same command
    that shows "Nemona / Over here!" at f3000), with the SV lines already in the pld_ek bank.
  * the overhead bubble (npc_talk_data entry field s2) holds short barks: 1,402 stock bubble lines, longest line 39
    characters, 2 lines with explicit breaks in 1,216 of them. 204 stock rows have NO force fallback (no entry matches
    -> no bubble), e.g. npc_kitekure_01 (flag_condition op 2 / op 1).
Fix:
  talk(): one new pld_ek message, Nemona's SV lines for this moment, no new text: common_0090_rival_07a (the win talk,
     "Look at you, winning your first battle ever! ...") + page break + common_0090_rival_22 ("I'll show you the ropes
     before I take you to the academy. Come with me!"), each with SV's own line breaks and speaker tags. The page break
     is copied from EK5's own 07a__p2 composition (07a + 08), per language. Skipped SV lines: rival_08 (asks for the
     second battle the teaser does not have), the Clavell / Pokedex beats (Clavell is not at the court).
  bubble(): Nemona's npc_talk_data row keeps its one entry ("Over here!") but its condition becomes flag_condition op 2
     on PLD_EK_S1_NEMONA_RESULT (stock no-fallback shape): before the battle the bubble is as now, after it there is none.
  result(): each Nemona win row (EK5 ALL_BTL, kind 12) gets, after its flags: 61 hop to STAND, 3 talk (the new message),
     8 PLD_EK_S1_DEX_0090 TRUE (EK5's own flag for "after rival_22": talking to her again replays rival_22 alone, not
     the second battle), 16 '1' (stock order 61 -> scene -> 16).
  STAND: 200tar1 showed the VQ95 point (2522.6, -729.3) is where Nemona ends the battle (models overlapped there, while
     91fxs2 without the hop ends ~1.5 u apart). Z-A battles are real-time, so her end point is not her spawner; STAND is
     3 u off the line through both candidate points (her spawner 2519.6 and 2522.6), on the midpoint x: >= 3.35 u from
     either, heading 180 = facing -z, toward her (VQ95 convention: forward = (sin yaw, cos yaw)).
Not checked natively: talk command 3 inside a kind-12 result row (stock uses 22 there; 3 is proven in our kind-1/10
rows), that the +z side is open court, the no-overlap itself (proof = the end frame f10300 of the next run).
"""
import json
from pathlib import Path

LABEL = 'msg_pld_ek_vq_nemona_win'
WIN, ONE_MORE, WIN_P2, COME = 'common_0090_rival_07a', 'common_0090_rival_08', 'common_0090_rival_07a__p2', 'common_0090_rival_22'
DEX = 'PLD_EK_S1_DEX_0090'
STAND = ['2521.100', '27.505', '-726.300', '180.00']


def _units(m, label):
    u, f = m.get(label)
    u = tuple(u)
    while u and u[-1] == 0:
        u = u[:-1]
    return u, f


def talk(ek, bank, langs, require):
    from W17_msg import Msg, write_dat, write_tbl
    out = {}
    for lang in langs:
        stem = f'ik_message/dat/{lang}/script/{bank}'
        old = Msg(ek[stem + '.dat'], ek[stem + '.tbl'])
        require(LABEL not in old.labels, f'VQ99: {lang} bank already has {LABEL}')
        win, flags = _units(old, f'msg_{bank}_{WIN}')
        more, _ = _units(old, f'msg_{bank}_{ONE_MORE}')
        p2, _ = _units(old, f'msg_{bank}_{WIN_P2}')
        come, _ = _units(old, f'msg_{bank}_{COME}')
        require(p2[len(p2) - len(more):] == more, f'VQ99: {lang} 07a__p2 does not end with rival_08')
        head = p2[:len(p2) - len(more)]                     # 07a with its voice end dropped + EK5's page break
        require(len(head) > len(win) // 2 and head[:len(win) // 2] == win[:len(win) // 2], f'VQ99: {lang} 07a__p2 head')
        line = head + come + (0,)
        ek[stem + '.dat'] = write_dat([*old.lines, (line, flags)])
        ek[stem + '.tbl'] = write_tbl([*old.labels, LABEL, old.max_label])
        check = Msg(ek[stem + '.dat'], ek[stem + '.tbl'])
        require(tuple(check.get(LABEL)[0]) == line and check.lines[:-1] == old.lines, f'VQ99: {lang} bank readback')
        out[lang] = len(line)
    return out


def bubble(ek, event, require):
    import W6C_flat as flat
    from W9_flat import Buf
    t = ek[event.w.NPC_TALK]
    buf = Buf(t)
    (index, at), = [(i, a) for i, a in enumerate(flat._rows(t)) if buf.string(buf.table(a).field_at(0)) == event.NEMONA]
    row = flat._wtable(buf, at, 12)
    entry, = row['s1']['_vt']
    require(entry['s0']['_vt'][0]['s0']['_vt'][0]['s0'] == 'force_condition', 'VQ99: Nemona idle row is not force-only')
    entry['s0'] = {'_vt': [{'s0': {'_vt': [{'s0': 'flag_condition', 's1': {'_s': 'I', 'v': 2},
                                            's2': {'_vs': [event.RESULT]}}]}}]}
    revised = flat.append(t, [], replace_rows={index: row})
    require(flat.row_tree(revised, index) == row, 'VQ99: Nemona talk row failed readback')
    ek[event.w.NPC_TALK] = revised
    return {'row': index, 'bubble': 'only while PLD_EK_S1_NEMONA_RESULT is off'}


def result(result_bin, event, require):
    T = event.T
    rows = T.rows(result_bin)
    hit = 0
    for r in rows:
        if r['kind'] == 12 and r['params'] and r['params'][0] in event.ALL_BTL:
            for b in r['branches']:
                for g in b['cmds']:
                    require(not any(c['code'] in (3, 61) for c in g), 'VQ99: Nemona win row already talks or hops')
                    g += [event.cmd(61, *STAND), event.cmd(3, event.NEMONA, event.BANK, LABEL, '1'),
                          event.cmd(8, DEX, 'TRUE'), event.cmd(16, '1')]
            hit += 1
    require(hit == len(event.ALL_BTL), f'VQ99: Nemona win rows found {hit}, want {len(event.ALL_BTL)}')
    stock = T.rows(event.w._za(event.w.L['result']))
    n = len(stock)
    require(rows[:n] == stock, 'VQ99: stock result rows differ')
    out = T.append(event.w._za(event.w.L['result']), rows[n:])
    require(T.rows(out) == rows, 'VQ99: result table readback')
    return out, {'stand': STAND, 'rows': hit, 'cmds': [61, 3, 8, 16]}


def vh_merge(overlay_romfs, event, require, ek5_romfs):
    """VH overlay() hook (VH_POST_BATTLE=2): patch this run's copies only (frozen base and shared build untouched)."""
    from W17_dex import ZA_LANGS
    root = Path(overlay_romfs)
    trig = root / 'ik_event/bin/trigger/map/trigger_map_t2.bin'
    require(trig.is_file() and DEX.encode() in trig.read_bytes(), f'VQ99: {DEX} is not an EK5 flag in this overlay')
    names = [event.w.NPC_TALK] + [f'ik_message/dat/{lang}/script/{event.BANK}{ext}' for lang in ZA_LANGS
                                  for ext in ('.dat', '.tbl')]
    ek = {n: (root / n).read_bytes() for n in names}
    info = {'talk': talk(ek, event.BANK, ZA_LANGS, require), 'bubble': bubble(ek, event, require)}
    rk = event.w.L['result']
    src = root / rk if (root / rk).is_file() else Path(ek5_romfs) / rk
    require(src.is_file(), f'VQ99: no result table at {src}')
    ek[rk], info['result'] = result(src.read_bytes(), event, require)
    info['result_source'] = str(src)
    for n, body in ek.items():
        t = root / n
        t.parent.mkdir(parents=True, exist_ok=True)
        if t.exists():
            t.unlink()                     # members are copies (VQ_fresh.install), never links into the store
        with open(t, 'xb') as f:
            f.write(body)
        require(t.read_bytes() == body, f'VQ99: {n} readback')
    info['members'] = sorted(ek)
    return info


if __name__ == '__main__':                 # static self-check on a scratch copy of the frozen base overlay
    import shutil
    import sys
    import tempfile
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    base = Path(sys.argv[1] if len(sys.argv) > 1 else
                'D:/Games/Paldea/pc-agent-20261114/private/vp-overlays/vhn-g-9c6487f908/romfs')
    ek5 = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    import VH_nemona as VH

    def require(ok, msg):
        if not ok:
            raise SystemExit(msg)
    ev = VH.event()
    tmp = Path(tempfile.mkdtemp(prefix='vqpb2-'))
    try:
        for rel in ['ik_event', 'ik_message']:
            shutil.copytree(base / rel, tmp / rel)
        info = vh_merge(tmp, ev, require, ek5 or tmp)
        from W17_msg import Msg
        p = tmp / f'ik_message/dat/English/script/{ev.BANK}'
        u, _ = Msg((p.with_suffix('.dat')).read_bytes(), (p.with_suffix('.tbl')).read_bytes()).get(LABEL)
        text = ''.join(chr(c) if 32 <= c < 0xd800 else '/' if c in (10, 0xe07f) else '' for c in u)
        print(json.dumps({k: v for k, v in info.items() if k != 'members'})[:900])
        print('English:', text.encode('ascii', 'replace').decode())
    finally:
        shutil.rmtree(tmp)
