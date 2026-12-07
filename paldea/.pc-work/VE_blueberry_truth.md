# Indigo Disk opening event order

Static audit of the privately staged Violet 4.0.0 data. [SI_sv_event_decode.py](SI_sv_event_decode.py) resolved the event factories and decoded their methods. The English message banks corroborate the scene context. The event keys below identify the evidence for each finding.

| Order | Violet event | Finding |
| --- | --- | --- |
| 1 | `sdc02_0000`, `0010`, `0020` | The Paldea Academy contacts the player about the exchange. Clavell introduces Cyrano, who presents the Blueberry Academy invitation. A separate conversation with Cyrano precedes departure. |
| 2 | `sdc02_0040` | The trip changes the map to Blueberry Academy's entrance. Cyrano introduces Lacey there. The event's completion method enables the Blueberry map and the entrance fly point. |
| 3 | `sdc02_0050` | The welcome includes a scripted doubles battle with Lacey at the entrance. Lacey and Cyrano direct the player toward the Terarium afterward. Lacey's Elite Four and League Club roles are mentioned here. |
| 4 | `sdc02_0060` | Lacey introduces the Terarium before the first class. The script fades and places the player for the scene and enables the DLC2 Pokédex. Cyrano credits Briar with putting the Terarium together. Briar has no actor in the audited opening events. The first Briar actor references in the numbered `sdc02` factory scan were in `0230`. |
| 5 | `sdc02_0070`, `0080` | Class assigns the player to catch an Alolan form. Lacey explains Blueberry Quests and BP after the class hand-in. Near the end of `0080`, the script checks both `common_1320` and `sdc01_0490`. The blocked branch identifies the professor's final Paldea task and the Kitakami school-trip assignment as prerequisites for continuing. |
| 6 | `sdc02_0085`, `0088` | Carmine calls and asks the player to meet in Central Plaza. The meeting includes a doubles battle with Carmine. Kieran appears and speaks after the battle, before the League Club visit. |
| 7 | `sdc02_0089`, `0090` | Drayton takes the player to the League Club room through a separate map change. The club sequence grants 200 BP and introduces contributing BP through the club PC. The following scene introduces the player's room with Carmine. |
| 8 | `sdc02_0110`, `0130` | The cafeteria meeting leads to the entrance reception desk. BB League enrollment completes at reception. Recommendations from Director Cyrano and several Elite Four members let the player skip the lower ranks. Each Elite Four challenge still requires its trial and any applicable BP. |

The two explicit map changes in the audited sequence are the trip to Blueberry's entrance and the transfer into the League Club room. The Terarium introduction uses a fade and player placement in the decoded method. The audit did not establish a separate map-loader call there. World dispatch, live progression, and crossover host behavior remain unverified.
