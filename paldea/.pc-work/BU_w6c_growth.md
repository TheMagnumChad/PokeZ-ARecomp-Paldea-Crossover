# BU · Nemona a02 storage stop and a03 replay

`paldea-unified-za-w6c-nemo-a02` reached the `p1_wrld` field on 2026-11-30. The slot ran from 10:07:10 to 10:16:44 UTC. The final screenshot file, `frame_11300.png`, is empty. The last complete image is frame 10700. The RomFS trace confirms reads of the W6C NPC container, placement spawner leaf, holder and global trainer and trigger tables. There is no Nemona stand-in model or battle-court read in the retained trace. A02 established scene delivery only. [Slot profile](D:/Games/Paldea/pc-agent-20261114/private/runs/paldea-unified-za-w6c-nemo-a02/profile.json) · [Read trace](D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa/w6c-nemo-a02/romfs-reads.log)

## What the budget measures

The runner prepares the scratch namespace with `copy_bytes=0` and arms the monitor before it starts the Python child, so the subsequent W4 mount counts toward the runtime limit. `PrivateScratch` delegates to `GraphicsScratch`. The guard samples `shutil.disk_usage(self.root).free` roughly once a second and stops when the net decrease from the armed baseline exceeds 8 GiB. It also checks the 24 GiB D: reserve and, separately, checks the owned scratch and slot-result trees roughly every five seconds. Those tree checks have different error strings. The profile shows 710,809,489,408 free bytes at preparation and records the 8 GiB limit. It does not retain the trigger sample or disk-write attribution. The exact a02 error identifies the volume-wide check. [Slot runner](D:/Games/Paldea/pc-agent-20261114/mailbox/pc_slot_runner.py:110) · [Monitor](<C:/Users/sjbel/OneDrive/Documents/ChatGPT/Lumiose Online ZA Recomp/optimization-night/owned_graphics_staging_v1.py:227>)

## Retained writes

| Location | Observed after a02 |
| --- | --- |
| `scratch/runs/151a0568535647ef` | 419-byte completion marker and empty `tmp`. The child exited and the lease was released. |
| `private/runs/paldea-unified-za-w6c-nemo-a02` | 94-byte child log and 1,294-byte profile. |
| QA `data/mods/violet-station-assets` | 89,236 single-link files, 2,723,948,308 bytes (2.54 GiB). The sealed W4 manifest lists 2,723,947,828 bytes. Both copied W6C-patched roots grew by 240 bytes each. |
| QA registry, tables and W6C mod | 146,432 bytes for the registry and two travel tables, plus 4,929,758 bytes for the W6C layer. |
| QA `data/mods/w12-sv-pokemon` | 114,415 files and 5,113,836,986 logical bytes. Only the 368,216-byte personal array is a single-link copy. The other entries share their payloads with the W12 stage. Windows still allocates directory and link metadata. |
| QA caches, frames and logs | 52,305,036 bytes of shader and pipeline caches. Eight complete PNGs total 47,921,288 bytes, plus the empty f11300 file. Game and RomFS logs total 923,795 bytes. The private `data-home` is empty. |
| QA save | Private main and backup are 3,186,611 bytes each. The private main changed during play. The supplied seed still matches its receipt. |

The run kept about 2.64 GiB of single-link payloads. The 4 KiB allocation units and the many small files add overhead. The observed files still leave several GiB of the trigger unexplained. The game opened the existing host, game library and ROMFS in place. A timestamp scan found no retained file creation or writes in the sealed W4, W12 or W6C trees during the run. A concurrent private staging scan found about 27 MiB across W5, W10 and W20. The fixed D: pagefile has an 80,000 MiB initial and maximum size and a pre-run write time. D: had 704,215,908,352 bytes free at 10:26:49 UTC, a smaller net decline than the trigger, so some volume space was recovered by then. The retained evidence cannot locate the remaining transient or unrelated allocation.

## Comparisons

| Run | Result | Retained comparison |
| --- | --- | --- |
| `w4-ws-long-a02` | Passed, full `p1_wrld`, 17,200 frames and 18 captures | Same 89,236 W4 files and 2.54 GiB copy. About 52.1 MiB of cache and 41.8 MiB of PNGs. |
| `w4-ws-ground-a01` | Passed, full `p1_wrld`, 15 captures | Same W4 copy. About 49.6 MiB of cache and 66.0 MiB of PNGs. |
| `w4-ws-hzn-a02` | Passed, full `p1_wrld`, 15 captures | Same W4 copy. About 48.1 MiB of cache and 23.8 MiB of PNGs. |
| `w4v-gnd-st02` | Passed, two static one-tile stages | 37,338,048 payload bytes per variant. This job did not mount `p1_wrld` or run a game. |

All four slot profiles list the same 8 GiB limit and no growth stop. They do not record a peak free-space drop. The full-world runs establish that the W4 copy alone is compatible with the budget and that a02's caches and captures are in the same size range.

## A03

Use the fresh `paldea-unified-za-w6c-nemo-a03` spec under the lead's ordinary slot. The plan opts into the W4 read-only asset mount, rechecks the original manifest sizes and hashes, and hard-links 88,834 non-scene payloads on D:. This avoids copying 2,520,837,420 logical bytes (2.35 GiB). Scenes, the registry, generated travel tables and saves remain private copies. The W6C root patch refuses multiply linked files. The runtime opens RomFS overrides read-only. Keep the sealed W4 stage stable during the run because linked assets share its file data. W12 uses its existing mount. [Lead spec](BU_w6c-nemo-a03-spec.json) · [Control](BU_w6c-nemo-a03.json) · [W4 mount](W4_area_mount.py:19) · [W6C root patch](W6C_layer.py:38) · [RomFS opens](D:/Games/Paldea/PokeZ-ARecomp-Paldea-Crossover/runtime/services/fs.c:196)

A03 uses 13 captures and stops at f16600. It keeps the seed, destination, first conversation, full f10400–13800 combat window, win-text inputs and second talk through f15990. Review f8900 and the early talk captures for Nemona, the middle captures and read trace for native EventBattle, court and opponent, and f14800–16500 for the victory return and the second talk without another battle. A runner success alone only verifies the generic native replay. If the actor is still absent, use the W6C placement investigation before interpreting the battle outcome. [W6C acceptance and follow-up](W6C_trainer_battles.md:68)

Static checks passed. BF lint returned `OK`. The W6C dry check verified 23 W6C files, both in-memory root patches and two travel tables. A mocked check verified scoped links, default copies, hash refusal, the private-root guard and the identical full input sequence. The fresh result directories were absent at inspection. A03's live result and D: peak are pending.

## Receipt hashes

| Evidence | SHA-256 |
| --- | --- |
| a02 slot profile | `0c6c4ea10302d00acccb368521565b57c88b61dcba3f0b690e9b4d05c257bcf3` |
| a02 child log | `67edfce7a5017f91492d748a64068179d97c5ff8b9494c0af2f1f7778904e970` |
| a02 game log | `79c3e428168a0f82a217ea8926ca71ce3c228384827dd236c3098fba077b310d` |
| a02 RomFS reads | `78a8989861d99632fe6da23b5813a6a7cb04f9fa1e33b12272f45ee7f9f52242` |
| W4 sealed `p1_wrld` manifest | `a106be6b537155294de04ce18a2e3463aea0075039f06b72d724b64381ab9c77` |
| `w4-ws-long-a02` slot profile | `30d0797d33b2b445a9b2db3ce129cbc0da04d9e9ad057f8b5f7f911c03de15b2` |
| `w4-ws-ground-a01` slot profile | `3225de03d71f3f6fba2e0065ebc8839c45d17283130d56b5a971a8fa4f23d244` |
| `w4-ws-hzn-a02` slot profile | `3822aa0c05f59020bdce58ad71fa232decc6cbe831dbab7ce22d5b09bbfeef18` |
| `w4v-gnd-st02` slot profile | `d35205e0e6ccb49b7f9c9f62ef8c6bb1d243197dac7336b923a954c21eaafcca` |
