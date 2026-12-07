# DU · Paldea interiors

Claimed DU for static implementation. Claude holds the native test window.

The BZ room table lists eight gym reception rooms. Seven associated battle points are in the field and Medali's is in a_t06_g10. League HQ uses a_pl02 (interview) and a_pl11 (battle). The city has a salon and sandwich shops. Clothing doors with a shopId and an empty destination open menus. W4Town's composed overlay is absent at this inspection. The stock t1_i001 room registry donor supplies env_interior_24h, env_t1_i001 and env_t1_i001_pointlight.

Matched the placed exterior sheets to their return sheets and composed both source transforms. The Glaseado door lives on a terrain tile. Mesagoza sandwich room 04 names an exterior object that is absent from both the BZ transitions and W4Town's 283-sheet inventory. Five sandwich rooms and the salon have identifiable reciprocal exteriors. The Academy school menu is represented by four authored direct pairs at existing hall triggers. A floor ray caught the dorm's side-facing threshold during static readback.

## DK battle placements

Move the door-offset placements to these source battle markers. The seven field coordinates are in the exterior world frame. Larry uses room-local coordinates in a_t06_g10. Coordinates retain the original scene marker?s float32 precision. The marker identifies the court anchor. DK must preserve its participant spacing relative to that anchor.

| Leader | Destination | SV X, Y, Z | BZ marker |
|---|---|---|---|
| Katy | Outdoor court, p1_wrlv | 1432.45654296875, 117.84614562988281, -1698.3570556640625 | `mp_gym_mushi_battle_coat` |
| Brassius | Outdoor court, p1_wrlv | 3732.415771484375, 160.47962951660156, -1779.1109619140625 | `mp_gym_kusa_battle_coat` |
| Kofu | Outdoor court, p1_wrlv | 1464.7919921875, 153.3025665283203, -2912.883056640625 | `mp_gym_mizu_battle_coat` |
| Iono | Outdoor court, p1_wrlv | 4103.603515625, 44.58209991455078, -2634.626953125 | `mp_gym_denki_battle_coat` |
| Larry | Treasure Eatery, p1_dmed | 11.079999923706055, 0.6919512152671814, -16.200000762939453 | `mp_gym_normal_battle_court` |
| Grusha | Outdoor court, p1_wrlv | 2868.7021484375, 591.3715209960938, -3718.89892578125 | `mp_gym_koori_battle_coat` |
| Ryme | Outdoor court, p1_wrlv | 2754.803955078125, 491.31439208984375, -4010.20703125 | `mp_gym_ghost_battle_coat` |
| Tulip | Outdoor court, p1_wrlv | 864.559326171875, 318.6499938964844, -1129.48095703125 | `mp_gym_esper_battle_coat` |

## Private room imports

Imported the eight gym lobbies, Treasure Eatery, League interview room and League battle room into [rooms-01](D:/Games/Paldea/pc-agent-20261114/private/chatgpt/DU/rooms-01). Each room manifest records its source scenes, contacts, landing points, colliders, light selectors, animation counts and file hashes. Static readback found 15 models, 15 SV material files, 62 converted collision blocks and 12 interior landings supported by floor triangles. Eleven animation graphs resolved with their companions and clips. The interview room has no source animation graph. All rooms use SV's `fel_interior` light and the Eatery adds `fel_t06_g10`. Both include the source diffuse and specular probes. The 896 unique asset paths agree across rooms and have no stock Z-A path collisions. Lighting, motion and collision response still need native observation.

## CE door pairs

[contacts-03](D:/Games/Paldea/pc-agent-20261114/private/chatgpt/DU/contacts-03) contains 22 native CE door objects. Readback verified each destination area and reciprocal peer after scene serialization. Nine pairs use the SV gym and Eatery door sheets and return offsets. The two League pairs use authored CE contacts at the SV League entrance and the interview and battle room markers. The QA routes enable entry, including Artazon's source story-gated door. The release name is `doors-03` under private DU. Registration of all 11 rooms, start positions and SV light selectors passed a stock-registry fixture. The exterior root and final registry require W4Town's composed `p1_wrlv`, which is absent. Existing CE stages are independent.

## Lead staging and replay

Both [staging spec](DU_du-doors-st01-spec.json) and [Cortondo return spec](DU_du-cort-gym-a01-spec.json) passed BF lint with the specified Codex Python. After W4Town publishes its complete overlay, run the staging spec to combine the verified checkpoints with the matching exterior and registry. The native spec checks that stage before launching the hidden QA runner. It has 15 captures, stop frame 15300 and a 3600-second timeout. Its private travel start is 0.54 m above the sampled W4 ground at Cortondo's SV return point. Review the outdoor approach, lobby and return to player control alongside the ordered area reads. No native test was run.

A temporary D: fixture using the inherited W4 root and registry exercised publication twice and mounted all 11 rooms on a fresh copy. The two inherited root aliases and original registry kept their hashes. This checked resumability and the mount code. Full W4Town asset compatibility, game loading, visual appearance and the walking replay remain pending.
