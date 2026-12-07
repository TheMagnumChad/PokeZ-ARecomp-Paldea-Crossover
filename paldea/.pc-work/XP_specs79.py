"""XP round 5: does the idle clip decide Nemona's missing right shorts half + shoes (75a f13600/f13900)?
Missing pieces are exactly the vertices skinned to joints with index >= 90 (left_foot 90, left_toe 91, right_leg_01..
right_drscloth 94-99); every piece still drawn uses joints <= 89. The idle's .tracm/.traef only touch eye UVs and
no_blink_bool, so partner files are not the cause and no partner layer is built.
  79x : 75a + xp-idle-301 (rel-03 idle cut to 301 f, helper tracks still fixed)
  79y : 75a + vy16-pg-02 (pg-02 idle + look-at, the 67u pair) on the same planes-free setup
Usage: XP_specs79.py build"""
import sys
from LEAD_clone_vh import clone
assert sys.argv[1:] == ['build'], __doc__
print(clone('75a', '79x', 'XP 79x: 75a (rel-03, court scenery removed, planes-free) + xp-idle-301 (rel-03 idle cut to 301 frames). '
            'Check f13600/f13900: are both shorts halves and both shoes present?', add=['xp-idle-301/xp-idle-301.json']))
print(clone('75a', '79y', 'XP 79y: 75a + vy16-pg-02 (pg-02 idle + look-at, as 67u). Check f13600/f13900: both shorts halves '
            'and both shoes present? If 79y is complete and 79x not, the 801-frame idle is not the reason; the fixed tracks are.',
            add=['vy16-pg-02/vy16-pg-02.json']))
