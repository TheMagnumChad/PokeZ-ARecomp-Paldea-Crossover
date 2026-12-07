"""VQ101: VH_POST_BATTLE=3 = VQ_post_battle2 with the player landing IN FRONT of Nemona, facing her.

Why (vhn-201tar1 f10300): the hop to (2521.1, -726.3) landed (game position report x 2521.1) and the models stood apart,
but Nemona stood side-on. Reading of that frame: the minimap arrow + view cone point south (heading 180 = -z = south),
Nemona is ahead-left of the player looking screen-left = EAST. Her battle-end point is the old VQ95 stand (2522.6,
-729.3): 200tar1's hop put the player exactly on her there, and 201tar1 places her 1.5 u east / 3 u south of the player,
the same point. So she ends the battle at ~(2522.6, -729.3) facing east (+x: the player's x grows toward her side).
No stock command turns an NPC in a result row (stock result rows: 22 event -> 61 hop -> 87 [yaw, ~0.5 s] camera reset;
the event script does the staging; cmd 3's stock form ['none', bank, label, '4'] has no facing parameter), so the
player lands 3 u east of her, on open court (201tar1 f10300: court continues past the centre circle on that side),
heading -90 = facing west, at her.
Not checked natively: her facing on other runs (Z-A battles are real-time), that 3 u east is clear of her collision.
"""
import VQ_post_battle2 as base

STAND = ['2525.600', '27.505', '-729.300', '-90.00']
LABEL = base.LABEL


def vh_merge(overlay_romfs, event, require, ek5_romfs):
    old = base.STAND
    base.STAND = STAND
    try:
        return base.vh_merge(overlay_romfs, event, require, ek5_romfs)
    finally:
        base.STAND = old
