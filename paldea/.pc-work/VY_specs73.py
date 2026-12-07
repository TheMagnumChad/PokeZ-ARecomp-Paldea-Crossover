"""VY round 73: one-change terrain variants on the vhn-72g env (LEAD_clone_vh.clone; preflight with VY_preflight.py)."""
from LEAD_clone_vh import clone

if __name__ == '__main__':
    print(clone('72g', '73a', 'VY 73a far sea: 72g + ONLY vy24-seabed (opaque floor under the open-sea Water plane, y -2). '
                'Expect: teal water to the horizon, no straight cut one tile out, sea stacks standing in water.',
                add=['vy24-seabed/vy24-seabed.json']))
    print(clone('72g', '73b', 'VY 73b cliff streaks: 72g with vy14 ground replaced by vy23-boxuv (same island fix + side-projected UVs '
                'on faces steeper than ~53 deg, tiles 0401/0501/0402/0502). Expect: rock/grass on steep faces at true scale, no '
                'vertical streaks; texture seams where top and side projection meet.',
                drop=['vq-vy14-variants.json|ground'], add=['vy23-boxuv/vy23-boxuv.json']))
    print(clone('72g', '73c', 'VY 73c dark cliffs: 72g + ONLY vy13-env (W11 BC3 light profile bound to p1_wrlv: neutral ambient '
                'instead of Z-A master blue). Expect: lighter, less teal rock and sand; sky/fog unchanged.',
                add=['vy13-overlay/vq-vy13-variants.json|env']))
