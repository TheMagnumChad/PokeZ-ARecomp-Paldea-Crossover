# Task AA — Boss and leader battle plans

The private roster catalogue contains 315 candidate battles and 1,564 participants across the original Violet and Compass TrainerData. Every entry keeps its source, ordinal, trainer ID, battle format, and full projected six-slot team. Occupied slots expose their original species and form, level, held item and stored Tera type. The Task J projection retains moves and unsupported fields alongside them.

| Battle family | Violet | Compass | Coverage |
| --- | ---: | ---: | --- |
| Gym leaders | 16 | 48 | Katy, Brassius, Iono, Kofu, Larry, Ryme, Tulip and Grusha |
| Team Star bosses | 10 | 45 | Giacomo, Mela, Atticus, Ortega and Eri |
| Elite Four | 5 | 14 | Rika, Larry, Poppy and Hassel |
| Geeta | 3 | 6 | The exact chairperson family with the Omodaka presentation label |
| Story rivals | 55 | 113 | Nemona, Arven and Penny, including starter, partner, rematch and tournament variants |

Task K's broad champion prefix found no rows. The original chairperson family fills that gap. Its first stock candidate is `chairperson_01`, ordinal 359, with six participants at levels 61–62. Its event join remains open. Gym exercise trainers and Team Star gate fights keep their separate Task K records. Each boss plan links its named W9 Starmobile card as a possible follow-up for the corresponding base. The live handoff between the trainer and vehicle phases still needs evidence.

The private compilation uses W9's battle plan envelope with one trainer-team phase per source row. It keeps 66 source doubles and the source Tera-enable value, including cases whose members store `DEFAULT` or the same type across the whole team. The activation target stays unresolved until the native source trigger and Tera choice are proven. Geeta, starter variants and repeated IDs stay distinct. Native entry, outcomes, and reward writes are pending Task F's battle contract. These plans have `ready_to_mount=false`.

Private result **`chatgpt/AA/boss_rosters.json`** on D:, SHA-256 **`4730f10dc7181c6f221478de5111928f590f47ae9e1245503e0f231e16c1ad41`**. `AA_boss_rosters.py` verifies the pinned Task J, Task K and W9 authorities and regenerates the exact digest without writing unless explicitly run with `--write`.
