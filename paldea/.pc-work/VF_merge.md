# VF Kitakami opening: host and mount requests

No new host label is needed to run the stage. One optional module is requested for fidelity.

- **Optional `vf-ogre` label (requested, no source written).** SV sdc01_0105 shows the ogre actor (`event_npc_poke_oni`, Ogerpon) at about (1143.01, -857.35) for a few seconds, then hides it. VF stages the flag edge only: `PLD_KT_OGRE` is set after `brother_13` and cleared before `brother_14`. A module must watch that flag (same pattern as UY_orb.c: `w7_scan_flags`) and show/hide a Pokemon-model spawner at that point. No visible-toggle hook is known, so no C source was written; ask for a label only after an RE pass finds one. Until then the glimpse is text only.
- **Stage chain.** `kt-open-01` (AREA p1_dk1b, release root) and `kt-open-01-w4` (AREA p1_dlc1, the W4D QA staging name the specs mount) are deltas over `tz-open-04`. They need the same Orb-aware `TF_GIFT_HOST` as the tz-open-04 specs (heal command), and the same W24/W19 layers.
- **Mount.** `VF_open.mount` runs VB's mount, writes the delta members, re-applies the W24 cast aliases, then appends the spawn container and the court container to the one mounted copy of the area root (JY_run.link_root convention). The W4D area itself comes from the plan's `w4_area_ingredient` (p1_dlc1 staging).
- **Flags.** Eight new W7 flags `PLD_KT_ARRIVE/VILLAGE/STAY/BRIEF/KIERAN/POST/DEN/OGRE` are appended by `_append_flags` (2048 cap checked).
- **Unverified native (TR-VF-1..5).** 1 area mount and actors at the SV spots; 2 Carmine battle (Fix 21, singles) and the arrive flag; 3 hall chain (caretaker, Briar, rest heal); 4 Kieran battle and the hop to the Den; 5 Den lines and the OGRE flag edge.
