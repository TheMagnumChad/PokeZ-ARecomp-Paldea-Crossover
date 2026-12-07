"""VQ105: VH_POST_BATTLE=5 = rev 4 (stock order talk -> DEX flag -> 16 -> hop) with the stand point at talk distance
from where Nemona really is when the hop runs: her spawner (2519.6, 27.4, -729.3).

Why (vhn-202ta4r3 f10300): rev 4 hop landed (position report x 2525.6), the player faces west, and only Nemona's head
shows straight ahead ~6 u away behind the player's own model: by the time the hop runs (after her talk and 16) she
stands at her spawner, not at the battle-end point (2522.6) that rev 1-4 assumed. 201tv f10300 agrees: from
(2521.1, -726.3) facing south the spawner is 3 u ahead and 1.5 u to the left, where she stands in that frame.
Stand: (2521.1, 27.505, -729.3), heading -90 (west, at her): the opening's own talk spot (VQ95 'arrival is 1.5 u').
Not checked natively: her facing there (no stock command turns an NPC), that 1.5 u does not clip at the hop.
"""
import VQ_post_battle4 as rev4

STAND = ['2521.100', '27.505', '-729.300', '-90.00']
LABEL = rev4.LABEL


def vh_merge(overlay_romfs, event, require, ek5_romfs):
    old = rev4.STAND
    rev4.STAND = STAND
    try:
        info = rev4.vh_merge(overlay_romfs, event, require, ek5_romfs)
    finally:
        rev4.STAND = old
    require(info['result']['stand'] == STAND, 'VQ105: stand not applied')
    return info
