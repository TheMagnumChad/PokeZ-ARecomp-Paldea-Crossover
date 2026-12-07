# FS DLC mesh audit

The physical-slot scan found zero flagged files among 3,509 staged .trmsh paths. Counts refer to file occurrences, including repeated assets. FS_mesh_scan.py walks every mesh, declaration, vertex element and mesh part and checks vtable entries directly.

| Private stage | Files | Missing element index | Missing part index |
| --- | ---: | ---: | ---: |
| claude2/w4-staging/p1_dlc1 | 1772 | 0 | 0 |
| claude2/w4-staging/p1_dlc2 | 1541 | 0 | 0 |
| chatgpt/DN/dlc-01 | 3 | 0 | 0 |
| chatgpt/DR/dlc-01 | 78 | 0 | 0 |
| chatgpt/EA/contacts-04 | 0 | 0 | 0 |
| chatgpt/EA/grounded-contacts-04 | 0 | 0 | 0 |
| chatgpt/EA/rooms-01 | 86 | 0 | 0 |
| chatgpt/EB/doors-01 | 29 | 0 | 0 |

The W4 staging tree had no p1_dk1*, p1_db2* or p1_az* overlay outputs at scan time. The EH release directory was absent. EA's room fixture and the older p1_dlc1/2 worlds are the available evidence for those regions.

## Writers

W4T_terrain calls W4T_fbw.trmsh. Both now retain signed zero indices by default. W4T_IDX=omit selects w4t-1 reproduction through the terrain generator. Direct serializer callers can pass keep_i32=False. A synthetic vtable readback verified both slot 0 and slot 4 in default and legacy modes. W4T2_cliffs separately repairs existing W4T assets in gx/cx. Its explicitly selected historical g/c controls retain their original bytes.

The source search found no copied W4T mesh serializer in W4D, W4D2, W4Z, W4Town, DN, EA, EB or EH. W4D's generated ground uses W4_ground_blend. W4V water calls the same FlatBuffer conversion through W4V_layers. The installed za_modding.from_json passes --force-defaults, and the ground generator supplies both zero indices. W10C/D also reference the part index while editing clothing. None of those field references invokes the W4T serializer. A composed layer may still inherit omitted fields from an existing W4T asset.

## Ordered replay

D:/Games/Paldea/temp/fs-chain.txt lists Kitakami, Blueberry and Area Zero restages followed by the Mossui, Central Plaza and Zero Gate landing views. Each uses a fresh short label and the private fs staging root. The stage jobs skip regeneration of the historical QA specs. Original route inputs, cameras and private save seed carry over.

All three stage specs passed BF_spec_lint.py --deep. The three view specs each reported the expected missing FS overlay manifest. Repeat deep lint on those specs after staging and before native use. Final mounted path lengths and dependency closure require those manifests. No restage, native execution or lock acquisition occurred.
