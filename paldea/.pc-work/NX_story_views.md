# NX Indigo Disk and Area Zero views

`python -B .pc-work/MM_make.py --nx` writes fresh view controls and the ordered queue at `D:/Games/Paldea/temp/nx-new-specs.txt`.

| Views | Placement and floor | Stage first |
| --- | --- | --- |
| Savanna, Canyon, Coastal and Polar trial courts | EB reads the four placed `sdc02_4kings_*_03` actors. W4D samples the corresponding raised court collision beside each actor. | `KU_b2-stage-spec.json` |
| Research Stations 1–4 and Zero Lab approach | EA joins each BZ exterior door to its SV return and samples support on the outside arrival. | `W4Z_w4z-az-st02-spec.json` |
| Zero Gate landing and crater floor | Reuses the W4Z collision-sampled exterior starts. The landing also checks the SV descent marker. | `W4Z_w4z-az-st02-spec.json` |
| League Club and Kieran's champion court | EB layout 01 entrance and `sdc02_0180` Kieran actor. DU samples room-local floors. | Existing EB `doors-01/rooms` checkpoints |
| Zero Lab interior, Underdepths entry and Terapagos arena | EA lab entrance, EA elevator landing and DS `sdc02_0320` actor. DU samples room-local floors. | Existing EA `rooms-01` checkpoints |

`W4Z_w4z-az-st01-spec.json` and `W4Z_w4z-az-st02-spec.json` target the same default Area Zero stage. The queue uses st02. For the isolated FS root, generate with `--nx --fs` and use `nx-fs-new-specs.txt`. That queue selects `FS_fs-b2-stage-spec.json` and `FS_fs-az-stage-spec.json` and uses distinct view labels. Each indoor view mounts one existing checkpoint, with its room light selectors and collision, into its private QA copy and routes directly to the room.

The views use scripted private-save travel, panorama captures and a walk. Live rendering, footsteps, room transitions and encounter behavior await their respective native replays.
