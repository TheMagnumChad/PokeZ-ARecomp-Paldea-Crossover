# KU DLC area restage

Four stage jobs cover the two current consumers. Run them serially in the order in D:/Games/Paldea/temp/ku-ready.txt, once the lead grants the slot.

| Order | Spec under .pc-work | Output under private | Estimate |
| --- | --- | --- | --- |
| 1 | KU_k1-stage-spec.json | claude2/w4-staging/p1_dk1b | 12–20 min |
| 2 | KU_b2-stage-spec.json | claude2/w4-staging/p1_db2b | 12–20 min |
| 3 | FS_fs-k1-stage-spec.json | fs/p1_dk1b | 12–20 min |
| 4 | FS_fs-b2-stage-spec.json | fs/p1_db2b | 12–20 min |

IS_k1-stage-spec.json stages all of the Kitakami outdoor area in one resumable W4D job, including tiles, place parts, far set and the area registry. Its destination serves EC. The FS/FY views explicitly mount their separate FS root. KU replaces the queued IS entry for this run order so the default-root build also suppresses regeneration of older QA specs. Skip the duplicate IS entry in lead-q2.txt. Existing Blueberry jobs target private/fs or use the original default-root runner behavior. KU_b2 supplies the default-root equivalent with a fresh label and the same QA-spec suppression. Neither the existing queue nor historical specs were edited.

All four jobs use W4D's versioned outdoor stages with combined LOD, Z-A place collision, SRT v2 by default, and W4T_IDX=keep. Each job creates its own overlay/overlay-manifest.json. Check the manifest, failed_parts and constituent assets before treating a stage as ready. KN's recursive SubScene importer applies to interiors such as the Academy entrance and League Club Room. W4D streams the Terarium and both caves as outdoor parts, so these jobs have no KN room dependency. W4D2's optional p1_dk1v/p1_db2v parity outputs are separate follow-up jobs.

All four stage specs passed BF deep lint. KU uses short unused run labels. FY already enforces the 259-character mount budget. Once FS manifests exist, deep-lint fy-k1 and fy-b2 again to check the real mounted paths and model references. The separate FY Area Zero view still depends on FS_fs-az-stage-spec.json.

For trainers, the first two jobs supply the inputs for the existing IE tf21 EC replays. Use ie12 (Carmine) and ie13 (Champion), then re-run deep lint against the new default-root manifests before lead-owned gameplay testing. Both replay specs also carry the w6c-yng1-a10 trainer-battle prerequisite. IE already provides the tf21 trainer layer and stock pre-battle call. The terrain-stage commands have no trainer flag.

The passing predecessors in lead-t3-q3.log (Kitakami lines 315–319 and Blueberry lines 345–349) match the private run child logs, whose creation-to-last-write spans are 12m 07s and 12m 19s respectively. The estimates allow for versioned place/water fixes and separate-root cache misses. They are planning ranges, with 3,600 seconds per spec and resumable staging. No stages or gameplay were run for KU.
