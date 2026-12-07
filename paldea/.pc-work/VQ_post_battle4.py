"""VQ104: VH_POST_BATTLE=4 = rev 3 (stand 3 u east of Nemona, facing west at her) with the STOCK command order.

Why (vhn-201tc2, rev 2): f9680-f10300 pure black, no window. Rev 2/3 put the hop FIRST ([61 hop, 3 talk, 8 flag, 16]):
the hop fades out, and her talk ran unseen in the black until the row ended. Stock Z-A never talks after a hop in a
battle-result row: every kind-12 row with a hop plays its scene first and hops last, e.g. (22, 16, 61) x5,
(25, 22, 16, 61) x6, (22, 8, 16, 61, 46) x3, (22, 61) x8 (temp/vq/stock-cmds101.json, trigger_trainer_battle_global).
Fix: [3 talk, 8 DEX_0090, 16 '1', 61 hop], so her three pages show in her window with the name tab on the lit court,
then the hop's own fade, warp, fade in.
Not checked natively: that cmd 3 waits for the last page before the next command (cmd 3 is proven in kind-1/10 rows,
where the window blocks), and the hop's fade length.
"""
import VQ_post_battle2 as base
import VQ_post_battle3 as rev3

STAND = rev3.STAND
LABEL = base.LABEL


def result(result_bin, event, require):
    T = event.T
    rows = T.rows(result_bin)
    hit = 0
    for r in rows:
        if r['kind'] == 12 and r['params'] and r['params'][0] in event.ALL_BTL:
            for b in r['branches']:
                for g in b['cmds']:
                    require(not any(c['code'] in (3, 61) for c in g), 'VQ104: Nemona win row already talks or hops')
                    g += [event.cmd(3, event.NEMONA, event.BANK, LABEL, '1'), event.cmd(8, base.DEX, 'TRUE'),
                          event.cmd(16, '1'), event.cmd(61, *STAND)]
            hit += 1
    require(hit == len(event.ALL_BTL), f'VQ104: Nemona win rows found {hit}, want {len(event.ALL_BTL)}')
    stock = T.rows(event.w._za(event.w.L['result']))
    n = len(stock)
    require(rows[:n] == stock, 'VQ104: stock result rows differ')
    out = T.append(event.w._za(event.w.L['result']), rows[n:])
    require(T.rows(out) == rows, 'VQ104: result table readback')
    return out, {'stand': STAND, 'rows': hit, 'cmds': [3, 8, 16, 61]}


def vh_merge(overlay_romfs, event, require, ek5_romfs):
    old = base.STAND, base.result
    base.STAND, base.result = STAND, result
    try:
        return base.vh_merge(overlay_romfs, event, require, ek5_romfs)
    finally:
        base.STAND, base.result = old
