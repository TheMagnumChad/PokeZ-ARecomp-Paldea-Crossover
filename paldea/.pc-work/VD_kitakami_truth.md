# Teal Mask opening event order

Static review of the privately staged Violet 4.0.0 data. `SI_sv_event_decode.py` resolved the `sdc01` event factories and decoded their methods. The English message-bank labels corroborate the story context. The table paraphrases the events and cites only decoder evidence.

| Order | Violet event | Finding and evidence |
| --- | --- | --- |
| 1 | `sdc01_0000`, `0010` | The school-trip notification directs the player to the Academy. The follow-up introduces Briar and identifies Kitakami as the destination. The `0010` script sets the Kitakami Pokédex flag. |
| 2 | `sdc01_0020` → `0040` | `0020` asks the player to confirm departure and fades out on acceptance. `0040` opens at the Kitakami bus arrival, ends the warp audio state and enables the Kitakami map. Briar sends the player ahead to Mossui Town's Community Center. The transport occurs between departure and arrival. The exact map-loader call is unresolved in the decoded output. |
| 3 | `sdc01_0050` | Kieran and Carmine meet the player at the approach to Mossui. Carmine challenges the player here. The decoded trainer-battle call names `sister_01_01` and the village singles position. The caretaker appears in the same event. |
| 4 | `sdc01_0060`, `0070`, `0080` | The Community Center welcome and caretaker conversation lead into the overnight stay. `0080` contains the rest confirmation. |
| 5 | `sdc01_0090` | The next day's briefing assigns photos at three signboards. The script also unlocks the selfie stick and selfie emote. |
| 6 | `sdc01_0100` | The player teams up with Kieran and battles him at the Community Center. The first Kieran trainer-battle call uses `brother_01_01` and the hall singles position. Kieran directs the player west to the Loyalty Plaza signboard. |
| 7 | `sdc01_0105` | Kieran visits the Dreaded Den with the player. The script briefly makes the ogre actor visible and then hides it again. This is the earliest scripted ogre glimpse found in the opening, before the festival. Kieran also mentions the next signboard at Kitakami Hall and the festival. |
| 8 | `sdc01_0110`, `0120` | The siblings and their grandparents set up the festival clothing and plans. The following event uses both siblings' festival outfits and mask props and directs the group toward Kitakami Hall. |
| 9 | `sdc01_0130`, `0140`, `0150` | The festival opens at Kitakami Hall. The opening scene includes an ogre actor and a photo sequence. The following stall events lead into Ogre Oustin'. |
| 10 | `sdc01_0160`, `0170` | Carmine and the player have the direct festival encounter. `0160` makes the ogre visible and moves it away, and `0170` continues with the same actor and the dropped mask. |

The order follows the decoded scene content and dialogue context. World-trigger prerequisites and live behavior in the crossover host remain unverified.
