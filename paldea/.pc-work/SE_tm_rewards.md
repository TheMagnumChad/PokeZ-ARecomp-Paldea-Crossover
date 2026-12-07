# SV victory TM rewards

The source numbers below are prototype indices from the owned Violet 4.0.0 Lua copy staged privately on D:. I checked the item grant calls and compared their operands against the decoded PG, PM and EC victory rows and the tm-05 item table. The status column describes the repo before SE.

| SV source | SV TM and move | Repo grant before SE | Evidence |
|---|---|---|---|
| Katy, Cortondo | TM021 Pounce | Present · item 2872 | Dynamic 2945, `WEVT_GYM_MUSHI_CLEAR`; PG first win |
| Brassius, Artazon | TM020 Trailblaze | Present · item 2192 | Dynamic 2838, `WEVT_GYM_KUSA_CLEAR`; PG first win |
| Iono, Levincia | TM048 Volt Switch | Present · item 399 | Dynamic 2643, `WEVT_GYM_DENKI_CLEAR`; PG first win |
| Kofu, Cascarrafa | TM022 Chilling Water | Present · item 2190 | Dynamic 2892, `WEVT_GYM_MIZU_CLEAR`; PG first win |
| Larry, Medali | TM025 Facade | Present · item 2169 | Dynamic 2990, `WEVT_GYM_NORMAL_CLEAR`; PG first win |
| Ryme, Montenevera | TM114 Shadow Ball | Present · item 357 | Dynamic 2738, `WEVT_GYM_GHOST_CLEAR`; PG first win |
| Tulip, Alfornada | TM120 Psychic | Present · item 356 | Dynamic 2688, `WEVT_GYM_ESPER_CLEAR`; PG first win |
| Grusha, Glaseado | TM124 Ice Spinner | Present · item 2911 | Dynamic 2773, `WEVT_GYM_KOORI_CLEAR`; PG first win |
| Giacomo, Segin Squad | TM062 Foul Play | Present · item 2891 | Dynamic 4484, `WEVT_DAN_AKU_CLEAR`; PG boss finish |
| Mela, Schedar Squad | TM038 Flame Charge | Present · item 2172 | Dynamic 4646, `WEVT_DAN_HONOO_CLEAR`; PG boss finish |
| Atticus, Navi Squad | TM102 Gunk Shot | Present · item 2168 | Dynamic 4537, `WEVT_DAN_DOKU_CLEAR`; PG boss finish |
| Ortega, Ruchbah Squad | TM079 Dazzling Gleam | Present · item 693 | Dynamic 4590, `WEVT_DAN_FAIRY_CLEAR`; PG boss finish |
| Eri, Caph Squad | TM167 Close Combat | Present · item 382 | Dynamic 4700, `WEVT_DAN_KAKUTOU_CLEAR`; PG boss finish |
| Penny, Starfall Street finale | TM169 Draco Meteor | Missing · SE item 385 | Dynamic 4900, `team_0190_botan`; PM courtyard victory row set only the win flag |
| Klawf, Bombirdier, Orthworm, Great Tusk/Iron Treads and False Dragon | No TM grant found | No TM expected | Violet Titan clears yielded no direct TM gift; PG Titan rows set clear flags |
| Rika, Poppy, Larry and Hassel | No TM grant found | No TM expected | Violet Paldea League victories yielded no direct TM gift; DK sets League win flags |
| Geeta, Champion Assessment | No TM grant found | No TM expected | DK's `chairperson_01` awards Champion progression. Geeta's TM is part of the separate event below |
| Geeta, four-badge Nemona event | TM171 Tera Blast ×5 | Present · item 2929 ×1 reusable | Dynamic 2394, `champ_0110`, Geeta's grant with quantity five. PG grants one reusable copy on either battle outcome |
| Nemona, Champion-rank final battle | No TM grant found | No TM expected | Violet final encounter yielded no direct TM gift; DK advances the rivalry |
| Crispin, Blueberry Elite Four | TM207 Temper Flare | Missing · SE item 2954 | Dynamic 1437, Fire clear and TM207 release; EC victory row set only the win flag |
| Amarys, Blueberry Elite Four | TM225 Hard Press | Missing · SE item 2964 | Dynamic 1479, Steel clear and TM225 release; EC victory row set only the win flag |
| Drayton, Blueberry Elite Four | TM226 Dragon Cheer | Missing · SE item 2965 | Main 1933 grants item 2286 and sets the release flag. Dynamic 1097, 1107, 1117 and 1128 invoke it from Drayton's `sdc02_0140`–`0170` scenes |
| Lacey, Blueberry Elite Four | TM227 Alluring Voice | Missing · SE item 2966 | Dynamic 1528, Fairy clear and TM227 release; EC victory row set only the win flag |
| Kieran, Blueberry Champion | No TM grant found | No TM expected | Violet Champion encounter yielded no direct TM gift; EC records the win |

[PG progression](PG_progression.py) carries the existing gym and crew rewards through the gym-test layer. The HH, HS, HY, IL, IM and IO parity work changes the gym challenges and their gating. [DK](DK_league.py) supplies the leader and League trainer rows. The eight mapped gym gifts are absent from the nine decoded tm-05 Paldea shop lineups. Some crew gifts also appear in QU stock. The existing cap-one TMs, QU town gates and mh-41 ownership check continue to govern purchases.

[SE](SE_tm_rewards.py) uses command 25 with IJ's stock ItemID or SV dev-name convention, as used for fixed gifts. It adds a flag-off branch to the selected battle's existing first-win row and preserves the original win-only branch for repeat results. The private PM and EC fixture outputs preserve unrelated rows and bind to battle IDs, including the correct Fairy and Dragon team keys. Drayton's reward is attached to the existing EC first clear because EC provides the battle fixture before the full Blueberry cutscene flow.

W21 declares SE after IJ and applies the staged rules to a selected result table when it contains the matching encounters. The graph step inherits IJ's Violet-reference scope. The current owned-copy W21 release graph has no PM or EC encounter stage. The private fixture tables can be composed into those encounter mounts independently. No native replay was run.

The [Cortondo spec](SE_se-katy-tm-a01-spec.json) uses PG's existing private Katy route and checks the authenticated Bag for item 2872 changing from zero to one after the save.

TJ supersedes the reference-only W21 wiring above. The new `rewards-02` stage uses the selected Violet W19 table for both install paths. Its runtime mount requires all five matching victory rows and completes the taught-move fields on the reward items while preserving PG's existing gym grants. The original `rewards-01` still supplies the standalone SE fixtures.
