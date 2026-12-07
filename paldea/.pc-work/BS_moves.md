# W20 moves-02

The private cumulative overlay enables 100 additional Violet moves using stock Z-A 2.0.2 timelines, hit shapes and effect resources. It retains all 23 BO moves. Mount moves-02 by itself because both stages supply the same four real-time tables and main move table. The reference build uses Violet 4.0.0. Live battle acceptance is pending.

| Delivery method | New moves | Examples |
|---|---:|---|
| Contact strikes | 40 | High Horsepower, Aqua Cutter, Aqua Step, all five Starmobile Torque moves |
| Projectiles, beams and area attacks | 32 | Aurora Beam, Struggle Bug, Flower Trick, Torch Song |
| Self-buffs | 7 | Dragon Dance, Quiver Dance, Shift Gear |
| Status on the target | 9 | Sweet Kiss, Scary Face, Tickle |
| Multi-hit | 9 | Double Kick, Fury Swipes, Triple Dive, Twin Beam |
| Priority | 3 | Baby-Doll Eyes, Accelerock, Jet Punch |
| Field and weather | 0 | Held for field ownership, affected actors, duration, replacement and cleanup |

The new moves include the three evolved starters’ signatures. The BN source joins identify four Poco Path moves, 11 gym moves, 22 route-trainer moves and 55 raid moves, with overlap. Thirteen new identities occur in the specific W9 Paldea set, including Sweet Kiss on raid 1-1002 and the five Starmobile signatures. The W9 Titan phase matches remaining after BO still require conditional or persistent effects. Nine of BI’s 70 disabled TM moves enter this batch: Scary Face, Air Cutter, Poison Tail, Dragon Dance, Struggle Bug, High Horsepower, Smart Strike, Skitter Smack and Pounce. BO covered Petal Blizzard. TM grants and teaching, learnsets and W9 boss loadouts keep their own acceptance gates.

## Real-time adaptations

- The personal records use the Violet move’s type, damage category, power, critical rank, ailment chance, signed recoil and stat-change recipient category. The three rank entries use Z-A’s ordinary signed one-step adjustments and stock timed effects. For example, Dragon Dance retains both Attack and Speed. Scary Face uses a timed one-step Speed reduction, following native rank conventions.
- Double Kick and Twin Beam have two scheduled damaging windows. Triple Dive and Surging Strikes have three. Fury Swipes, Fury Attack, Bone Rush, Arm Thrust and Tail Slap use Comet Punch’s five scheduled contacts in both variants. Those five are fixed-count Z-A adaptations of Violet’s two-to-five-hit moves. A moving target can still leave a hit shape. The private receipt records each scheduled frame.
- The priority conversions have zero AI charge frames. Baby-Doll Eyes combines Charm’s target selection with Quick Attack’s charge and recast. Floral projectiles and other attacks still use native collision and target tracking. The real-time critical rate and on-screen behavior await the battle check.
- The visuals follow the chosen donors. Flower Trick uses Magical Leaf’s leaves, Torch Song uses Disarming Voice’s sound wave, Aqua Step uses Liquidation’s strike, and Twin Beam uses Bonemerang’s paired projectile windows. Exact signature art would need the flower burst, flaming bird, dance motion or paired eye beams respectively. A visual donor also cannot supply a missing battle rule: Sandstorm has Sand Tomb’s sand cue but still needs weather ticks, immunities and replacement; Tailwind has Gust’s cue but needs an allied-side Speed timer.

## Reproduce and inspect

Use the project’s 3.12 Python with `-B`. Run `.pc-work/BS_moves.py --reference` to build from the retained private references or compare a rebuild with every existing staged byte. The builder also accepts BO’s `--config` game-path format. Run `.pc-work/BS_check.py --check` for static readback and `.pc-work/BS_ledger.py` for the donor and gap list. Only the retained Violet reference has been checked here.

- The [private manifest](D:/Games/Paldea/pc-agent-20261114/private/w20/moves-02/overlay-manifest.json) records all 128 members, including 123 timelines, each donor and its allocated bullet and attack IDs. SHA-256 is `f83740b0c6ecfb15fbed7640dc190146f092466150d8f0ddfc0620682565b7b3`.
- The [static receipt](D:/Games/Paldea/pc-agent-20261114/private/w20/BS_checks.json) records 246 hit graphs, 158 direct stock effect resources and 186 referenced particle members. All four real-time tables preserve their stock rows and the complete BO row prefix. Each original BO timeline remained byte-identical. All 100 new timelines passed command, replacement, child-bullet and attack readback.
- The [decision ledger](D:/Games/Paldea/pc-agent-20261114/private/w20/BS_ledger.md) gives the staged donor for each new move, source-use tags, selected W9 witnesses and individual gaps with closest stock donors for all 243 remaining disabled moves and 19 absent identities.
- The [lead battle spec](BS_battle_spec.json) uses a disposable copy of the Wild Zone 1 seed. Static rehearsal mounted the cumulative overlay and authenticated the four-move party on a private copy. The plan records Dragon Dance, Double Kick, Flower Trick and Accelerock across 18 captures through frame 4820 and stops at 5220. Acceptance requires the names and cooldowns, the user’s two buffs, the two kick impacts, Flower Trick’s critical cue and Accelerock’s prompt hit. Lost lock, an early knockout or missing evidence leaves the corresponding move unverified.
