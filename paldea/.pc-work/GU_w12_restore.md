# GU trainer party restore

Run Python with `-B GU_w12_restore.py plan` from this directory. The FR ledger has 1,420 slot variants across 15 overlapping generator/release labels. Plan lists counts by label and identifies each uncovered species/form for the selected trainer pack revision. The latest installed trainer revision, w12p-trainer-packs-02, lacks 34 ledger species/forms. A missing payload reports unknown coverage.

After mh-17 pack loading is verified for the intended revision, run `python -B GU_w12_restore.py apply --revision w12p-trainer-packs-02 --stage w6t-03-t1-r2-tf20 --out D:/Games/Paldea/temp/GU-restored`. Use a private-root-relative stage or variant directory containing one TrainerData file. Apply reads its paired pre-compaction party, checks ledger identities and surviving slots, restores Fix 18 slot fields and checks Fix 19 moves. Where a species has no eligible level move it uses one learnable move from the legal tables. Incomplete pack coverage for the selected party set stops publication.

Stages may be -tf20 or -tf21 (IR), including `chatgpt/{ET,HH,HS}/r1-tf21`.

The static selftest restored and decoded 211 slots from w6t-03-t1-r2-tf20 in a temporary D: directory with revision 02. Other release variants and live trainer loading remain unverified.
