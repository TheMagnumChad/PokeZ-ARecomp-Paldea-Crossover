# Task H — Starmobiles and real-time move candidates

Violet’s five decoded `DanCarBattleData` rows each select a distinct Torque as the first move. The shipped `WazaID` enum verifies all five IDs. None of those IDs appears in the cached Z-A real-time timing or personal move tables. The proposed donor below is a stock same-type contact attack with both tables present. The native timing and base attack fields for each donor are in the private result.

| Starmobile | Violet signature | Effect to preserve | Z-A donor and remaining difference |
| --- | --- | --- | --- |
| Segin, Dark, lv. 20 | Wicked Torque, 897 | Sleep | Bite, 44, supplies a brief contact attack. The decoded donor has no sleep field set. |
| Schedar, Fire, lv. 26 | Blazing Torque, 896 | Burn | Fire Punch, 7, supplies a contact attack and burn-capable donor. The original proc parameters still need a Violet source check. |
| Navi, Poison, lv. 32 | Noxious Torque, 898 | Poison | Poison Jab, 398, supplies a poison-capable contact attack. Match the donor timing to the vehicle's actual motion. |
| Ruchbah, Fairy, lv. 50 | Magical Torque, 900 | Confusion | Play Rough, 583, supplies Fairy contact timing. Its stock rank effect cannot stand in for confusion. |
| Caph, Fighting, lv. 56 | Combat Torque, 899 | Paralysis | Brick Break, 280, supplies a short Fighting contact strike. It has no paralysis field set. |

The effects column records the intended move behavior. The cached Violet crew rows establish move selection and level. They carry no move-effect rate, duration, power, or animation selector. W9 can use the donors to plan timings and attack spacing. A full Torque row needs the original effect parameters, a vehicle hit shape and cue, and the corresponding Z-A status implementation. Keep the five signature IDs explicit so the builder does not silently count a stock stand-in as a Torques port.

Task G proves the five Starmobile keys are absent from both ordinary Pokémon model catalogues. The Violet directory supplies a separate vehicle candidate with a base model, three named base textures, a down-loop motion, twelve adjacent prop skeletons, additional component motions, and a separate roar effect. All 29 logical paths map back to their unique expected archive owners. The private `chatgpt/H/starmobile_sources_03.json` has the exact paths, owners and ranges. No retained record binds the crew battle row to the assembled rig, any one crew color, or the active motion selectors. Regular Revavroom is a separate known model. The assembly's actual parts and five crew variants remain open.

For W9, resolve the vehicle base member and its part and material references before taking five separate model paths as a requirement. Join those references to a stock crew battle's observed asset reads to identify how it selects appearance and motion. The present table supports planning five distinct encounters and one candidate rig family.
